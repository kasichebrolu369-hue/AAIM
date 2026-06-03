"""
External Integration Stubs for Incident Management

Provides interfaces for Jira, PagerDuty, and OpsGenie integration.
These are placeholder implementations that can be extended with actual API calls.
"""

import os
import logging
import requests
from typing import Optional
from datetime import datetime

try:
    from jira import JIRA
    JIRA_AVAILABLE = True
except ImportError:
    JIRA_AVAILABLE = False

try:
    import pdpyras
    PAGERDUTY_AVAILABLE = True
except ImportError:
    PAGERDUTY_AVAILABLE = False


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JiraIntegration:
    """Jira integration for incident management."""
    
    def __init__(self):
        self.jira_url = os.getenv("JIRA_URL")
        self.jira_user = os.getenv("JIRA_USER")
        self.jira_token = os.getenv("JIRA_API_TOKEN")
        self.project_key = os.getenv("JIRA_PROJECT_KEY", "OPS")
        
        if JIRA_AVAILABLE:
            try:
                self.client = JIRA(
                    self.jira_url,
                    basic_auth=(self.jira_user, self.jira_token),
                    timeout=10
                )
                logger.info("Jira integration initialized")
            except Exception as e:
                logger.error(f"Error initializing Jira client: {e}")
                self.client = None
        else:
            self.client = None
    
    def create_incident(self, incident) -> Optional[str]:
        """Create incident in Jira."""
        if not self.client:
            logger.warning("Jira client not available")
            return None
        
        try:
            # Determine available issue type (prefer Incident, fallback to Task/Bug)
            issue_type = self._get_issue_type()
            
            # Clean labels - Jira labels can't contain spaces
            labels = [tag.replace(' ', '_') for tag in (incident.tags or [])]
            
            issue_dict = {
                'project': {'key': self.project_key},
                'summary': incident.title[:255],  # Jira summary max length
                'description': incident.description,
                'issuetype': {'name': issue_type},
                'labels': labels,
            }
            
            # Only set priority if available
            try:
                issue_dict['priority'] = {'name': self._map_severity_to_priority(incident.severity.value)}
            except Exception:
                pass
            
            new_issue = self.client.create_issue(fields=issue_dict)
            logger.info(f"Created Jira issue: {new_issue.key}")
            return new_issue.key
        except Exception as e:
            logger.error(f"Error creating Jira issue: {e}")
            return None
    
    def _get_issue_type(self) -> str:
        """Get available issue type, preferring Incident > Task > Bug."""
        try:
            project = self.client.project(self.project_key)
            issue_types = [it.name for it in self.client.issue_types_for_project(project.id)]
            for preferred in ['Incident', 'Task', 'Bug', 'Story']:
                if preferred in issue_types:
                    return preferred
            return issue_types[0] if issue_types else 'Task'
        except Exception:
            return 'Task'
    
    def update_incident(self, jira_key: str, status: str, comment: str) -> bool:
        """Update incident in Jira."""
        if not self.client:
            return False
        
        try:
            issue = self.client.issue(jira_key)
            issue.update(summary=f"[{status}] {issue.fields.summary}")
            self.client.add_comment(issue, comment)
            logger.info(f"Updated Jira issue: {jira_key}")
            return True
        except Exception as e:
            logger.error(f"Error updating Jira issue: {e}")
            return False

    def resolve_incident(self, jira_key: str, resolution_comment: str) -> bool:
        """Resolve/close a Jira issue by transitioning to Done/Resolved status."""
        if not self.client:
            return False

        try:
            issue = self.client.issue(jira_key)

            # Find the Done/Resolved transition
            transitions = self.client.transitions(issue)
            done_transition_id = None
            for t in transitions:
                if t['name'].lower() in ['done', 'resolved', 'resolve', 'close', 'closed', 'complete']:
                    done_transition_id = t['id']
                    break

            if done_transition_id:
                self.client.transition_issue(issue, done_transition_id)
                logger.info(f"Transitioned Jira issue {jira_key} to Done/Resolved")
            else:
                available = [t['name'] for t in transitions]
                logger.warning(f"No Done/Resolved transition found for {jira_key}. Available: {available}")
                # Fallback: update summary with RESOLVED prefix
                issue.update(summary=f"[RESOLVED] {issue.fields.summary}")

            # Add resolution comment
            self.client.add_comment(issue, resolution_comment)
            logger.info(f"Resolved Jira issue: {jira_key}")
            return True
        except Exception as e:
            logger.error(f"Error resolving Jira issue {jira_key}: {e}")
            return False

    def _map_severity_to_priority(self, severity: str) -> str:
        """Map incident severity to Jira priority."""
        mapping = {
            "info": "Low",
            "low": "Low",
            "medium": "Medium",
            "high": "High",
            "critical": "Highest"
        }
        return mapping.get(severity, "Medium")


