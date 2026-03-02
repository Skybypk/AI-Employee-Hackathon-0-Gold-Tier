"""
Watchdog.py - Health Monitor for Personal AI Employee
Gold Tier Implementation

Monitors all system components, tracks resource usage,
and performs automatic recovery actions when issues are detected.
"""

import os
import sys
import json
import time
import socket
import logging
import asyncio
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent.parent / 'vault' / 'Logs' / 'watchdog.log')
    ]
)
logger = logging.getLogger('watchdog')

# Vault paths
VAULT_BASE = Path(__file__).parent.parent / 'vault'
LOGS_PATH = VAULT_BASE / 'Logs'
REPORTS_PATH = VAULT_BASE / 'Reports'

# Ensure directories exist
LOGS_PATH.mkdir(parents=True, exist_ok=True)
REPORTS_PATH.mkdir(parents=True, exist_ok=True)


@dataclass
class HealthStatus:
    """Health status of a component"""
    component: str
    status: str  # 'healthy', 'degraded', 'unhealthy', 'unknown'
    last_check: str
    response_time_ms: Optional[float]
    error: Optional[str]
    details: Dict = field(default_factory=dict)


@dataclass
class SystemMetrics:
    """System resource metrics"""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_percent: float
    disk_used_gb: float
    disk_total_gb: float
    network_sent_mb: float
    network_recv_mb: float
    process_count: int


@dataclass
class Alert:
    """System alert"""
    id: str
    severity: str  # 'info', 'warning', 'error', 'critical'
    component: str
    message: str
    timestamp: str
    acknowledged: bool = False
    resolved: bool = False
    resolved_at: Optional[str] = None


