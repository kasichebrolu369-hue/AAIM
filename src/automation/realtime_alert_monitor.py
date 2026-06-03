"""
Real-time Alert Monitor with Automated Gmail Notifications
Continuously monitors system metrics and sends alerts automatically
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import psutil
import time
from collections import defaultdict

logger = logging.getLogger(__name__)

class RealtimeAlertMonitor:
    """Monitors system in real-time and sends automated alerts"""
    
    def __init__(self, alert_service, thresholds: Dict = None):
        """
        Initialize real-time monitor
        
        Args:
            alert_service: AlertNotificationService instance
            thresholds: Custom alert thresholds
        """
        self.alert_service = alert_service
        self.thresholds = thresholds or {
            'cpu': 80,
            'memory': 85,
            'disk': 90,
            'error_rate': 5,
            'latency': 500,  # ms
        }
        
        self.is_monitoring = False
        self.metrics_history = defaultdict(list)
        self.alert_cooldown = {}  # Prevent alert spam
        self.cooldown_seconds = 300  # 5 minutes between same alerts
        
    async def start_monitoring(self, interval: int = 10):
        """
        Start continuous real-time monitoring
        
        Args:
            interval: Check interval in seconds (default: 10s)
        """
        self.is_monitoring = True
        logger.info(f"🔴 Real-time Alert Monitor started (checking every {interval}s)")
        logger.info(f"   Alert thresholds: CPU={self.thresholds['cpu']}%, "
                   f"Memory={self.thresholds['memory']}%, "
                   f"Disk={self.thresholds['disk']}%")
        
        try:
            while self.is_monitoring:
                try:
                    await self._check_system_metrics()
                    await asyncio.sleep(interval)
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(interval)
        except asyncio.CancelledError:
            logger.info("🔴 Real-time Alert Monitor stopped")
            self.is_monitoring = False
            
    async def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.is_monitoring = False
        logger.info("Stopping real-time alert monitor...")
        
    async def _check_system_metrics(self):
        """Check all system metrics and send alerts if needed"""
        
        # Get current metrics
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'cpu': psutil.cpu_percent(interval=1),
            'memory': psutil.virtual_memory().percent,
            'disk': psutil.disk_usage('/').percent,
            'processes': len(psutil.pids()),
        }
        
        # Store in history
        for key, value in metrics.items():
            if key != 'timestamp':
                self.metrics_history[key].append({
                    'timestamp': metrics['timestamp'],
                    'value': value
                })
                # Keep only last 100 entries
                if len(self.metrics_history[key]) > 100:
                    self.metrics_history[key].pop(0)
        
        # Check CPU usage
        if metrics['cpu'] > self.thresholds['cpu']:
            await self._send_alert(
                alert_type='cpu_high',
                severity='WARNING' if metrics['cpu'] < 95 else 'CRITICAL',
                title=f"High CPU Usage: {metrics['cpu']:.1f}%",
                description=f"CPU usage has exceeded {self.thresholds['cpu']}% threshold. "
                           f"Current: {metrics['cpu']:.1f}%",
                metadata=metrics
            )
        
        # Check Memory usage
        if metrics['memory'] > self.thresholds['memory']:
            await self._send_alert(
                alert_type='memory_high',
                severity='WARNING' if metrics['memory'] < 95 else 'CRITICAL',
                title=f"High Memory Usage: {metrics['memory']:.1f}%",
                description=f"Memory usage has exceeded {self.thresholds['memory']}% threshold. "
                           f"Current: {metrics['memory']:.1f}%",
                metadata=metrics
            )
        
        # Check Disk usage
        if metrics['disk'] > self.thresholds['disk']:
            await self._send_alert(
                alert_type='disk_high',
                severity='CRITICAL',
                title=f"High Disk Usage: {metrics['disk']:.1f}%",
                description=f"Disk usage has exceeded {self.thresholds['disk']}% threshold. "
                           f"Current: {metrics['disk']:.1f}%",
                metadata=metrics
            )
        
        # Log metrics
        logger.debug(f"📊 Metrics - CPU: {metrics['cpu']:.1f}% | "
                    f"Memory: {metrics['memory']:.1f}% | "
                    f"Disk: {metrics['disk']:.1f}%")
    
    async def _send_alert(self, alert_type: str, severity: str, title: str, 
                         description: str, metadata: Dict):
        """Send alert if not in cooldown"""
        
        # Check cooldown
        alert_key = f"{alert_type}:{severity}"
        last_alert = self.alert_cooldown.get(alert_key)
        
        if last_alert:
            time_since = datetime.now() - last_alert
            if time_since.total_seconds() < self.cooldown_seconds:
                logger.debug(f"⏸️  Alert in cooldown: {alert_key}")
                return
        
        # Send alert
        try:
            result = await self.alert_service.send_notification(
                alert_type=alert_type,
                severity=severity,
                title=title,
                description=description,
                recipients=['smartbasavayya@gmail.com'],
                metadata=metadata,
                channels=['email']
            )
            
            # Update cooldown
            self.alert_cooldown[alert_key] = datetime.now()
            
            logger.info(f"✉️  Alert sent: {title}")
            logger.info(f"    Email: smartbasavayya@gmail.com")
            logger.info(f"    Result: {result}")
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
    
    def get_metrics_summary(self) -> Dict:
        """Get summary of recent metrics"""
        summary = {}
        for key, history in self.metrics_history.items():
            if history:
                values = [h['value'] for h in history]
                summary[key] = {
                    'current': values[-1],
                    'average': sum(values) / len(values),
                    'max': max(values),
                    'min': min(values),
                    'count': len(values)
                }
        return summary


class AlertDashboard:
    """Dashboard for monitoring alerts and metrics"""
    
    def __init__(self, monitor: RealtimeAlertMonitor):
        self.monitor = monitor
        
    def display_status(self):
        """Display current monitoring status"""
        print("\n" + "="*70)
        print("🔴 REAL-TIME ALERT MONITOR - STATUS")
        print("="*70)
        
        if self.monitor.is_monitoring:
            print("✅ Status: MONITORING ACTIVE")
        else:
            print("⏸️  Status: STOPPED")
        
        print(f"\n📊 THRESHOLDS:")
        for key, value in self.monitor.thresholds.items():
            print(f"   • {key.upper()}: {value}%")
        
        print(f"\n⏱️  ALERT COOLDOWN: {self.monitor.cooldown_seconds} seconds")
        
        # Display recent metrics
        metrics = self.monitor.get_metrics_summary()
        if metrics:
            print(f"\n📈 RECENT METRICS:")
            for key, data in metrics.items():
                print(f"\n   {key.upper()}:")
                print(f"   • Current: {data['current']:.1f}%")
                print(f"   • Average: {data['average']:.1f}%")
                print(f"   • Max: {data['max']:.1f}%")
                print(f"   • Min: {data['min']:.1f}%")
                print(f"   • Samples: {data['count']}")
        
        print(f"\n📧 ALERT RECIPIENT: smartbasavayya@gmail.com")
        print("="*70 + "\n")


async def run_realtime_monitoring():
    """Run real-time monitoring"""
    
    # Import here to avoid circular imports
    from src.api.config import load_alert_config
    from src.api.services.alert_notification import AlertNotificationService
    
    # Initialize services
    alert_config = load_alert_config()
    alert_service = AlertNotificationService(config=alert_config)
    
    # Create monitor
    monitor = RealtimeAlertMonitor(alert_service)
    dashboard = AlertDashboard(monitor)
    
    # Display initial status
    dashboard.display_status()
    
    # Start monitoring
    await monitor.start_monitoring(interval=10)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        asyncio.run(run_realtime_monitoring())
    except KeyboardInterrupt:
        print("\n✅ Monitoring stopped by user")
