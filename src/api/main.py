"""
FastAPI Main Application

AAIM System REST API with:
- Alert management
- Incident management
- SLA/SLO tracking
- Remediation orchestration
- Health checks
"""

import os
import time
import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi.responses import Response

from .models import (
    AlertModel, EnrichedAlertModel, IncidentModel, IncidentUpdateModel,
    SLAMetricsModel, RemediationActionModel, HealthModel,
    MetricDataModel
)
from .config import load_alert_config
from .routes import alerts_webhook
from .routes import alerts as alerts_router
from .services.alert_notification import AlertNotificationService
from ..alerting.rules_engine import RulesEngine, Alert, AlertSeverity
from ..alerting.alert_manager import AlertManager
from ..incident_management.incident_creator import IncidentManager
from ..ml_models.anomaly_detector import MLAnomalyDetectionEngine
from ..remediation.remediation_engine import AutoRemediationOrchestrator


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AAIM System API",
    description="Automated Alerting & Incident Management System",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include alert webhook routes
app.include_router(alerts_webhook.router)

# Include alerts CRUD routes
app.include_router(alerts_router.router, prefix="/api")


@app.middleware("http")
async def track_request_latency(request: Request, call_next):
    """Middleware to observe API request duration for Prometheus histogram."""
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    endpoint = request.url.path
    api_latency.labels(endpoint=endpoint).observe(duration)
    return response

# Prometheus metrics
api_requests = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
api_latency = Histogram('api_request_duration_seconds', 'API request latency', ['endpoint'])

# Pipeline Prometheus metrics (all layers → Layer 6 visibility)
metrics_ingested = Counter('metrics_ingested_total', 'Total metric data points ingested', ['service'])
alerts_total = Counter('alerts_total', 'Total alerts generated', ['source', 'severity'])
incidents_total = Counter('incidents_total', 'Total incidents created', ['severity'])
remediation_total = Counter('remediation_actions_total', 'Total remediation actions', ['action', 'result'])
remediation_duration = Histogram('remediation_duration_seconds', 'Remediation action duration', ['action'])
ml_models_trained = Gauge('ml_models_trained', 'Number of ML models currently trained')
ml_anomaly_score = Histogram('ml_anomaly_score', 'ML ensemble anomaly scores', ['service'])

# Initialize system components
rules_engine = RulesEngine()
alert_manager = AlertManager()
incident_manager = IncidentManager()
ml_engine = MLAnomalyDetectionEngine()
auto_remediation = AutoRemediationOrchestrator()

# Store ML anomaly detection history
ml_anomaly_history: List[dict] = []

# Initialize Alert Notification Service from environment configuration
alert_notification_service: Optional[AlertNotificationService] = None


@app.on_event("startup")
async def startup_event():
    """Initialize on startup."""
    global alert_notification_service
    logger.info("AAIM System API starting up...")
    
    # Initialize Alert Notification Service from environment
    try:
        alert_config = load_alert_config()
        alert_notification_service = AlertNotificationService(config=alert_config)
        logger.info(
            f"Alert Notification Service initialized: "
            f"SMTP={alert_config.get('smtp_user', 'not configured')}, "
            f"Webhook={bool(alert_config.get('webhook_url'))}, "
            f"Slack={bool(alert_config.get('slack_webhook'))}"
        )
    except Exception as e:
        logger.warning(f"Failed to initialize Alert Notification Service: {e}")
        alert_notification_service = None
    
    # Train ML models with realistic baseline data
    try:
        # Use enough training samples (50+) so models learn normal distributions
        np_rng = __import__('numpy').random.RandomState(42)
        sample_data = {
            "cpu_usage": list(np_rng.normal(45, 10, 100).clip(5, 75)),      # normal: 25-65%
            "memory_usage": list(np_rng.normal(3000, 800, 100).clip(500, 5500)),  # normal: 1-5 GB
            "network_latency": list(np_rng.normal(80, 30, 100).clip(10, 200)),    # normal: 20-150ms
            "error_rate": list(np_rng.normal(2, 1.5, 100).clip(0, 7))             # normal: 0-7%
        }
        ml_engine.train(sample_data)
        ml_models_trained.set(len(ml_engine.detectors))
        logger.info("ML models trained successfully with baseline profile")
    except Exception as e:
        logger.warning(f"Error training ML models: {e}")