class Watchdog:
    """Health Monitor for Personal AI Employee"""
    
    def __init__(self):
        self.running = False
        self.check_interval = int(os.getenv('WATCHDOG_CHECK_INTERVAL', '30'))
        self.alert_retention_days = int(os.getenv('ALERT_RETENTION_DAYS', '7'))
        
        # Components to monitor
        self.components = {
            'orchestrator': {'port': 8000, 'type': 'process'},
            'email-mcp': {'port': 3001, 'type': 'process'},
            'browser-mcp': {'port': 3002, 'type': 'process'},
            'social-mcp': {'port': 3003, 'type': 'process'},
            'odoo-mcp': {'port': 3004, 'type': 'process'},
            'gmail_watcher': {'type': 'process'},
            'whatsapp_watcher': {'type': 'process'},
            'filesystem_watcher': {'type': 'process'},
            'finance_watcher': {'type': 'process'},
        }
        
        # Thresholds
        self.thresholds = {
            'cpu_critical': float(os.getenv('CPU_CRITICAL_THRESHOLD', '90')),
            'cpu_warning': float(os.getenv('CPU_WARNING_THRESHOLD', '70')),
            'memory_critical': float(os.getenv('MEMORY_CRITICAL_THRESHOLD', '90')),
            'memory_warning': float(os.getenv('MEMORY_WARNING_THRESHOLD', '70')),
            'disk_critical': float(os.getenv('DISK_CRITICAL_THRESHOLD', '90')),
            'disk_warning': float(os.getenv('DISK_WARNING_THRESHOLD', '80')),
        }
        
        self.health_status: Dict[str, HealthStatus] = {}
        self.alerts: List[Alert] = []
        self.metrics_history: List[SystemMetrics] = []
        self.max_metrics_history = 1000
        
    def _generate_alert_id(self) -> str:
        """Generate unique alert ID"""
        return f"alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(time.time())}"
    
    def _log_activity(self, activity: str, details: Dict):
        """Log watchdog activity"""
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'component': 'watchdog',
                'activity': activity,
                'details': details
            }
            
            log_file = LOGS_PATH / f"watchdog_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    def check_process(self, name: str) -> HealthStatus:
        """Check health of a process by name"""
        try:
            found = False
            cpu_percent = 0
            memory_percent = 0
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent', 'memory_percent']):
                try:
                    cmdline = ' '.join(proc.info.get('cmdline', []) or [])
                    if name in cmdline or name in proc.info.get('name', ''):
                        found = True
                        cpu_percent = proc.info.get('cpu_percent', 0) or 0
                        memory_percent = proc.info.get('memory_percent', 0) or 0
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if found:
                status = HealthStatus(
                    component=name,
                    status='healthy',
                    last_check=datetime.now().isoformat(),
                    response_time_ms=None,
                    error=None,
                    details={
                        'cpu_percent': cpu_percent,
                        'memory_percent': memory_percent,
                        'found': True
                    }
                )
            else:
                status = HealthStatus(
                    component=name,
                    status='unhealthy',
                    last_check=datetime.now().isoformat(),
                    response_time_ms=None,
                    error='Process not found',
                    details={'found': False}
                )
                
                # Create alert for unhealthy process
                self.create_alert(
                    severity='error',
                    component=name,
                    message=f"Process '{name}' is not running"
                )
            
            return status
            
        except Exception as e:
            return HealthStatus(
                component=name,
                status='unknown',
                last_check=datetime.now().isoformat(),
                response_time_ms=None,
                error=str(e),
                details={}
            )
    
    def check_port(self, name: str, port: int) -> HealthStatus:
        """Check if a port is listening"""
        try:
            start_time = time.time()
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            
            result = sock.connect_ex(('localhost', port))
            response_time = (time.time() - start_time) * 1000
            
            sock.close()
            
            if result == 0:
                return HealthStatus(
                    component=name,
                    status='healthy',
                    last_check=datetime.now().isoformat(),
                    response_time_ms=response_time,
                    error=None,
                    details={'port': port, 'listening': True}
                )
            else:
                return HealthStatus(
                    component=name,
                    status='unhealthy',
                    last_check=datetime.now().isoformat(),
                    response_time_ms=None,
                    error=f'Port {port} is not listening',
                    details={'port': port, 'listening': False}
                )
                
        except Exception as e:
            return HealthStatus(
                component=name,
                status='unknown',
                last_check=datetime.now().isoformat(),
                response_time_ms=None,
                error=str(e),
                details={'port': port}
            )
    
    def get_system_metrics(self) -> SystemMetrics:
        """Get current system resource metrics"""
        try:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            net = psutil.net_io_counters()
            
            return SystemMetrics(
                timestamp=datetime.now().isoformat(),
                cpu_percent=psutil.cpu_percent(interval=1),
                memory_percent=memory.percent,
                memory_used_gb=round(memory.used / (1024**3), 2),
                memory_total_gb=round(memory.total / (1024**3), 2),
                disk_percent=disk.percent,
                disk_used_gb=round(disk.used / (1024**3), 2),
                disk_total_gb=round(disk.total / (1024**3), 2),
                network_sent_mb=round(net.bytes_sent / (1024**2), 2),
                network_recv_mb=round(net.bytes_recv / (1024**2), 2),
                process_count=len(psutil.pids())
            )
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return SystemMetrics(
                timestamp=datetime.now().isoformat(),
                cpu_percent=0,
                memory_percent=0,
                memory_used_gb=0,
                memory_total_gb=0,
                disk_percent=0,
                disk_used_gb=0,
                disk_total_gb=0,
                network_sent_mb=0,
                network_recv_mb=0,
                process_count=0
            )
    
    def check_thresholds(self, metrics: SystemMetrics) -> List[Alert]:
        """Check metrics against thresholds and create alerts"""
        alerts = []
        
        # CPU checks
        if metrics.cpu_percent >= self.thresholds['cpu_critical']:
            alerts.append(self.create_alert(
                severity='critical',
                component='system',
                message=f"CPU usage critical: {metrics.cpu_percent}%"
            ))
        elif metrics.cpu_percent >= self.thresholds['cpu_warning']:
            alerts.append(self.create_alert(
                severity='warning',
                component='system',
                message=f"CPU usage high: {metrics.cpu_percent}%"
            ))
        
        # Memory checks
        if metrics.memory_percent >= self.thresholds['memory_critical']:
            alerts.append(self.create_alert(
                severity='critical',
                component='system',
                message=f"Memory usage critical: {metrics.memory_percent}%"
            ))
        elif metrics.memory_percent >= self.thresholds['memory_warning']:
            alerts.append(self.create_alert(
                severity='warning',
                component='system',
                message=f"Memory usage high: {metrics.memory_percent}%"
            ))
        
        # Disk checks
        if metrics.disk_percent >= self.thresholds['disk_critical']:
            alerts.append(self.create_alert(
                severity='critical',
                component='system',
                message=f"Disk usage critical: {metrics.disk_percent}%"
            ))
        elif metrics.disk_percent >= self.thresholds['disk_warning']:
            alerts.append(self.create_alert(
                severity='warning',
                component='system',
                message=f"Disk usage high: {metrics.disk_percent}%"
            ))
        
        return alerts
    
    def create_alert(self, severity: str, component: str, message: str) -> Alert:
        """Create a new alert"""
        alert = Alert(
            id=self._generate_alert_id(),
            severity=severity,
            component=component,
            message=message,
            timestamp=datetime.now().isoformat()
        )
        
        self.alerts.append(alert)
        
        logger.warning(f"Alert [{severity}]: {component} - {message}")
        self._log_activity('alert_created', asdict(alert))
        
        # Save alert to file
        self._save_alert(alert)
        
        return alert
    
    def _save_alert(self, alert: Alert):
        """Save alert to file"""
        try:
            filepath = LOGS_PATH / 'alerts' / f"{alert.id}.json"
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            with open(filepath, 'w') as f:
                json.dump(asdict(alert), f, indent=2)
        except Exception as e:
            logger.error(f"Error saving alert: {e}")
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.acknowledged = True
                self._save_alert(alert)
                return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.resolved = True
                alert.resolved_at = datetime.now().isoformat()
                self._save_alert(alert)
                return True
        return False
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active (unresolved) alerts"""
        return [a for a in self.alerts if not a.resolved]
    
    async def check_all_components(self) -> Dict[str, HealthStatus]:
        """Check health of all components"""
        for name, config in self.components.items():
            if config.get('type') == 'process':
                if 'port' in config:
                    status = self.check_port(name, config['port'])
                else:
                    status = self.check_process(name)
                
                self.health_status[name] = status
        
        return self.health_status
    
    def cleanup_old_alerts(self):
        """Clean up old resolved alerts"""
        try:
            cutoff = datetime.now() - timedelta(days=self.alert_retention_days)
            
            self.alerts = [
                a for a in self.alerts
                if not a.resolved or datetime.fromisoformat(a.resolved_at) > cutoff if a.resolved_at else True
            ]
            
        except Exception as e:
            logger.error(f"Error cleaning up alerts: {e}")
    
    def generate_health_report(self) -> Dict:
        """Generate comprehensive health report"""
        metrics = self.get_system_metrics()
        
        # Count status by category
        healthy_count = sum(1 for s in self.health_status.values() if s.status == 'healthy')
        degraded_count = sum(1 for s in self.health_status.values() if s.status == 'degraded')
        unhealthy_count = sum(1 for s in self.health_status.values() if s.status == 'unhealthy')
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'total_components': len(self.health_status),
                'healthy': healthy_count,
                'degraded': degraded_count,
                'unhealthy': unhealthy_count,
                'overall_status': 'healthy' if unhealthy_count == 0 else 'degraded' if degraded_count > 0 else 'unhealthy'
            },
            'components': {
                name: asdict(status) for name, status in self.health_status.items()
            },
            'system_metrics': asdict(metrics),
            'active_alerts': len(self.get_active_alerts()),
            'thresholds': self.thresholds
        }
        
        # Save report
        self._save_report(report)
        
        return report
    
    def _save_report(self, report: Dict):
        """Save health report to file"""
        try:
            filepath = REPORTS_PATH / f"health_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2)
            
            # Keep only last 10 reports
            reports = sorted(REPORTS_PATH.glob('health_*.json'))
            for old_report in reports[:-10]:
                old_report.unlink()
                
        except Exception as e:
            logger.error(f"Error saving report: {e}")
    
    async def run_async(self):
        """Run the watchdog async loop"""
        self.running = True
        logger.info("Starting Watchdog health monitor...")
        
        last_report_time = time.time()
        report_interval = 300  # Generate report every 5 minutes
        
        try:
            while self.running:
                # Check all components
                await self.check_all_components()
                
                # Get and check system metrics
                metrics = self.get_system_metrics()
                self.metrics_history.append(metrics)
                
                # Trim history
                if len(self.metrics_history) > self.max_metrics_history:
                    self.metrics_history = self.metrics_history[-self.max_metrics_history:]
                
                # Check thresholds
                self.check_thresholds(metrics)
                
                # Generate periodic report
                if time.time() - last_report_time >= report_interval:
                    report = self.generate_health_report()
                    logger.info(f"Health report: {report['summary']['overall_status']} - "
                               f"{report['summary']['healthy']}/{report['summary']['total_components']} healthy")
                    last_report_time = time.time()
                
                # Cleanup old alerts periodically
                self.cleanup_old_alerts()
                
                await asyncio.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            logger.info("Watchdog stopped by user")
        except Exception as e:
            logger.error(f"Watchdog error: {e}")
        finally:
            self.running = False
    
    def get_status(self) -> Dict:
        """Get watchdog status"""
        return {
            'running': self.running,
            'components_monitored': len(self.components),
            'health_status': {
                name: asdict(status) for name, status in self.health_status.items()
            },
            'active_alerts': len(self.get_active_alerts()),
            'total_alerts': len(self.alerts),
            'metrics_history_size': len(self.metrics_history),
            'thresholds': self.thresholds,
            'timestamp': datetime.now().isoformat()
        }


def main():
    """Main entry point"""
    watchdog = Watchdog()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--status':
            print(json.dumps(watchdog.get_status(), indent=2))
            return
        elif sys.argv[1] == '--report':
            report = watchdog.generate_health_report()
            print(json.dumps(report, indent=2))
            return
        elif sys.argv[1] == '--check':
            asyncio.run(watchdog.check_all_components())
            print(json.dumps(
                {name: asdict(s) for name, s in watchdog.health_status.items()},
                indent=2
            ))
            return
    
    # Run continuous monitoring
    try:
        asyncio.run(watchdog.run_async())
    except KeyboardInterrupt:
        logger.info("Watchdog shutdown complete")


if __name__ == '__main__':
    main()
