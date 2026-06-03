"""
Alert Management API Routes
Endpoints for managing alerts, acknowledgments, and resolutions
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from enum import Enum
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlertStatus(str, Enum):
    """Alert status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


class AlertRequest(BaseModel):
    """Alert request model"""
    alert_type: str
    severity: AlertSeverity
    title: str
    description: str
    source: str
    metadata: Optional[Dict] = None


class AlertResponse(BaseModel):
    """Alert response model"""
    id: str
    alert_type: str
    severity: str
    title: str
    description: str
    source: str
    status: str
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    resolved_by: Optional[str] = None
    metadata: Optional[Dict] = None


class AlertUpdateRequest(BaseModel):
    """Alert update request"""
    status: AlertStatus
    updated_by: str
    comment: Optional[str] = None


class AlertStats(BaseModel):
    """Alert statistics"""
    total_active: int
    total_acknowledged: int
    total_resolved: int
    by_severity: Dict[str, int]
    by_source: Dict[str, int]


# In-memory storage (in production, use database)
alerts_db: List[Dict] = []


@router.post("/", response_model=AlertResponse, status_code=201)
async def create_alert(alert: AlertRequest):
    """Create a new alert"""
    try:
        alert_id = f"alert_{datetime.utcnow().timestamp()}"
        
        new_alert = {
            "id": alert_id,
            "alert_type": alert.alert_type,
            "severity": alert.severity.value,
            "title": alert.title,
            "description": alert.description,
            "source": alert.source,
            "status": AlertStatus.ACTIVE.value,
            "created_at": datetime.utcnow(),
            "acknowledged_at": None,
            "resolved_at": None,
            "acknowledged_by": None,
            "resolved_by": None,
            "metadata": alert.metadata or {},
        }
        
        alerts_db.append(new_alert)
        logger.info(f"Alert created: {alert_id}")
        
        return AlertResponse(**new_alert)
    
    except Exception as e:
        logger.error(f"Error creating alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[AlertResponse])
async def get_alerts(
    status: Optional[AlertStatus] = Query(None),
    severity: Optional[AlertSeverity] = Query(None),
    source: Optional[str] = Query(None),
    hours: int = Query(24),
    limit: int = Query(100, le=1000),
):
    """Get alerts with optional filtering"""
    try:
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        results = []
        for alert in alerts_db:
            # Time filter
            if alert["created_at"] < cutoff_time:
                continue
            
            # Status filter
            if status and alert["status"] != status.value:
                continue
            
            # Severity filter
            if severity and alert["severity"] != severity.value:
                continue
            
            # Source filter
            if source and alert["source"] != source:
                continue
            
            results.append(AlertResponse(**alert))
        
        return sorted(results, key=lambda x: x.created_at, reverse=True)[:limit]
    
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: str):
    """Get specific alert by ID"""
    for alert in alerts_db:
        if alert["id"] == alert_id:
            return AlertResponse(**alert)
    
    raise HTTPException(status_code=404, detail="Alert not found")


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(alert_id: str, update: AlertUpdateRequest):
    """Update alert status (acknowledge/resolve)"""
    try:
        for alert in alerts_db:
            if alert["id"] == alert_id:
                if update.status == AlertStatus.ACKNOWLEDGED:
                    alert["status"] = AlertStatus.ACKNOWLEDGED.value
                    alert["acknowledged_at"] = datetime.utcnow()
                    alert["acknowledged_by"] = update.updated_by
                
                elif update.status == AlertStatus.RESOLVED:
                    alert["status"] = AlertStatus.RESOLVED.value
                    alert["resolved_at"] = datetime.utcnow()
                    alert["resolved_by"] = update.updated_by
                
                elif update.status == AlertStatus.SUPPRESSED:
                    alert["status"] = AlertStatus.SUPPRESSED.value
                
                logger.info(f"Alert {alert_id} updated to {update.status.value}")
                return AlertResponse(**alert)
        
        raise HTTPException(status_code=404, detail="Alert not found")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/summary", response_model=AlertStats)
async def get_alert_stats(hours: int = Query(24)):
    """Get alert statistics"""
    try:
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        recent_alerts = [a for a in alerts_db if a["created_at"] >= cutoff_time]
        
        stats = {
            "total_active": sum(1 for a in recent_alerts if a["status"] == AlertStatus.ACTIVE.value),
            "total_acknowledged": sum(1 for a in recent_alerts if a["status"] == AlertStatus.ACKNOWLEDGED.value),
            "total_resolved": sum(1 for a in recent_alerts if a["status"] == AlertStatus.RESOLVED.value),
            "by_severity": {},
            "by_source": {},
        }
        
        # Count by severity
        for severity in [s.value for s in AlertSeverity]:
            stats["by_severity"][severity] = sum(1 for a in recent_alerts if a["severity"] == severity)
        
        # Count by source
        for alert in recent_alerts:
            source = alert["source"]
            stats["by_source"][source] = stats["by_source"].get(source, 0) + 1
        
        return AlertStats(**stats)
    
    except Exception as e:
        logger.error(f"Error generating alert stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{alert_id}", status_code=204)
async def delete_alert(alert_id: str):
    """Delete an alert (soft delete by suppressing)"""
    for alert in alerts_db:
        if alert["id"] == alert_id:
            alert["status"] = AlertStatus.SUPPRESSED.value
            logger.info(f"Alert {alert_id} suppressed")
            return
    
    raise HTTPException(status_code=404, detail="Alert not found")


@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: str, updated_by: str = Query(...)):
    """Acknowledge an alert"""
    update = AlertUpdateRequest(
        status=AlertStatus.ACKNOWLEDGED,
        updated_by=updated_by
    )
    return await update_alert(alert_id, update)


@router.post("/{alert_id}/resolve")
async def resolve_alert(alert_id: str, updated_by: str = Query(...)):
    """Resolve an alert"""
    update = AlertUpdateRequest(
        status=AlertStatus.RESOLVED,
        updated_by=updated_by
    )
    return await update_alert(alert_id, update)


@router.get("/health/check")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "total_alerts": len(alerts_db),
    }
