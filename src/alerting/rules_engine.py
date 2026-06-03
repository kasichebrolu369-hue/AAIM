"""
Rule-Based Alerting Engine

Implements threshold-based and composite alert rules with:
- Static threshold rules
- Dynamic threshold rules  
- Composite rules (AND, OR logic)
- Alert severity calculation
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
import json
import yaml


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class RuleType(Enum):
    THRESHOLD = "threshold"
    COMPOSITE = "composite"
    TREND = "trend"


@dataclass
class Alert:
    """Alert data class."""
    id: str
    rule_id: str
    service: str
    instance: str
    metric: str
    value: float
    threshold: float
    severity: AlertSeverity
    message: str
    timestamp: datetime
    source: str = "rules_engine"
    
    def to_dict(self) -> Dict:
        return {
            **asdict(self),
            "severity": self.severity.value,
            "timestamp": self.timestamp.isoformat()
        }


class AlertRule:
    """Base alert rule class."""
    
    def __init__(self, rule_id: str, name: str, severity: AlertSeverity):
        self.rule_id = rule_id
        self.name = name
        self.severity = severity
        self.last_alert_times: Dict[str, datetime] = {}  # per service:instance cooldown
        self.alert_cooldown = 300  # 5 minutes
    
    def should_alert(self, service: str = "unknown", instance: str = "unknown") -> bool:
        """Check if cooldown period has passed for a specific service:instance."""
        key = f"{service}:{instance}"
        last_time = self.last_alert_times.get(key)
        if last_time is None:
            return True
        return (datetime.utcnow() - last_time).total_seconds() >= self.alert_cooldown
    
    def record_alert(self, service: str = "unknown", instance: str = "unknown"):
        """Record alert time for a specific service:instance."""
        key = f"{service}:{instance}"
        self.last_alert_times[key] = datetime.utcnow()
    
    def evaluate(self, metrics: Dict) -> Optional[Alert]:
        """Evaluate rule. Must be implemented by subclasses."""
        raise NotImplementedError


class ThresholdRule(AlertRule):
    """Threshold-based alert rule."""
    
    def __init__(self, rule_id: str, name: str, metric: str, threshold: float, 
                 operator: str, severity: AlertSeverity, enabled: bool = True):
        super().__init__(rule_id, name, severity)
        self.metric = metric
        self.threshold = threshold
        self.operator = operator  # >, <, >=, <=, ==
        self.enabled = enabled
    
    def _compare(self, value: float, threshold: float) -> bool:
        """Compare value with threshold using operator."""
        if self.operator == ">":
            return value > threshold
        elif self.operator == "<":
            return value < threshold
        elif self.operator == ">=":
            return value >= threshold
        elif self.operator == "<=":
            return value <= threshold
        elif self.operator == "==":
            return value == threshold
        return False
    
    def evaluate(self, metrics: Dict) -> Optional[Alert]:
        """Evaluate threshold rule."""
        if not self.enabled:
            return None
        
        if self.metric not in metrics:
            return None
        
        value = metrics[self.metric]
        service = metrics.get("service", "unknown")
        instance = metrics.get("instance", "unknown")
        
        if self._compare(value, self.threshold):
            if self.should_alert(service, instance):
                self.record_alert(service, instance)
                alert_id = f"alert-{self.rule_id}-{int(datetime.utcnow().timestamp() * 1000)}"
                
                return Alert(
                    id=alert_id,
                    rule_id=self.rule_id,
                    service=metrics.get("service", "unknown"),
                    instance=metrics.get("instance", "unknown"),
                    metric=self.metric,
                    value=value,
                    threshold=self.threshold,
                    severity=self.severity,
                    message=f"{self.name}: {self.metric}={value} {self.operator} {self.threshold}",
                    timestamp=datetime.utcnow()
                )
        
        return None


class TrendRule(AlertRule):
    """Detects metric trends and anomalies."""
    
    def __init__(self, rule_id: str, name: str, metric: str, 
                 increase_rate: float, window_size: int, severity: AlertSeverity):
        super().__init__(rule_id, name, severity)
        self.metric = metric
        self.increase_rate = increase_rate  # % increase over window
        self.window_size = window_size  # number of samples
        self.metric_history = {}  # service:instance -> deque of values
    
    def evaluate(self, metrics: Dict) -> Optional[Alert]:
        """Evaluate trend rule."""
        if self.metric not in metrics:
            return None
        
        service = metrics.get("service", "unknown")
        instance = metrics.get("instance", "unknown")
        key = f"{service}:{instance}"
        value = metrics[self.metric]
        
        if key not in self.metric_history:
            self.metric_history[key] = [value]
            return None
        
        history = self.metric_history[key]
        history.append(value)
        
        if len(history) > self.window_size:
            history.pop(0)
        
        if len(history) < self.window_size:
            return None
        
        # Calculate rate of change
        first_value = history[0]
        last_value = history[-1]
        
        if first_value == 0:
            return None
        
        change_rate = ((last_value - first_value) / first_value) * 100
        
        if change_rate > self.increase_rate:
            if self.should_alert(service, instance):
                self.record_alert(service, instance)
                alert_id = f"alert-{self.rule_id}-{int(datetime.utcnow().timestamp() * 1000)}"
                
                return Alert(
                    id=alert_id,
                    rule_id=self.rule_id,
                    service=service,
                    instance=instance,
                    metric=self.metric,
                    value=last_value,
                    threshold=first_value,
                    severity=self.severity,
                    message=f"{self.name}: {self.metric} increased by {change_rate:.2f}% over {self.window_size} samples",
                    timestamp=datetime.utcnow()
                )
        
        return None


class CompositeRule(AlertRule):
    """Composite rule combining multiple conditions."""
    
    def __init__(self, rule_id: str, name: str, rules: List[AlertRule], 
                 operator: str, severity: AlertSeverity):
        super().__init__(rule_id, name, severity)
        self.rules = rules
        self.operator = operator  # "AND" or "OR"
    
    def evaluate(self, metrics: Dict) -> Optional[Alert]:
        """Evaluate composite rule."""
        results = [rule.evaluate(metrics) for rule in self.rules]
        
        if self.operator == "AND":
            triggered = all(results)
        elif self.operator == "OR":
            triggered = any(results)
        else:
            return None
        
        if triggered:
            service = metrics.get("service", "unknown")
            instance = metrics.get("instance", "unknown")
            if self.should_alert(service, instance):
                self.record_alert(service, instance)
                alert_id = f"alert-{self.rule_id}-{int(datetime.utcnow().timestamp() * 1000)}"
                
                return Alert(
                    id=alert_id,
                    rule_id=self.rule_id,
                    service=service,
                    instance=instance,
                    metric="composite",
                    value=0,
                    threshold=0,
                    severity=self.severity,
                    message=f"{self.name}: Composite condition triggered ({self.operator})",
                    timestamp=datetime.utcnow()
                )
        
        return None


class RulesEngine:
    """Main alerting rules engine."""
    
    def __init__(self, config_file: Optional[str] = None):
        self.rules: Dict[str, AlertRule] = {}
        self.alert_history: List[Alert] = []
        self.max_history_size = 10000
        
        if config_file:
            self.load_rules_from_config(config_file)
        else:
            self._create_default_rules()
    
    def _create_default_rules(self):
        """Create default alerting rules."""
        # CPU threshold rule
        self.add_rule(ThresholdRule(
            rule_id="cpu_high",
            name="High CPU Usage",
            metric="cpu_usage",
            threshold=80,
            operator=">",
            severity=AlertSeverity.CRITICAL
        ))
        
        # Memory threshold rule
        self.add_rule(ThresholdRule(
            rule_id="memory_high",
            name="High Memory Usage",
            metric="memory_usage",
            threshold=7000,
            operator=">",
            severity=AlertSeverity.WARNING
        ))
        
        # Error rate rule
        self.add_rule(ThresholdRule(
            rule_id="error_rate_high",
            name="High Error Rate",
            metric="error_rate",
            threshold=10,
            operator=">",
            severity=AlertSeverity.CRITICAL
        ))
        
        # Latency rule
        self.add_rule(ThresholdRule(
            rule_id="latency_high",
            name="High Latency",
            metric="network_latency",
            threshold=800,
            operator=">",
            severity=AlertSeverity.WARNING
        ))
        
        # Memory trend rule (detecting memory leak)
        self.add_rule(TrendRule(
            rule_id="memory_leak",
            name="Potential Memory Leak",
            metric="memory_usage",
            increase_rate=50,  # 50% increase over window
            window_size=10,
            severity=AlertSeverity.WARNING
        ))
    
    def add_rule(self, rule: AlertRule):
        """Add a rule to the engine."""
        self.rules[rule.rule_id] = rule
        logger.info(f"Added rule: {rule.name} ({rule.rule_id})")
    
    def remove_rule(self, rule_id: str):
        """Remove a rule."""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Removed rule: {rule_id}")
    
    def evaluate(self, metrics: Dict) -> List[Alert]:
        """Evaluate all rules against metrics."""
        alerts = []
        
        for rule in self.rules.values():
            alert = rule.evaluate(metrics)
            if alert:
                alerts.append(alert)
                self.alert_history.append(alert)
                logger.info(f"Alert triggered: {alert.message}")
        
        # Maintain history size
        if len(self.alert_history) > self.max_history_size:
            self.alert_history = self.alert_history[-self.max_history_size:]
        
        return alerts
    
    def load_rules_from_config(self, config_file: str):
        """Load rules from YAML configuration file."""
        try:
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)
            
            for rule_config in config.get('rules', []):
                if rule_config['type'] == 'threshold':
                    rule = ThresholdRule(
                        rule_id=rule_config['id'],
                        name=rule_config['name'],
                        metric=rule_config['metric'],
                        threshold=rule_config['threshold'],
                        operator=rule_config['operator'],
                        severity=AlertSeverity[rule_config['severity']],
                        enabled=rule_config.get('enabled', True)
                    )
                    self.add_rule(rule)
            
            logger.info(f"Loaded {len(self.rules)} rules from {config_file}")
        except Exception as e:
            logger.error(f"Error loading rules from config: {e}")
    
    def get_alert_history(self, limit: int = 100) -> List[Dict]:
        """Get recent alerts."""
        return [alert.to_dict() for alert in self.alert_history[-limit:]]
