"""
Alert Manager with Deduplication and Enrichment

Manages alert lifecycle including:
- Alert deduplication
- Alert enrichment with context
- Alert suppression
- Alert history tracking
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from collections import defaultdict
import hashlib
from dataclasses import dataclass, asdict

from .rules_engine import Alert, AlertSeverity
from ..ml_models.anomaly_detector import MLAnomalyDetectionEngine, AnomalyScore


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EnrichedAlert:
    """Alert enriched with additional context."""
    alert: Alert
    related_metrics: Dict[str, float]
    related_alerts: List[str]
    enrichment_timestamp: datetime
    ml_anomaly_score: Optional[float] = None
    recommended_action: Optional[str] = None


class AlertDeduplicator:
    """Deduplicates alerts to prevent flooding."""
    
    def __init__(self, deduplication_window: int = 300):
        self.deduplication_window = deduplication_window  # seconds
        self.alert_cache: Dict[str, datetime] = {}
        self.deduplication_groups: Dict[str, List[Alert]] = defaultdict(list)
    
    def _get_alert_signature(self, alert: Alert) -> str:
        """Generate unique signature for alert deduplication."""
        signature_str = f"{alert.rule_id}:{alert.service}:{alert.instance}:{alert.metric}"
        return hashlib.md5(signature_str.encode()).hexdigest()
    
    def should_deduplicate(self, alert: Alert) -> bool:
        """Check if alert should be deduplicated."""
        signature = self._get_alert_signature(alert)
        
        if signature in self.alert_cache:
            last_alert_time = self.alert_cache[signature]
            time_diff = (alert.timestamp - last_alert_time).total_seconds()
            
            if time_diff < self.deduplication_window:
                return True
        
        self.alert_cache[signature] = alert.timestamp
        self.deduplication_groups[signature].append(alert)
        
        # Clean old entries
        cutoff_time = datetime.utcnow() - timedelta(seconds=self.deduplication_window * 2)
        for sig in list(self.alert_cache.keys()):
            if self.alert_cache[sig] < cutoff_time:
                del self.alert_cache[sig]
        
        return False
    
    def get_deduplicated_count(self, signature: str) -> int:
        """Get count of deduplicated alerts for a signature."""
        return len(self.deduplication_groups.get(signature, []))


class AlertEnricher:
    """Enriches alerts with context and related information."""
    
    def __init__(self):
        self.metrics_context = {}
        self.alert_correlation_window = 300  # 5 minutes
    
    def update_metrics_context(self, metrics: Dict):
        """Update the current metrics context for enrichment."""
        self.metrics_context = metrics.copy()
    
    def enrich_alert(self, alert: Alert, ml_engine: Optional[MLAnomalyDetectionEngine] = None,
                     recent_alerts: Optional[List[Alert]] = None) -> EnrichedAlert:
        """Enrich alert with related information."""
        related_metrics = self._get_related_metrics(alert)
        related_alert_ids = self._get_related_alerts(alert, recent_alerts)
        
        ml_score = None
        recommended_action = None
        
        if ml_engine and alert.metric in self.metrics_context:
            ml_score = ml_engine.detect(
                metric_name=alert.metric,
                value=alert.value,
                service=alert.service,
                instance=alert.instance
            ).anomaly_score
        
        recommended_action = self._recommend_action(alert, ml_score)
        
        return EnrichedAlert(
            alert=alert,
            related_metrics=related_metrics,
            related_alerts=related_alert_ids,
            enrichment_timestamp=datetime.utcnow(),
            ml_anomaly_score=ml_score,
            recommended_action=recommended_action
        )
    
    def _get_related_metrics(self, alert: Alert) -> Dict[str, float]:
        """Get related metrics for context."""
        related = {}
        
        # Get metrics from same service/instance
        for key, value in self.metrics_context.items():
            if alert.service in str(key) or alert.instance in str(key):
                related[key] = value
        
        return related
    
    def _get_related_alerts(self, alert: Alert, recent_alerts: Optional[List[Alert]]) -> List[str]:
        """Get related alerts from recent history."""
        if not recent_alerts:
            return []
        
        related = []
        for other_alert in recent_alerts:
            if (other_alert.service == alert.service and 
                other_alert.instance == alert.instance and
                (datetime.utcnow() - other_alert.timestamp).total_seconds() < self.alert_correlation_window):
                related.append(other_alert.id)
        
        return related
    
    def _recommend_action(self, alert: Alert, ml_score: Optional[float]) -> Optional[str]:
        """Recommend remediation action based on alert."""
        if alert.rule_id == "cpu_high":
            if ml_score and ml_score > 0.9:
                return "SCALE_UP_RESOURCES"
            return "INVESTIGATE_LOAD"
        elif alert.rule_id == "memory_high":
            return "RESTART_SERVICE"
        elif alert.rule_id == "error_rate_high":
            return "CHECK_LOGS_AND_DEPENDENCIES"
        elif alert.rule_id == "latency_high":
            return "CHECK_NETWORK_HEALTH"
        elif alert.rule_id == "memory_leak":
            return "RESTART_SERVICE"
        
        return "INVESTIGATE"


class AlertManager:
    """Main alert management system."""
    
    def __init__(self, deduplication_window: int = 300, max_history: int = 10000):
        self.deduplicator = AlertDeduplicator(deduplication_window)
        self.enricher = AlertEnricher()
        self.alert_history: List[EnrichedAlert] = []
        self.max_history = max_history
        self.suppressed_rules: Set[str] = set()
        self.ml_engine = None
    
    def set_ml_engine(self, ml_engine: MLAnomalyDetectionEngine):
        """Set ML engine for anomaly scoring."""
        self.ml_engine = ml_engine
    
    def update_metrics_context(self, metrics: Dict):
        """Update metrics context for enrichment."""
        self.enricher.update_metrics_context(metrics)
    
    def process_alert(self, alert: Alert) -> Optional[EnrichedAlert]:
        """Process alert through deduplication and enrichment pipeline."""
        
        # Check if rule is suppressed
        if alert.rule_id in self.suppressed_rules:
            logger.info(f"Alert suppressed: {alert.rule_id}")
            return None
        
        # Deduplication
        if self.deduplicator.should_deduplicate(alert):
            logger.debug(f"Alert deduplicated: {alert.id}")
            return None
        
        # Enrichment
        recent_alerts = [ea.alert for ea in self.alert_history[-100:]]
        enriched_alert = self.enricher.enrich_alert(alert, self.ml_engine, recent_alerts)
        
        # Store in history
        self.alert_history.append(enriched_alert)
        
        # Maintain history size
        if len(self.alert_history) > self.max_history:
            self.alert_history = self.alert_history[-self.max_history:]
        
        logger.info(f"Alert processed: {enriched_alert.alert.message}")
        return enriched_alert
    
    def process_alerts(self, alerts: List[Alert]) -> List[EnrichedAlert]:
        """Process multiple alerts."""
        processed = []
        for alert in alerts:
            enriched = self.process_alert(alert)
            if enriched:
                processed.append(enriched)
        return processed
    
    def suppress_rule(self, rule_id: str):
        """Suppress alerts from a rule."""
        self.suppressed_rules.add(rule_id)
        logger.info(f"Rule suppressed: {rule_id}")
    
    def unsuppress_rule(self, rule_id: str):
        """Unsuppress alerts from a rule."""
        self.suppressed_rules.discard(rule_id)
        logger.info(f"Rule unsuppressed: {rule_id}")
    
    def get_alert_history(self, limit: int = 100, service: Optional[str] = None,
                         severity: Optional[AlertSeverity] = None) -> List[Dict]:
        """Get alert history with optional filtering."""
        history = self.alert_history
        
        if service:
            history = [ea for ea in history if ea.alert.service == service]
        
        if severity:
            history = [ea for ea in history if ea.alert.severity == severity]
        
        return [self._enriched_alert_to_dict(ea) for ea in history[-limit:]]
    
    def _enriched_alert_to_dict(self, enriched_alert: EnrichedAlert) -> Dict:
        """Convert enriched alert to dictionary."""
        alert_dict = enriched_alert.alert.to_dict()
        alert_dict.update({
            'related_metrics': enriched_alert.related_metrics,
            'related_alerts': enriched_alert.related_alerts,
            'ml_anomaly_score': enriched_alert.ml_anomaly_score,
            'recommended_action': enriched_alert.recommended_action,
            'enrichment_timestamp': enriched_alert.enrichment_timestamp.isoformat()
        })
        return alert_dict
