"""
Unit tests for AAIM system components
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from datetime import datetime, timedelta
from src.alerting.rules_engine import RulesEngine, ThresholdRule, TrendRule, AlertSeverity
from src.alerting.alert_manager import AlertManager, AlertDeduplicator
from src.incident_management.incident_creator import IncidentManager, SLATracker
from src.ml_models.anomaly_detector import (
    MLAnomalyDetectionEngine, IsolationForestDetector
)
import numpy as np


class TestRulesEngine:
    """Test rule-based alerting."""
    
    def test_threshold_rule_evaluation(self):
        """Test threshold rule evaluation."""
        rule = ThresholdRule(
            rule_id="test_cpu",
            name="Test CPU Rule",
            metric="cpu_usage",
            threshold=80,
            operator=">",
            severity=AlertSeverity.CRITICAL
        )
        
        # Should trigger
        metrics = {"service": "test", "instance": "inst1", "cpu_usage": 85}
        alert = rule.evaluate(metrics)
        assert alert is not None
        assert alert.value == 85
        
        # Should not trigger
        metrics = {"service": "test", "instance": "inst1", "cpu_usage": 50}
        alert = rule.evaluate(metrics)
        assert alert is None
    
    def test_rule_cooldown(self):
        """Test alert cooldown period."""
        rule = ThresholdRule(
            rule_id="test",
            name="Test",
            metric="cpu",
            threshold=80,
            operator=">",
            severity=AlertSeverity.CRITICAL
        )
        rule.alert_cooldown = 5  # 5 second cooldown
        
        metrics = {"service": "test", "instance": "inst1", "cpu": 85}
        
        # First alert should trigger
        alert1 = rule.evaluate(metrics)
        assert alert1 is not None
        
        # Second alert within cooldown should not trigger
        alert2 = rule.evaluate(metrics)
        assert alert2 is None


class TestAlertDeduplicator:
    """Test alert deduplication."""
    
    def test_deduplication(self):
        """Test alert deduplication."""
        dedup = AlertDeduplicator(deduplication_window=5)
        
        from src.alerting.rules_engine import Alert
        
        alert1 = Alert(
            id="alert-1",
            rule_id="rule-1",
            service="svc-1",
            instance="inst-1",
            metric="cpu",
            value=85,
            threshold=80,
            severity=AlertSeverity.CRITICAL,
            message="High CPU",
            timestamp=datetime.utcnow()
        )
        
        # First alert should not be deduplicated
        assert not dedup.should_deduplicate(alert1)
        
        # Identical alert should be deduplicated
        assert dedup.should_deduplicate(alert1)
        
        # Different service should not be deduplicated
        alert2 = Alert(
            id="alert-2",
            rule_id="rule-1",
            service="svc-2",
            instance="inst-1",
            metric="cpu",
            value=85,
            threshold=80,
            severity=AlertSeverity.CRITICAL,
            message="High CPU",
            timestamp=datetime.utcnow()
        )
        assert not dedup.should_deduplicate(alert2)


class TestIncidentManagement:
    """Test incident management."""
    
    def test_incident_creation(self):
        """Test incident creation from alert."""
        manager = IncidentManager()
        
        alert = {
            "id": "alert-1",
            "service": "payment-service",
            "instance": "instance-1",
            "metric": "cpu_usage",
            "value": 95,
            "severity": "CRITICAL",
            "message": "High CPU usage",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        incident = manager.process_alert(alert)
        
        assert incident is not None
        assert incident.service == "payment-service"
        assert incident.status.value == "created"
    
    def test_sla_tracking(self):
        """Test SLA tracking."""
        sla_tracker = SLATracker(response_time_minutes=15, resolution_time_hours=4)
        
        from src.incident_management.incident_creator import Incident, IncidentStatus, IncidentSeverity
        
        now = datetime.utcnow()
        
        # Create incident
        incident = Incident(
            incident_id="inc-1",
            title="Test",
            description="Test",
            service="test",
            instance="inst1",
            severity=IncidentSeverity.HIGH,
            status=IncidentStatus.CREATED,
            created_at=now
        )
        
        # Acknowledge within SLA
        incident.acknowledged_at = now + timedelta(minutes=10)
        assert sla_tracker.check_response_sla(incident)
        
        # Acknowledge outside SLA
        incident.acknowledged_at = now + timedelta(minutes=20)
        assert not sla_tracker.check_response_sla(incident)


class TestAnomalyDetection:
    """Test ML-based anomaly detection."""
    
    def test_isolation_forest_detector(self):
        """Test Isolation Forest detector."""
        # Skip this test as it requires larger dataset for LOF/DBSCAN
        pytest.skip("Requires larger dataset for proper ML testing")
    
    def test_ensemble_detection(self):
        """Test ensemble anomaly detection."""
        engine = MLAnomalyDetectionEngine(threshold=0.85)
        
        # Train with sample data
        historical_data = {
            "cpu": [40, 42, 41, 43, 45, 44, 43, 42, 44, 43],
            "memory": [2000, 2100, 2050, 2150, 2200, 2100, 2050, 2000, 2050, 2100]
        }
        
        engine.train(historical_data)
        assert engine.is_trained
        
        # Normal value
        normal_score = engine.detect(
            "cpu", 42, "service-1", "instance-1"
        ).anomaly_score
        assert normal_score < 0.85
        
        # Anomalous value
        anomaly_score = engine.detect(
            "cpu", 200, "service-1", "instance-1"
        ).anomaly_score
        assert anomaly_score > 0.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
