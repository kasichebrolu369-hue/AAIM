"""
Incident Management System

Handles:
- Automatic incident creation from alerts
- Incident lifecycle management
- SLA/SLO tracking
- Integration with external systems (Jira, PagerDuty, OpsGenie)
"""

import os
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import Enum
from dataclasses import dataclass, asdict
import uuid

from .external_integrations import JiraIntegration, PagerDutyIntegration, OpsGenieIntegration


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IncidentStatus(Enum):
    CREATED = "created"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class IncidentSeverity(Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Incident:
    """Incident data class."""
    incident_id: str
    title: str
    description: str
    service: str
    instance: str
    severity: IncidentSeverity
    status: IncidentStatus
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    external_references: Dict[str, str] = None
    root_cause: Optional[str] = None
    remediation_action: Optional[str] = None
    tags: List[str] = None
    
    def to_dict(self) -> Dict:
        return {
            **asdict(self),
            "severity": self.severity.value,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "external_references": self.external_references or {}
        }


class IncidentCreator:
    """Creates incidents from alerts."""
    
    def __init__(self):
        self.incidents: Dict[str, Incident] = {}
        self.external_integrations = self._initialize_integrations()
    
    def _initialize_integrations(self) -> Dict:
        """Initialize external integrations."""
        integrations = {}
        
        # Jira integration
        if os.getenv("JIRA_URL"):
            integrations['jira'] = JiraIntegration()
        
        # PagerDuty integration
        if os.getenv("PAGERDUTY_API_KEY"):
            integrations['pagerduty'] = PagerDutyIntegration()
        
        # OpsGenie integration
        if os.getenv("OPSGENIE_API_KEY"):
            integrations['opsgenie'] = OpsGenieIntegration()
        
        return integrations
    
    def _map_alert_severity_to_incident(self, alert_severity: str) -> IncidentSeverity:
        """Map alert severity to incident severity."""
        severity_map = {
            "INFO": IncidentSeverity.INFO,
            "WARNING": IncidentSeverity.MEDIUM,
            "CRITICAL": IncidentSeverity.CRITICAL
        }
        return severity_map.get(alert_severity, IncidentSeverity.MEDIUM)
    
    def create_incident_from_alert(self, alert: Dict, recommended_action: Optional[str] = None) -> Incident:
        """Create incident from alert."""
        incident_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
        
        severity = self._map_alert_severity_to_incident(alert.get("severity", "WARNING"))
        
        title = f"[{alert.get('service', 'unknown')}] {alert.get('message', 'Alert triggered')}"
        
        description = f"""
Alert triggered at {alert.get('timestamp', datetime.utcnow().isoformat())}

Service: {alert.get('service', 'unknown')}
Instance: {alert.get('instance', 'unknown')}
Metric: {alert.get('metric', 'unknown')}
Value: {alert.get('value', 'N/A')}
Threshold: {alert.get('threshold', 'N/A')}

Message: {alert.get('message', 'No additional details')}
        """.strip()
        
        incident = Incident(
            incident_id=incident_id,
            title=title,
            description=description,
            service=alert.get('service', 'unknown'),
            instance=alert.get('instance', 'unknown'),
            severity=severity,
            status=IncidentStatus.CREATED,
            created_at=datetime.utcnow(),
            remediation_action=recommended_action,
            tags=["automated", "alert-based"]
        )
        
        self.incidents[incident_id] = incident
        logger.info(f"Incident created: {incident_id} - {title}")
        
        # Create in external systems (non-blocking background thread)
        if self.external_integrations:
            thread = threading.Thread(
                target=self._create_in_external_systems_background,
                args=(incident,),
                daemon=True
            )
            thread.start()
        
        return incident
    
    def _create_in_external_systems_background(self, incident):
        """Background wrapper for external system creation."""
        try:
            external_refs = self._create_in_external_systems(incident)
            incident.external_references = external_refs
            if external_refs:
                logger.info(f"External references for {incident.incident_id}: {external_refs}")
        except Exception as e:
            logger.error(f"Error creating external references for {incident.incident_id}: {e}")
    
    def _create_in_external_systems(self, incident: Incident) -> Dict[str, str]:
        """Create incident in external systems (Jira, PagerDuty, etc.)."""
        external_refs = {}
        
        # Jira
        if 'jira' in self.external_integrations:
            try:
                jira_issue_key = self.external_integrations['jira'].create_incident(incident)
                external_refs['jira'] = jira_issue_key
            except Exception as e:
                logger.error(f"Error creating Jira incident: {e}")
        
        # PagerDuty
        if 'pagerduty' in self.external_integrations:
            try:
                pd_incident_id = self.external_integrations['pagerduty'].create_incident(incident)
                external_refs['pagerduty'] = pd_incident_id
            except Exception as e:
                logger.error(f"Error creating PagerDuty incident: {e}")
        
        # OpsGenie
        if 'opsgenie' in self.external_integrations:
            try:
                og_alert_id = self.external_integrations['opsgenie'].create_incident(incident)
                external_refs['opsgenie'] = og_alert_id
            except Exception as e:
                logger.error(f"Error creating OpsGenie incident: {e}")
        
        return external_refs
    
    def _resolve_in_external_systems_background(self, incident: Incident, root_cause: str):
        """Background wrapper for external system resolution."""
        try:
            # Wait for external references to be populated (created in separate background thread)
            max_wait = 30  # seconds
            wait_interval = 2  # seconds
            waited = 0
            while not incident.external_references and waited < max_wait:
                time.sleep(wait_interval)
                waited += wait_interval
                logger.debug(f"Waiting for external references for {incident.incident_id}... ({waited}s)")

            self._resolve_in_external_systems(incident, root_cause)
        except Exception as e:
            logger.error(f"Error resolving external references for {incident.incident_id}: {e}")

    def _resolve_in_external_systems(self, incident: Incident, root_cause: str):
        """Resolve incident in external systems (Jira, PagerDuty, OpsGenie)."""
        external_refs = incident.external_references or {}

        if not external_refs:
            logger.warning(f"No external references found for {incident.incident_id}, skipping external resolution")
            return

        resolution_comment = (
            f"Incident {incident.incident_id} auto-resolved by AAIM system.\n"
            f"Root Cause: {root_cause}\n"
            f"Resolved at: {datetime.utcnow().isoformat()}"
        )

        # Jira - transition issue to Done/Resolved
        if 'jira' in self.external_integrations and 'jira' in external_refs:
            try:
                jira_key = external_refs['jira']
                if jira_key:
                    self.external_integrations['jira'].resolve_incident(jira_key, resolution_comment)
            except Exception as e:
                logger.error(f"Error resolving Jira incident {external_refs.get('jira')}: {e}")

        # PagerDuty - set status to resolved
        if 'pagerduty' in self.external_integrations and 'pagerduty' in external_refs:
            try:
                pd_id = external_refs['pagerduty']
                if pd_id:
                    self.external_integrations['pagerduty'].resolve_incident(pd_id)
            except Exception as e:
                logger.error(f"Error resolving PagerDuty incident {external_refs.get('pagerduty')}: {e}")

        # OpsGenie - close alert
        if 'opsgenie' in self.external_integrations and 'opsgenie' in external_refs:
            try:
                og_id = external_refs['opsgenie']
                if og_id:
                    self.external_integrations['opsgenie'].resolve_incident(og_id)
            except Exception as e:
                logger.error(f"Error resolving OpsGenie alert {external_refs.get('opsgenie')}: {e}")

        logger.info(f"External systems resolution completed for {incident.incident_id}")

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Get incident by ID."""
        return self.incidents.get(incident_id)

    def get_open_incidents(self, service: Optional[str] = None) -> List[Incident]:
        """Get all open incidents."""
        open_incidents = [
            inc for inc in self.incidents.values()
            if inc.status not in [IncidentStatus.RESOLVED, IncidentStatus.CLOSED]
        ]
        
        if service:
            open_incidents = [inc for inc in open_incidents if inc.service == service]
        
        return open_incidents


class SLATracker:
    """Tracks SLA/SLO metrics."""
    
    def __init__(self, response_time_minutes: int = 15, resolution_time_hours: int = 4):
        self.response_time_target = timedelta(minutes=response_time_minutes)
        self.resolution_time_target = timedelta(hours=resolution_time_hours)
        self.sla_history = []
    
    def check_response_sla(self, incident: Incident) -> bool:
        """Check if response SLA was met."""
        if incident.acknowledged_at is None:
            return False
        
        response_time = incident.acknowledged_at - incident.created_at
        return response_time <= self.response_time_target
    
    def check_resolution_sla(self, incident: Incident) -> bool:
        """Check if resolution SLA was met."""
        if incident.resolved_at is None:
            return False
        
        resolution_time = incident.resolved_at - incident.created_at
        return resolution_time <= self.resolution_time_target
    
    def get_ttA(self, incident: Incident) -> Optional[float]:
        """Get Time to Acknowledge in minutes."""
        if incident.acknowledged_at is None:
            return None
        
        tta = (incident.acknowledged_at - incident.created_at).total_seconds() / 60
        return tta
    
    def get_ttR(self, incident: Incident) -> Optional[float]:
        """Get Time to Resolve in minutes."""
        if incident.resolved_at is None:
            return None
        
        ttr = (incident.resolved_at - incident.created_at).total_seconds() / 60
        return ttr
    
    def get_sla_metrics(self, incidents: List[Incident]) -> Dict:
        """Get aggregate SLA metrics."""
        if not incidents:
            return {
                "total_incidents": 0,
                "response_sla_met": 0,
                "resolution_sla_met": 0,
                "avg_tta_minutes": 0,
                "avg_ttr_minutes": 0,
                "sla_compliance_percent": 0
            }
        
        response_met = sum(1 for inc in incidents if self.check_response_sla(inc))
        resolution_met = sum(1 for inc in incidents if self.check_resolution_sla(inc))
        
        ttas = [self.get_ttA(inc) for inc in incidents if self.get_ttA(inc)]
        ttrs = [self.get_ttR(inc) for inc in incidents if self.get_ttR(inc)]
        
        avg_tta = sum(ttas) / len(ttas) if ttas else 0
        avg_ttr = sum(ttrs) / len(ttrs) if ttrs else 0
        
        compliance = ((response_met + resolution_met) / (len(incidents) * 2)) * 100
        
        return {
            "total_incidents": len(incidents),
            "response_sla_met": response_met,
            "resolution_sla_met": resolution_met,
            "avg_tta_minutes": avg_tta,
            "avg_ttr_minutes": avg_ttr,
            "sla_compliance_percent": compliance
        }


class IncidentManager:
    """Main incident management orchestrator."""
    
    def __init__(self):
        self.incident_creator = IncidentCreator()
        self.sla_tracker = SLATracker()
        self.escalation_policies = {}
    
    def process_alert(self, alert: Dict, recommended_action: Optional[str] = None) -> Incident:
        """Process alert and create incident if needed."""
        incident = self.incident_creator.create_incident_from_alert(alert, recommended_action)
        return incident
    
    def acknowledge_incident(self, incident_id: str, assigned_to: Optional[str] = None) -> Incident:
        """Acknowledge an incident."""
        incident = self.incident_creator.get_incident(incident_id)
        if incident:
            incident.acknowledged_at = datetime.utcnow()
            incident.status = IncidentStatus.ACKNOWLEDGED
            incident.assigned_to = assigned_to
            logger.info(f"Incident acknowledged: {incident_id}")
        return incident
    
    def resolve_incident(self, incident_id: str, root_cause: str) -> Incident:
        """Resolve an incident and update external systems (Jira, PagerDuty, OpsGenie)."""
        incident = self.incident_creator.get_incident(incident_id)
        if incident:
            incident.resolved_at = datetime.utcnow()
            incident.status = IncidentStatus.RESOLVED
            incident.root_cause = root_cause
            logger.info(f"Incident resolved: {incident_id}")

            # Resolve in external systems (non-blocking background thread)
            if self.incident_creator.external_integrations:
                thread = threading.Thread(
                    target=self.incident_creator._resolve_in_external_systems_background,
                    args=(incident, root_cause),
                    daemon=True
                )
                thread.start()
        return incident
    
    def close_incident(self, incident_id: str) -> Incident:
        """Close an incident."""
        incident = self.incident_creator.get_incident(incident_id)
        if incident:
            incident.closed_at = datetime.utcnow()
            incident.status = IncidentStatus.CLOSED
            logger.info(f"Incident closed: {incident_id}")
        return incident
    
    def get_open_incidents(self, service: Optional[str] = None) -> List[Dict]:
        """Get open incidents."""
        incidents = self.incident_creator.get_open_incidents(service)
        return [inc.to_dict() for inc in incidents]
    
    def get_sla_metrics(self) -> Dict:
        """Get SLA metrics for all incidents."""
        incidents = list(self.incident_creator.incidents.values())
        return self.sla_tracker.get_sla_metrics(incidents)
