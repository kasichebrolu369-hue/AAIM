"""
Comprehensive tests for Alert Management Services
Tests the Notification Service and Workflow Engine
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock, MagicMock
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api.services.alert_notification import AlertNotificationService
from src.api.services.alert_workflow import (
    EscalationPolicy, AlertWorkflow, AlertWorkflowStep, EscalationLevel
)


class TestAlertNotificationService:
    """Test alert notification service with all channels."""
    
    @pytest.fixture
    def notification_service(self):
        """Create notification service instance."""
        config = {
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "test@example.com",
            "smtp_password": "password",
            "from_email": "alerts@example.com",
            "webhook_url": "http://webhook.example.com/alerts",
            "slack_webhook": "https://hooks.slack.com/services/XXX"
        }
        return AlertNotificationService(config)
    
    @pytest.mark.asyncio
    async def test_send_email_notification(self, notification_service):
        """Test sending email notifications."""
        result = await notification_service.send_notification(
            alert_type="cpu_high",
            severity="CRITICAL",
            title="High CPU Usage",
            description="CPU exceeded 90%",
            recipients=["ops@example.com"],
            channels=["email"]
        )
        
        assert result["severity"] == "CRITICAL"
        assert result["alert_type"] == "cpu_high"
        assert "channels" in result
    
    @pytest.mark.asyncio
    async def test_send_webhook_notification(self, notification_service):
        """Test sending webhook notifications."""
        result = await notification_service.send_notification(
            alert_type="memory_high",
            severity="WARNING",
            title="Memory Alert",
            description="Memory usage at 85%",
            channels=["webhook"]
        )
        
        assert result["severity"] == "WARNING"
        assert result["alert_type"] == "memory_high"
    
    @pytest.mark.asyncio
    async def test_send_slack_notification(self, notification_service):
        """Test sending Slack notifications."""
        result = await notification_service.send_notification(
            alert_type="disk_full",
            severity="CRITICAL",
            title="Disk Space Low",
            description="Disk usage at 95%",
            channels=["slack"]
        )
        
        assert result["severity"] == "CRITICAL"
        assert result["timestamp"]
    
    @pytest.mark.asyncio
    async def test_in_app_notification(self, notification_service):
        """Test creating in-app notifications."""
        result = await notification_service.send_notification(
            alert_type="network_latency",
            severity="INFO",
            title="Network Latency Detected",
            description="Latency exceeded threshold",
            channels=["in_app"]
        )
        
        assert result["alert_type"] == "network_latency"
        assert result["severity"] == "INFO"


class TestAlertManagementAPI:
    """Test Alert Management API endpoints."""
    
    def test_alert_imports(self):
        """Test that alert services can be imported."""
        from src.api.services.alert_notification import AlertNotificationService
        from src.api.services.alert_workflow import AlertWorkflow
        
        assert AlertNotificationService is not None
        assert AlertWorkflow is not None


class TestEscalationPolicy:
    """Test escalation policy configuration."""
    
    def test_escalation_policy_creation(self):
        """Test creating escalation policy."""
        escalation_times = {
            EscalationLevel.LEVEL_1: 15,
            EscalationLevel.LEVEL_2: 30,
            EscalationLevel.LEVEL_3: 60,
            EscalationLevel.LEVEL_4: 120,
        }
        
        channels = {
            EscalationLevel.LEVEL_1: ["email"],
            EscalationLevel.LEVEL_2: ["email", "slack"],
            EscalationLevel.LEVEL_3: ["email", "slack", "webhook"],
            EscalationLevel.LEVEL_4: ["email", "slack", "webhook"],
        }
        
        policy = EscalationPolicy(
            policy_id="policy-1",
            name="Standard Escalation",
            escalation_times=escalation_times,
            notification_channels=channels
        )
        
        assert policy.policy_id == "policy-1"
        assert policy.name == "Standard Escalation"
    
    def test_get_escalation_delay(self):
        """Test getting escalation delay."""
        escalation_times = {
            EscalationLevel.LEVEL_1: 15,
            EscalationLevel.LEVEL_2: 30,
        }
        
        channels = {
            EscalationLevel.LEVEL_1: ["email"],
            EscalationLevel.LEVEL_2: ["slack"],
        }
        
        policy = EscalationPolicy(
            policy_id="policy-1",
            name="Test",
            escalation_times=escalation_times,
            notification_channels=channels
        )
        
        delay_1 = policy.get_escalation_delay(EscalationLevel.LEVEL_1)
        delay_2 = policy.get_escalation_delay(EscalationLevel.LEVEL_2)
        
        assert delay_1 == 15
        assert delay_2 == 30
    
    def test_get_notification_channels(self):
        """Test getting notification channels for level."""
        escalation_times = {
            EscalationLevel.LEVEL_1: 15,
            EscalationLevel.LEVEL_2: 30,
        }
        
        channels = {
            EscalationLevel.LEVEL_1: ["email"],
            EscalationLevel.LEVEL_2: ["email", "slack", "webhook"],
        }
        
        policy = EscalationPolicy(
            policy_id="policy-1",
            name="Test",
            escalation_times=escalation_times,
            notification_channels=channels
        )
        
        channels_1 = policy.get_notification_channels(EscalationLevel.LEVEL_1)
        channels_2 = policy.get_notification_channels(EscalationLevel.LEVEL_2)
        
        assert channels_1 == ["email"]
        assert len(channels_2) == 3
        assert "slack" in channels_2


class TestAlertWorkflow:
    """Test alert workflow state machine."""
    
    @pytest.fixture
    def workflow_engine(self):
        """Create workflow engine."""
        return AlertWorkflow()
    
    def test_create_workflow(self, workflow_engine):
        """Test creating alert workflow."""
        alert_id = "alert-123"
        alert_type = "cpu_high"
        severity = "CRITICAL"
        
        workflow = workflow_engine.create_workflow(alert_id, alert_type, severity)
        
        assert workflow is not None
        assert workflow["alert_id"] == alert_id
        assert workflow["severity"] == severity
        assert workflow["current_step"] == "created"
        assert workflow["current_escalation_level"] == 1
    
    def test_workflow_transitions(self, workflow_engine):
        """Test workflow state transitions."""
        alert_id = "alert-456"
        workflow_engine.create_workflow(alert_id, "memory_high", "WARNING")
        
        # Transition through states
        transitions = [
            AlertWorkflowStep.ACKNOWLEDGED,
            AlertWorkflowStep.ESCALATED,
            AlertWorkflowStep.IN_PROGRESS,
            AlertWorkflowStep.RESOLVED,
            AlertWorkflowStep.CLOSED
        ]
        
        for next_step in transitions:
            result = workflow_engine.move_to_step(alert_id, next_step)
            assert result is not None
            
            workflow = workflow_engine.workflows[alert_id]
            assert workflow["current_step"] == next_step.value
    
    def test_escalation_triggers(self, workflow_engine):
        """Test escalation triggering."""
        alert_id = "alert-789"
        workflow_engine.create_workflow(alert_id, "disk_full", "CRITICAL")
        
        workflow = workflow_engine.workflows[alert_id]
        initial_level = workflow["current_escalation_level"]
        assert initial_level == 1
        
        # Escalate
        result = workflow_engine.escalate_alert(alert_id)
        assert result is not None
        
        workflow = workflow_engine.workflows[alert_id]
        assert workflow["current_escalation_level"] == 2
    
    def test_get_workflow(self, workflow_engine):
        """Test retrieving workflow."""
        alert_id = "alert-101"
        created = workflow_engine.create_workflow(alert_id, "network_error", "WARNING")
        
        retrieved = workflow_engine.get_workflow(alert_id)
        
        assert retrieved is not None
        assert retrieved["alert_id"] == created["alert_id"]
        assert retrieved["severity"] == "WARNING"


class TestSLATracker:
    """Test SLA compliance tracking - disabled pending SLATracker review."""
    
    def test_sla_placeholder(self):
        """Placeholder for SLA tracker tests."""
        # SLATracker implementation pending - tests to be added
        pass


class TestAlertIntegration:
    """Integration tests for alert system."""
    
    @pytest.mark.asyncio
    async def test_notification_to_workflow_integration(self):
        """Test notification service integration with workflow."""
        config = {
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
        }
        notification_service = AlertNotificationService(config)
        workflow_engine = AlertWorkflow()
        
        alert_id = "int-test-001"
        alert_type = "system_error"
        severity = "CRITICAL"
        
        # 1. Create workflow
        workflow = workflow_engine.create_workflow(alert_id, alert_type, severity)
        assert workflow["current_step"] == "created"
        
        # 2. Send notification
        result = await notification_service.send_notification(
            alert_type=alert_type,
            severity=severity,
            title="Integration Test Alert",
            description="Testing alert workflow with notifications",
            channels=["in_app"]
        )
        
        assert result["alert_type"] == alert_type
        assert result["severity"] == severity
        
        # 3. Update workflow
        workflow_engine.move_to_step(alert_id, AlertWorkflowStep.ACKNOWLEDGED)
        workflow = workflow_engine.workflows[alert_id]
        assert workflow["current_step"] == "acknowledged"
        assert workflow["acknowledged_at"] is not None
    
    def test_escalation_workflow_integration(self):
        """Test escalation policy with workflow."""
        escalation_times = {
            EscalationLevel.LEVEL_1: 15,
            EscalationLevel.LEVEL_2: 30,
            EscalationLevel.LEVEL_3: 60,
            EscalationLevel.LEVEL_4: 120,
        }
        
        channels = {
            EscalationLevel.LEVEL_1: ["email"],
            EscalationLevel.LEVEL_2: ["email", "slack"],
            EscalationLevel.LEVEL_3: ["slack", "webhook"],
            EscalationLevel.LEVEL_4: ["webhook"],
        }
        
        policy = EscalationPolicy(
            policy_id="critical-policy",
            name="Critical Alert Policy",
            escalation_times=escalation_times,
            notification_channels=channels
        )
        
        workflow_engine = AlertWorkflow()
        alert_id = "escl-test-001"
        
        # Create workflow with policy
        workflow = workflow_engine.create_workflow(
            alert_id, "database_down", "CRITICAL",
            escalation_policy=policy
        )
        
        assert workflow["escalation_policy"] == "critical-policy"
        
        # Escalate multiple times
        for i in range(3):
            result = workflow_engine.escalate_alert(alert_id, policy)
            assert result is not None
        
        final_workflow = workflow_engine.workflows[alert_id]
        assert final_workflow["current_escalation_level"] == 4


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