class PagerDutyIntegration:
    """PagerDuty integration for incident management."""
    
    def __init__(self):
        self.api_key = os.getenv("PAGERDUTY_API_KEY")
        self.service_id = os.getenv("PAGERDUTY_SERVICE_ID")
        self.base_url = "https://api.pagerduty.com"
        
        if PAGERDUTY_AVAILABLE:
            try:
                self.session = pdpyras.APISession(
                    self.api_key,
                    default_from=os.getenv("PAGERDUTY_EMAIL", "operations@example.com")
                )
                logger.info("PagerDuty integration initialized")
            except Exception as e:
                logger.error(f"Error initializing PagerDuty client: {e}")
                self.session = None
        else:
            self.session = None
    
    def create_incident(self, incident) -> Optional[str]:
        """Create incident in PagerDuty."""
        if not self.session and not self.api_key:
            logger.warning("PagerDuty not available")
            return None
        
        try:
            headers = {
                'Authorization': f'Token token={self.api_key}',
                'Accept': 'application/vnd.pagerduty+json;version=2',
                'Content-Type': 'application/json',
                'From': os.getenv("PAGERDUTY_EMAIL", "operations@example.com")
            }
            
            payload = {
                'incident': {
                    'type': 'incident',
                    'title': incident.title,
                    'service': {
                        'id': self.service_id,
                        'type': 'service_reference'
                    },
                    'urgency': self._map_severity_to_urgency(incident.severity.value),
                    'body': {
                        'type': 'incident_body',
                        'details': incident.description
                    }
                }
            }
            
            response = requests.post(
                f"{self.base_url}/incidents",
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 201:
                resp_data = response.json()
                if 'incident' in resp_data:
                    pd_id = resp_data['incident']['id']
                elif 'incidents' in resp_data:
                    pd_id = resp_data['incidents'][0]['id']
                else:
                    pd_id = 'unknown'
                logger.info(f"Created PagerDuty incident: {pd_id}")
                return str(pd_id)
            else:
                logger.error(f"Error creating PagerDuty incident: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error creating PagerDuty incident: {e}")
            return None

    def resolve_incident(self, pd_incident_id: str) -> bool:
        """Resolve a PagerDuty incident by updating its status to resolved."""
        if not self.api_key:
            return False

        try:
            headers = {
                'Authorization': f'Token token={self.api_key}',
                'Accept': 'application/vnd.pagerduty+json;version=2',
                'Content-Type': 'application/json',
                'From': os.getenv("PAGERDUTY_EMAIL", "operations@example.com")
            }

            payload = {
                'incident': {
                    'type': 'incident_reference',
                    'status': 'resolved'
                }
            }

            response = requests.put(
                f"{self.base_url}/incidents/{pd_incident_id}",
                json=payload,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                logger.info(f"Resolved PagerDuty incident: {pd_incident_id}")
                return True
            else:
                logger.error(f"Error resolving PagerDuty incident {pd_incident_id}: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error resolving PagerDuty incident {pd_incident_id}: {e}")
            return False

    def _map_severity_to_urgency(self, severity: str) -> str:
        """Map severity to PagerDuty urgency."""
        if severity in ["high", "critical"]:
            return "high"
        return "low"


class OpsGenieIntegration:
    """OpsGenie integration for incident management."""
    
    def __init__(self):
        self.api_key = os.getenv("OPSGENIE_API_KEY")
        self.region = os.getenv("OPSGENIE_REGION", "us")
        self.base_url = f"https://api.opsgenie.com/v2" if self.region == "us" else f"https://api.eu.opsgenie.com/v2"
    
    def create_incident(self, incident) -> Optional[str]:
        """Create alert in OpsGenie."""
        if not self.api_key:
            logger.warning("OpsGenie API key not configured")
            return None
        
        try:
            headers = {
                'Authorization': f'GenieKey {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'message': incident.title,
                'description': incident.description,
                'priority': self._map_severity_to_priority(incident.severity.value),
                'service': incident.service,
                'tags': incident.tags or [],
                'details': {
                    'instance': incident.instance,
                    'incident_id': incident.incident_id,
                    'remediation_action': incident.remediation_action
                }
            }
            
            response = requests.post(
                f"{self.base_url}/alerts",
                json=data,
                headers=headers
            )
            
            if response.status_code == 202:
                alert_id = response.json()['data']['alertId']
                logger.info(f"Created OpsGenie alert: {alert_id}")
                return alert_id
            else:
                logger.error(f"Error creating OpsGenie alert: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error creating OpsGenie alert: {e}")
            return None
    
    def resolve_incident(self, alert_id: str) -> bool:
        """Close an OpsGenie alert after successful remediation."""
        if not self.api_key:
            return False

        try:
            headers = {
                'Authorization': f'GenieKey {self.api_key}',
                'Content-Type': 'application/json'
            }

            response = requests.post(
                f"{self.base_url}/alerts/{alert_id}/close",
                json={
                    'source': 'AAIM Auto-Remediation',
                    'note': 'Automatically resolved after successful remediation'
                },
                headers=headers,
                timeout=10
            )

            if response.status_code in [200, 202]:
                logger.info(f"Closed OpsGenie alert: {alert_id}")
                return True
            else:
                logger.error(f"Error closing OpsGenie alert {alert_id}: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error closing OpsGenie alert {alert_id}: {e}")
            return False

    def _map_severity_to_priority(self, severity: str) -> str:
        """Map severity to OpsGenie priority."""
        mapping = {
            "info": "P4",
            "low": "P4",
            "medium": "P3",
            "high": "P2",
            "critical": "P1"
        }
        return mapping.get(severity, "P3")