async def _send_notification_background(
    notification_service: AlertNotificationService,
    alert_dict: dict,
    incident_id: str,
    recipients: List[str],
):
    """Send email/in-app notification in the background (fire-and-forget)."""
    try:
        await notification_service.send_notification(
            alert_type=alert_dict.get("rule_id", "unknown"),
            severity=alert_dict.get("severity", "info"),
            title=alert_dict.get("message", "AAIM Alert"),
            description=(
                f"Service: {alert_dict.get('service', 'N/A')}\n"
                f"Instance: {alert_dict.get('instance', 'N/A')}\n"
                f"Metric: {alert_dict.get('metric', 'N/A')}\n"
                f"Value: {alert_dict.get('value', 'N/A')}\n"
                f"Threshold: {alert_dict.get('threshold', 'N/A')}\n"
                f"Incident: {incident_id}"
            ),
            recipients=recipients,
            metadata={
                "incident_id": incident_id,
                "service": alert_dict.get("service", ""),
                "value": str(alert_dict.get("value", "")),
                "threshold": str(alert_dict.get("threshold", "")),
            },
            channels=["email", "in_app"],
        )
        logger.info(f"Email notification sent for alert {alert_dict.get('rule_id')}")
    except Exception as e:
        logger.warning(f"Background email notification failed: {e}")


@app.get("/health", response_model=HealthModel)
async def health_check():
    """Health check endpoint."""
    return HealthModel(status="healthy", timestamp=datetime.utcnow())


@app.post("/metrics/ingest", status_code=202)
async def ingest_metrics(metrics: List[MetricDataModel]):
    """Ingest metrics and process rules."""
    api_requests.labels(method="POST", endpoint="/metrics/ingest", status=202).inc()
    
    total_threshold_alerts = 0
    total_ml_anomalies = 0
    total_incidents = 0
    total_remediations = 0
    total_remediations_success = 0
    
    try:
        # Group metrics by service+instance so rules can evaluate across metrics
        grouped = {}
        for metric in metrics:
            key = f"{metric.service}:{metric.instance}"
            if key not in grouped:
                grouped[key] = {"service": metric.service, "instance": metric.instance}
            grouped[key][metric.metric_name] = metric.value
        
        for key, metrics_dict in grouped.items():
            service = metrics_dict.get("service", "unknown")
            instance = metrics_dict.get("instance", "unknown")
            ml_metric_keys = [k for k in metrics_dict if k not in ("service", "instance")]
            for mk in ml_metric_keys:
                metrics_ingested.labels(service=service).inc()

            # ── Layer 1: Threshold-based rules ──
            alerts = rules_engine.evaluate(metrics_dict)
            for a in alerts:
                alerts_total.labels(source='threshold', severity=a.severity.value if hasattr(a.severity, 'value') else str(a.severity)).inc()
            total_threshold_alerts += len(alerts)
            
            # ── Layer 2: ML Ensemble Anomaly Detection ──
            
            for metric_name in ml_metric_keys:
                value = metrics_dict[metric_name]
                try:
                    anomaly_result = ml_engine.detect(
                        metric_name=metric_name,
                        value=value,
                        service=service,
                        instance=instance
                    )
                    
                    # Store ML result for API visibility
                    ml_record = {
                        "metric_name": anomaly_result.metric_name,
                        "value": float(anomaly_result.value),
                        "anomaly_score": round(float(anomaly_result.anomaly_score), 4),
                        "is_anomaly": bool(anomaly_result.is_anomaly),
                        "detection_algorithm": anomaly_result.detection_algorithm,
                        "service": anomaly_result.service,
                        "instance": anomaly_result.instance,
                        "timestamp": anomaly_result.timestamp.isoformat()
                    }
                    ml_anomaly_history.append(ml_record)
                    ml_anomaly_score.labels(service=service).observe(anomaly_result.anomaly_score)
                    # Keep last 500 records
                    if len(ml_anomaly_history) > 500:
                        del ml_anomaly_history[:len(ml_anomaly_history) - 500]
                    
                    # If ML ensemble flags anomaly AND no threshold rule already caught it,
                    # create an ML-based alert
                    if anomaly_result.is_anomaly:
                        rule_already_fired = any(
                            a.metric == metric_name and a.service == service
                            for a in alerts
                        )
                        if not rule_already_fired:
                            ml_alert = Alert(
                                id=f"alert-ml_{metric_name}-{int(anomaly_result.timestamp.timestamp() * 1000)}",
                                rule_id=f"ml_ensemble_{metric_name}",
                                service=service,
                                instance=instance,
                                metric=metric_name,
                                value=value,
                                threshold=ml_engine.threshold,
                                severity=AlertSeverity.WARNING,
                                message=(
                                    f"ML Ensemble Anomaly: {metric_name}={value:.2f} "
                                    f"(score={anomaly_result.anomaly_score:.2f}, "
                                    f"models: IF+LOF+DBSCAN+Autoencoder)"
                                ),
                                timestamp=anomaly_result.timestamp,
                                source="ml_ensemble"
                            )
                            alerts.append(ml_alert)
                            total_ml_anomalies += 1
                            alerts_total.labels(source='ml_ensemble', severity='WARNING').inc()
                            logger.info(
                                f"ML ensemble anomaly detected: {metric_name}={value:.2f} "
                                f"score={anomaly_result.anomaly_score:.2f} "
                                f"for {service}:{instance}"
                            )
                except Exception as ml_err:
                    logger.debug(f"ML detection error for {metric_name}: {ml_err}")
            
            # Process alerts through deduplication and enrichment
            alert_manager.update_metrics_context(metrics_dict)
            enriched_alerts = alert_manager.process_alerts(alerts)
            
            # Process enriched alerts
            for enriched_alert in enriched_alerts:
                alert_dict = enriched_alert.alert.to_dict()
                incident = incident_manager.process_alert(
                    alert_dict,
                    enriched_alert.recommended_action
                )
                total_incidents += 1
                incidents_total.labels(severity=incident.severity.value).inc()
                
                # Execute auto-remediation if enabled
                if os.getenv("AUTO_REMEDIATION_ENABLED", "true").lower() == "true":
                    rem_result = auto_remediation.execute_remediation(incident.to_dict())
                    if rem_result:
                        total_remediations += 1
                        status_label = 'success' if rem_result.success else 'failure'
                        remediation_total.labels(action=rem_result.action.value, result=status_label).inc()
                        remediation_duration.labels(action=rem_result.action.value).observe(rem_result.duration_seconds)
                        if rem_result.success:
                            total_remediations_success += 1
                            # Auto-resolve incident in internal state + external systems (Jira, PagerDuty, OpsGenie)
                            incident_manager.resolve_incident(
                                incident.incident_id,
                                f"Auto-remediated: {rem_result.action.value} - {rem_result.message}"
                            )
                        logger.info(
                            f"Remediation {rem_result.action.value} for {incident.incident_id}: "
                            f"{'SUCCESS' if rem_result.success else 'FAILED'} - {rem_result.message}"
                        )
                
                # Fire-and-forget email notification (non-blocking)
                if alert_notification_service:
                    try:
                        recipients = os.getenv("ALERT_EMAIL_RECIPIENTS", "").split(",")
                        recipients = [r.strip() for r in recipients if r.strip()]
                        if recipients:
                            asyncio.create_task(_send_notification_background(
                                alert_notification_service,
                                alert_dict=alert_dict,
                                incident_id=incident.incident_id,
                                recipients=recipients,
                            ))
                    except Exception as notify_err:
                        logger.warning(f"Email notification queue failed: {notify_err}")
        
        logger.info(f"Processed {len(metrics)} metrics")
        return {
            "status": "accepted",
            "metrics_count": len(metrics),
            "threshold_alerts": total_threshold_alerts,
            "ml_anomalies": total_ml_anomalies,
            "incidents_created": total_incidents,
            "remediations_executed": total_remediations,
            "remediations_successful": total_remediations_success
        }
    except Exception as e:
        logger.error(f"Error processing metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/alerts", response_model=List[AlertModel])
