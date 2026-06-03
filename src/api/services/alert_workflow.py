"""
Alert Escalation and Workflow Management
Handles alert escalation policies, workflows, and SLA tracking
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class EscalationLevel(Enum):
    """Escalation levels"""
    LEVEL_1 = 1  # First responder
    LEVEL_2 = 2  # Team lead
    LEVEL_3 = 3  # Manager
    LEVEL_4 = 4  # Director


class AlertWorkflowStep(Enum):
    """Alert workflow steps"""
    CREATED = "created"
    ACKNOWLEDGED = "acknowledged"
    ESCALATED = "escalated"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class EscalationPolicy:
    """Escalation policy for alerts"""

    def __init__(
        self,
        policy_id: str,
        name: str,
        escalation_times: Dict[EscalationLevel, int],  # minutes
        notification_channels: Dict[EscalationLevel, List[str]],
        on_escalate: Optional[Callable] = None,
    ):
        self.policy_id = policy_id
        self.name = name
        self.escalation_times = escalation_times
        self.notification_channels = notification_channels
        self.on_escalate = on_escalate

    def get_escalation_delay(self, level: EscalationLevel) -> int:
        """Get escalation delay in minutes for a level"""
        return self.escalation_times.get(level, 30)

    def get_notification_channels(self, level: EscalationLevel) -> List[str]:
        """Get notification channels for escalation level"""
        return self.notification_channels.get(level, ["email"])


class AlertWorkflow:
    """Manages alert workflow and escalation"""

    def __init__(self):
        self.workflows: Dict[str, Dict] = {}
        self.escalation_policies: Dict[str, EscalationPolicy] = {}

    def create_workflow(
        self,
        alert_id: str,
        alert_type: str,
        severity: str,
        escalation_policy: Optional[EscalationPolicy] = None,
    ) -> Dict:
        """Create new alert workflow"""
        workflow = {
            "alert_id": alert_id,
            "alert_type": alert_type,
            "severity": severity,
            "current_step": AlertWorkflowStep.CREATED.value,
            "created_at": datetime.utcnow(),
            "steps_history": [
                {
                    "step": AlertWorkflowStep.CREATED.value,
                    "timestamp": datetime.utcnow(),
                    "details": "Alert created",
                }
            ],
            "current_escalation_level": EscalationLevel.LEVEL_1.value,
            "escalation_policy": escalation_policy.policy_id if escalation_policy else None,
            "last_escalated_at": None,
            "acknowledged_at": None,
            "resolved_at": None,
            "sla_status": "in_progress",
        }

        self.workflows[alert_id] = workflow
        logger.info(f"Workflow created for alert {alert_id}")
        return workflow

    def move_to_step(
        self,
        alert_id: str,
        next_step: AlertWorkflowStep,
        details: Optional[Dict] = None,
    ) -> Dict:
        """Move alert to next workflow step"""
        if alert_id not in self.workflows:
            raise ValueError(f"Workflow not found for alert {alert_id}")

        workflow = self.workflows[alert_id]
        details = details or {}

        # Record step transition
        workflow["steps_history"].append(
            {
                "step": next_step.value,
                "timestamp": datetime.utcnow(),
                "details": details,
            }
        )

        workflow["current_step"] = next_step.value

        if next_step == AlertWorkflowStep.ACKNOWLEDGED:
            workflow["acknowledged_at"] = datetime.utcnow()

        elif next_step == AlertWorkflowStep.RESOLVED:
            workflow["resolved_at"] = datetime.utcnow()
            workflow["sla_status"] = "met"

        logger.info(f"Workflow step {next_step.value} for alert {alert_id}")
        return workflow

    def escalate_alert(
        self,
        alert_id: str,
        escalation_policy: Optional[EscalationPolicy] = None,
    ) -> Dict:
        """Escalate alert to next level"""
        if alert_id not in self.workflows:
            raise ValueError(f"Workflow not found for alert {alert_id}")

        workflow = self.workflows[alert_id]

        # Get current level
        current_level = workflow["current_escalation_level"]

        # Escalate to next level
        next_level_value = current_level + 1
        if next_level_value > EscalationLevel.LEVEL_4.value:
            logger.warning(f"Alert {alert_id} already at maximum escalation level")
            return workflow

        workflow["current_escalation_level"] = next_level_value
        workflow["last_escalated_at"] = datetime.utcnow()

        # Move to escalated step
        self.move_to_step(
            alert_id,
            AlertWorkflowStep.ESCALATED,
            {
                "from_level": current_level,
                "to_level": next_level_value,
                "escalation_policy": escalation_policy.policy_id if escalation_policy else None,
            },
        )

        logger.info(f"Alert {alert_id} escalated from level {current_level} to {next_level_value}")
        return workflow

    def check_escalation_due(
        self,
        alert_id: str,
        escalation_policy: EscalationPolicy,
    ) -> bool:
        """Check if alert is due for escalation"""
        if alert_id not in self.workflows:
            return False

        workflow = self.workflows[alert_id]

        # Don't escalate if already resolved
        if workflow["current_step"] == AlertWorkflowStep.RESOLVED.value:
            return False

        # Check if unacknowledged and past escalation time
        if workflow["acknowledged_at"] is None:
            current_level = EscalationLevel(workflow["current_escalation_level"])
            delay_minutes = escalation_policy.get_escalation_delay(current_level)
            created_at = workflow["created_at"]
            elapsed_minutes = (datetime.utcnow() - created_at).total_seconds() / 60

            if elapsed_minutes > delay_minutes:
                return True

        return False

    def get_workflow(self, alert_id: str) -> Optional[Dict]:
        """Get workflow for alert"""
        return self.workflows.get(alert_id)

    def get_all_active_workflows(self) -> List[Dict]:
        """Get all active workflows"""
        return [
            w
            for w in self.workflows.values()
            if w["current_step"] != AlertWorkflowStep.CLOSED.value
        ]

    def get_due_for_escalation(
        self, escalation_policy: EscalationPolicy
    ) -> List[str]:
        """Get alerts due for escalation"""
        return [
            alert_id
            for alert_id in self.workflows
            if self.check_escalation_due(alert_id, escalation_policy)
        ]


class SLATracker:
    """Track alert SLA compliance"""

    def __init__(self, sla_config: Dict[str, Dict]):
        """
        Initialize SLA tracker

        sla_config format:
        {
            "critical": {"response_time": 15, "resolution_time": 60},  # minutes
            "warning": {"response_time": 30, "resolution_time": 240},
            "info": {"response_time": 120, "resolution_time": 480},
        }
        """
        self.sla_config = sla_config

    def check_response_sla(self, severity: str, created_at: datetime, acknowledged_at: Optional[datetime]) -> Dict:
        """Check if response SLA was met"""
        if acknowledged_at is None:
            return {
                "status": "pending",
                "severity": severity,
                "sla_minutes": self.sla_config.get(severity, {}).get("response_time", 0),
            }

        sla_minutes = self.sla_config.get(severity, {}).get("response_time", 0)
        elapsed_minutes = (acknowledged_at - created_at).total_seconds() / 60

        return {
            "status": "met" if elapsed_minutes <= sla_minutes else "violated",
            "severity": severity,
            "sla_minutes": sla_minutes,
            "elapsed_minutes": round(elapsed_minutes, 2),
        }

    def check_resolution_sla(
        self, severity: str, created_at: datetime, resolved_at: Optional[datetime]
    ) -> Dict:
        """Check if resolution SLA was met"""
        if resolved_at is None:
            return {
                "status": "pending",
                "severity": severity,
                "sla_minutes": self.sla_config.get(severity, {}).get("resolution_time", 0),
            }

        sla_minutes = self.sla_config.get(severity, {}).get("resolution_time", 0)
        elapsed_minutes = (resolved_at - created_at).total_seconds() / 60

        return {
            "status": "met" if elapsed_minutes <= sla_minutes else "violated",
            "severity": severity,
            "sla_minutes": sla_minutes,
            "elapsed_minutes": round(elapsed_minutes, 2),
        }

    def get_sla_report(self, alerts: List[Dict]) -> Dict:
        """Generate SLA report for alerts"""
        report = {
            "total_alerts": len(alerts),
            "by_severity": {},
            "sla_compliance_rate": 0.0,
        }

        for severity in ["critical", "warning", "info"]:
            severity_alerts = [a for a in alerts if a.get("severity") == severity]
            if not severity_alerts:
                continue

            met_count = 0
            for alert in severity_alerts:
                response_sla = self.check_response_sla(
                    severity, alert["created_at"], alert.get("acknowledged_at")
                )
                resolution_sla = self.check_resolution_sla(
                    severity, alert["created_at"], alert.get("resolved_at")
                )

                if response_sla["status"] == "met" and resolution_sla["status"] == "met":
                    met_count += 1

            report["by_severity"][severity] = {
                "total": len(severity_alerts),
                "met": met_count,
                "violated": len(severity_alerts) - met_count,
                "compliance_rate": (met_count / len(severity_alerts) * 100) if severity_alerts else 0,
            }

        # Overall compliance
        total_met = sum(s["met"] for s in report["by_severity"].values())
        report["sla_compliance_rate"] = (
            (total_met / report["total_alerts"] * 100) if report["total_alerts"] > 0 else 100
        )

        return report
