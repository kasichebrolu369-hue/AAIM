"""
FastAPI Models and Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


class AlertSeverityModel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class IncidentStatusModel(str, Enum):
    CREATED = "created"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class MetricDataModel(BaseModel):
    """Metric data point."""
    metric_name: str
    value: float
    service: str
    instance: str
    timestamp: Optional[datetime] = None


class AlertModel(BaseModel):
    """Alert response model."""
    id: str
    rule_id: str
    service: str
    instance: str
    metric: str
    value: float
    threshold: float
    severity: AlertSeverityModel
    message: str
    timestamp: datetime
    source: str = "rules_engine"


class EnrichedAlertModel(BaseModel):
    """Enriched alert with context."""
    alert: AlertModel
    related_metrics: Dict[str, float]
    related_alerts: List[str]
    ml_anomaly_score: Optional[float] = None
    recommended_action: Optional[str] = None
    enrichment_timestamp: datetime


class IncidentCreateModel(BaseModel):
    """Create incident request."""
    title: str
    description: str
    service: str
    instance: str
    severity: str
    tags: Optional[List[str]] = None


class IncidentUpdateModel(BaseModel):
    """Update incident request."""
    status: Optional[IncidentStatusModel] = None
    assigned_to: Optional[str] = None
    root_cause: Optional[str] = None


class IncidentModel(BaseModel):
    """Incident response model."""
    incident_id: str
    title: str
    description: str
    service: str
    instance: str
    severity: str
    status: str
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    external_references: Optional[Dict[str, Optional[str]]] = None
    root_cause: Optional[str] = None
    remediation_action: Optional[str] = None
    tags: Optional[List[str]] = None


class SLAMetricsModel(BaseModel):
    """SLA/SLO metrics."""
    total_incidents: int
    response_sla_met: int
    resolution_sla_met: int
    avg_tta_minutes: float
    avg_ttr_minutes: float
    sla_compliance_percent: float


class RemediationActionModel(BaseModel):
    """Remediation action response."""
    action: str
    service: str
    success: bool
    timestamp: datetime
    message: str
    duration_seconds: float


class HealthModel(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime
    version: str = "1.0.0"