async def get_alerts(
    limit: int = Query(100, le=1000),
    service: Optional[str] = None
):
    """Get recent alerts."""
    api_requests.labels(method="GET", endpoint="/alerts", status=200).inc()
    
    try:
        # Get from rules engine history
        history = rules_engine.get_alert_history(limit=limit)
        
        if service:
            history = [a for a in history if a.get("service") == service]
        
        return history
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/alerts/{alert_id}", response_model=AlertModel)
async def get_alert(alert_id: str):
    """Get specific alert."""
    api_requests.labels(method="GET", endpoint="/alerts/{alert_id}", status=200).inc()
    
    try:
        history = rules_engine.get_alert_history(limit=10000)
        for alert in history:
            if alert.get("id") == alert_id:
                return alert
        
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/incidents", response_model=IncidentModel)
async def create_incident(incident_data: dict):
    """Create incident manually."""
    api_requests.labels(method="POST", endpoint="/incidents", status=201).inc()
    
    try:
        incident = incident_manager.process_alert(incident_data)
        return incident.to_dict()
    except Exception as e:
        logger.error(f"Error creating incident: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/incidents", response_model=List[IncidentModel])
async def get_incidents(service: Optional[str] = None):
    """Get open incidents."""
    api_requests.labels(method="GET", endpoint="/incidents", status=200).inc()
    
    try:
        return incident_manager.get_open_incidents(service)
    except Exception as e:
        logger.error(f"Error fetching incidents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/incidents/{incident_id}", response_model=IncidentModel)
async def get_incident(incident_id: str):
    """Get specific incident."""
    api_requests.labels(method="GET", endpoint="/incidents/{incident_id}", status=200).inc()
    
    try:
        incident = incident_manager.incident_creator.get_incident(incident_id)
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
        return incident.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching incident: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/incidents/{incident_id}", response_model=IncidentModel)
async def update_incident(incident_id: str, update_data: IncidentUpdateModel):
    """Update incident."""
    api_requests.labels(method="PATCH", endpoint="/incidents/{incident_id}", status=200).inc()
    
    try:
        incident = incident_manager.incident_creator.get_incident(incident_id)
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
        
        if update_data.status:
            if update_data.status.value == "acknowledged":
                incident_manager.acknowledge_incident(incident_id, update_data.assigned_to)
            elif update_data.status.value == "resolved":
                incident_manager.resolve_incident(incident_id, update_data.root_cause or "")
            elif update_data.status.value == "closed":
                incident_manager.close_incident(incident_id)
        
        return incident.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating incident: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sla/metrics", response_model=SLAMetricsModel)
async def get_sla_metrics():
    """Get SLA/SLO metrics."""
    api_requests.labels(method="GET", endpoint="/sla/metrics", status=200).inc()
    
    try:
        metrics = incident_manager.get_sla_metrics()
        return metrics
    except Exception as e:
        logger.error(f"Error fetching SLA metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/remediation/history", response_model=List[RemediationActionModel])
async def get_remediation_history(
    limit: int = Query(100, le=1000),
    service: Optional[str] = None
):
    """Get remediation history."""
    api_requests.labels(method="GET", endpoint="/remediation/history", status=200).inc()
    
    try:
        history = auto_remediation.get_remediation_history(service=service, limit=limit)
        return history
    except Exception as e:
        logger.error(f"Error fetching remediation history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/remediation/execute")
async def execute_remediation(action_data: dict):
    """Execute manual remediation."""
    api_requests.labels(method="POST", endpoint="/remediation/execute", status=202).inc()
    
    try:
        result = auto_remediation.execute_remediation(action_data)
        if result:
            return {"status": "executed", "result": {
                "action": result.action.value,
                "success": result.success,
                "message": result.message
            }}
        else:
            return {"status": "skipped", "reason": "Auto-remediation disabled"}
    except Exception as e:
        logger.error(f"Error executing remediation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics/prometheus")
async def prometheus_metrics():
    """Export metrics in Prometheus format."""
    return Response(content=generate_latest(), media_type="text/plain")


@app.get("/rules", response_model=dict)
async def list_rules():
    """List all alert rules."""
    api_requests.labels(method="GET", endpoint="/rules", status=200).inc()
    
    try:
        rules = {}
        for rule_id, rule in rules_engine.rules.items():
            rules[rule_id] = {
                "name": rule.name,
                "severity": rule.severity.value if hasattr(rule.severity, 'value') else str(rule.severity)
            }
        return {"rules": rules}
    except Exception as e:
        logger.error(f"Error fetching rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ml/anomalies")
async def get_ml_anomalies(
    limit: int = Query(50, le=500),
    anomalies_only: bool = Query(False, description="Only return detected anomalies")
):
    """Get ML ensemble anomaly detection results.
    
    Shows how each metric was scored by the ensemble of
    Isolation Forest + LOF + DBSCAN + Autoencoder.
    """
    try:
        results = ml_anomaly_history[-limit:]
        if anomalies_only:
            results = [r for r in results if r["is_anomaly"]]
        return {
            "total_evaluations": len(ml_anomaly_history),
            "ml_models": list(ml_engine.detectors.keys()),
            "ensemble_threshold": ml_engine.threshold,
            "is_trained": ml_engine.is_trained,
            "results": results
        }
    except Exception as e:
        logger.error(f"Error fetching ML anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ml/status")
async def get_ml_status():
    """Get ML ensemble model status and configuration."""
    try:
        total_evals = len(ml_anomaly_history)
        anomaly_count = sum(1 for r in ml_anomaly_history if r["is_anomaly"])
        return {
            "is_trained": ml_engine.is_trained,
            "models": list(ml_engine.detectors.keys()),
            "voting_strategy": "average_score (ensemble averaging)",
            "anomaly_threshold": ml_engine.threshold,
            "contamination": ml_engine.contamination,
            "total_evaluations": total_evals,
            "anomalies_detected": anomaly_count,
            "anomaly_rate_percent": round((anomaly_count / total_evals * 100), 2) if total_evals > 0 else 0,
            "how_it_works": {
                "step_1": "Each incoming metric value is passed to all 4 ML models",
                "step_2": "Each model returns an anomaly score between 0.0 and 1.0",
                "step_3": "Scores are averaged across all models (ensemble voting)",
                "step_4": f"If average score >= {ml_engine.threshold}, it is flagged as anomaly",
                "step_5": "ML anomalies create alerts only if threshold rules didn't already catch them"
            }
        }
    except Exception as e:
        logger.error(f"Error fetching ML status: {e}")
        raise HTTPException(status_code=500, detail=str(e))




if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    workers = int(os.getenv("API_WORKERS", 4))
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        workers=workers,
        reload=os.getenv("DEBUG", "false").lower() == "true"
    )
