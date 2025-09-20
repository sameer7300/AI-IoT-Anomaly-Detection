"""
Intelligent Alerting System for v1.1
Provides smart filtering, confidence-based alerts, and alert fatigue reduction.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Q, Count
from django.contrib.auth.models import User

from .models import Anomaly, Alert, AlertRule
from .consumers import send_anomaly_to_user, send_anomaly_to_device_subscribers

logger = logging.getLogger(__name__)


class AlertOptimizer:
    """Optimizes alert configuration based on anomaly characteristics."""
    
    def __init__(self):
        self.priority_weights = {
            'critical': 1.0,
            'high': 0.8,
            'medium': 0.6,
            'low': 0.4
        }
        
    def optimize_alert(self, anomaly: Anomaly) -> Dict[str, Any]:
        """
        Optimize alert configuration based on anomaly characteristics.
        
        Returns:
            Dict with optimized alert configuration
        """
        
        # Base configuration
        config = {
            'priority': self._calculate_priority(anomaly),
            'urgency': self._calculate_urgency(anomaly),
            'channels': self._select_channels(anomaly),
            'escalation': self._get_escalation_path(anomaly),
            'timeout': self._get_auto_resolve_timeout(anomaly)
        }
        
        return config
    
    def _calculate_priority(self, anomaly: Anomaly) -> str:
        """Calculate alert priority based on anomaly characteristics."""
        
        # Base priority from anomaly severity
        base_priority = anomaly.severity
        
        # Adjust based on confidence
        confidence = anomaly.metadata.get('confidence', 0.5) if anomaly.metadata else 0.5
        
        if confidence < 0.3:
            # Low confidence - reduce priority
            if base_priority == 'critical':
                return 'high'
            elif base_priority == 'high':
                return 'medium'
            elif base_priority == 'medium':
                return 'low'
        elif confidence > 0.9:
            # Very high confidence - potentially increase priority
            if base_priority == 'high' and anomaly.anomaly_score > 0.9:
                return 'critical'
        
        return base_priority
    
    def _calculate_urgency(self, anomaly: Anomaly) -> str:
        """Calculate alert urgency."""
        
        # Check if this is a recurring pattern
        recent_similar = Anomaly.objects.filter(
            device=anomaly.device,
            metric_name=anomaly.metric_name,
            severity=anomaly.severity,
            detected_at__gte=timezone.now() - timedelta(hours=6)
        ).count()
        
        if recent_similar > 3:
            return 'high'  # Escalating pattern
        elif anomaly.severity in ['critical', 'high']:
            return 'high'
        else:
            return 'medium'
    
    def _select_channels(self, anomaly: Anomaly) -> List[str]:
        """Select appropriate alert channels."""
        
        channels = ['websocket']  # Always include real-time updates
        
        if anomaly.severity == 'critical':
            channels.extend(['email', 'sms'])
        elif anomaly.severity == 'high':
            channels.append('email')
        
        # Add webhook for external integrations
        if anomaly.device.metadata and anomaly.device.metadata.get('webhook_alerts'):
            channels.append('webhook')
        
        return channels
    
    def _get_escalation_path(self, anomaly: Anomaly) -> List[str]:
        """Get escalation path for the alert."""
        
        escalation = []
        
        # Device owner
        if anomaly.device.owner:
            escalation.append(f"user:{anomaly.device.owner.id}")
        
        # Add admin for critical alerts
        if anomaly.severity == 'critical':
            admin_users = User.objects.filter(is_staff=True)
            for admin in admin_users:
                escalation.append(f"user:{admin.id}")
        
        return escalation
    
    def _get_auto_resolve_timeout(self, anomaly: Anomaly) -> int:
        """Get auto-resolve timeout in minutes."""
        
        if anomaly.severity == 'critical':
            return 60  # 1 hour
        elif anomaly.severity == 'high':
            return 240  # 4 hours
        elif anomaly.severity == 'medium':
            return 720  # 12 hours
        else:
            return 1440  # 24 hours


class EscalationEngine:
    """Handles alert escalation logic."""
    
    def __init__(self):
        self.escalation_intervals = {
            'critical': 15,  # 15 minutes
            'high': 30,      # 30 minutes
            'medium': 60,    # 1 hour
            'low': 240       # 4 hours
        }
    
    def should_escalate(self, alert: Alert) -> bool:
        """Check if alert should be escalated."""
        
        if alert.status != 'sent':
            return False
        
        # Check if enough time has passed
        interval = self.escalation_intervals.get(alert.anomaly.severity, 60)
        escalation_time = alert.sent_at + timedelta(minutes=interval)
        
        return timezone.now() >= escalation_time
    
    def escalate_alert(self, alert: Alert) -> bool:
        """Escalate an alert to the next level."""
        
        try:
            # Create escalated alert
            escalated_alert = Alert.objects.create(
                anomaly=alert.anomaly,
                recipient=self._get_next_recipient(alert),
                channel='email',  # Escalated alerts typically go via email
                subject=f"ESCALATED: {alert.subject}",
                message=f"This alert has been escalated due to no response.\n\nOriginal alert:\n{alert.message}",
                priority='high',
                status='pending'
            )
            
            # Mark original alert as escalated
            alert.status = 'escalated'
            alert.save()
            
            logger.info(f"Alert {alert.id} escalated to {escalated_alert.recipient}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to escalate alert {alert.id}: {e}")
            return False
    
    def _get_next_recipient(self, alert: Alert) -> User:
        """Get next recipient in escalation chain."""
        
        # Simple escalation: go to admin users
        admin_users = User.objects.filter(is_staff=True).first()
        return admin_users or alert.recipient


class IntelligentAlertManager:
    """
    Main intelligent alerting system that combines optimization and filtering.
    """
    
    def __init__(self):
        self.alert_optimizer = AlertOptimizer()
        self.escalation_engine = EscalationEngine()
        self.alert_history = {}  # In-memory cache for recent alerts
        
    def process_anomaly(self, anomaly: Anomaly) -> Optional[Alert]:
        """
        Process an anomaly and decide whether to create an alert.
        
        Returns:
            Alert object if alert was created, None otherwise
        """
        
        logger.info(f"Processing anomaly {anomaly.id} for intelligent alerting")
        
        # Apply smart filtering
        if not self.should_alert(anomaly):
            logger.info(f"Anomaly {anomaly.id} filtered out - no alert created")
            return None
        
        # Optimize alert configuration
        alert_config = self.alert_optimizer.optimize_alert(anomaly)
        
        # Create alert
        alert = Alert.objects.create(
            anomaly=anomaly,
            recipient=anomaly.device.owner or User.objects.filter(is_staff=True).first(),
            channel='websocket',  # Primary channel
            subject=self._generate_subject(anomaly),
            message=self._generate_message(anomaly, alert_config),
            priority=alert_config['priority'],
            status='pending',
            metadata={
                'alert_config': alert_config,
                'intelligence_version': '1.1',
                'confidence': anomaly.metadata.get('confidence', 0.5) if anomaly.metadata else 0.5
            }
        )
        
        logger.info(f"Created intelligent alert {alert.id} for anomaly {anomaly.id}")
        
        # Send alert through optimized channels
        self._deliver_alert(alert, alert_config['channels'])
        
        # Store in history for future filtering
        self._update_alert_history(anomaly, alert)
        
        return alert
    
    def should_alert(self, anomaly: Anomaly) -> bool:
        """
        Intelligent filtering to reduce alert fatigue.
        
        Returns:
            True if alert should be sent, False otherwise
        """
        
        # Filter 1: Confidence threshold
        confidence = anomaly.metadata.get('confidence', 0.5) if anomaly.metadata else 0.5
        if confidence < 0.7:
            logger.info(f"Anomaly {anomaly.id} filtered: low confidence ({confidence:.2f})")
            return False
        
        # Filter 2: Duplicate suppression
        recent_similar = self._get_recent_similar_anomalies(anomaly)
        if len(recent_similar) > 3:  # Too many similar alerts
            logger.info(f"Anomaly {anomaly.id} filtered: too many similar alerts ({len(recent_similar)})")
            return False
        
        # Filter 3: Time-based filtering (don't alert too frequently)
        if self._is_too_frequent(anomaly):
            logger.info(f"Anomaly {anomaly.id} filtered: too frequent")
            return False
        
        # Filter 4: Severity threshold
        if anomaly.severity == 'low' and anomaly.anomaly_score < 0.8:
            logger.info(f"Anomaly {anomaly.id} filtered: low severity with low score")
            return False
        
        # Filter 5: Device-specific rules
        if not self._check_device_rules(anomaly):
            logger.info(f"Anomaly {anomaly.id} filtered: device rules")
            return False
        
        return True
    
    def _get_recent_similar_anomalies(self, anomaly: Anomaly, hours: int = 2) -> List[Anomaly]:
        """Get recent similar anomalies for duplicate detection."""
        
        since = timezone.now() - timedelta(hours=hours)
        
        similar = Anomaly.objects.filter(
            device=anomaly.device,
            metric_name=anomaly.metric_name,
            severity=anomaly.severity,
            detected_at__gte=since,
            detected_at__lt=anomaly.detected_at
        )
        
        return list(similar)
    
    def _is_too_frequent(self, anomaly: Anomaly, min_interval_minutes: int = 10) -> bool:
        """Check if alerts are being generated too frequently."""
        
        since = timezone.now() - timedelta(minutes=min_interval_minutes)
        
        recent_alerts = Alert.objects.filter(
            anomaly__device=anomaly.device,
            anomaly__metric_name=anomaly.metric_name,
            created_at__gte=since
        ).count()
        
        return recent_alerts > 0
    
    def _check_device_rules(self, anomaly: Anomaly) -> bool:
        """Check device-specific alerting rules."""
        
        # Check if device has alerting disabled
        if anomaly.device.metadata and anomaly.device.metadata.get('alerts_disabled'):
            return False
        
        # Check maintenance mode
        if anomaly.device.metadata and anomaly.device.metadata.get('maintenance_mode'):
            return False
        
        # Check time-based rules (e.g., quiet hours)
        current_hour = timezone.now().hour
        if anomaly.device.metadata and anomaly.device.metadata.get('quiet_hours'):
            quiet_start, quiet_end = anomaly.device.metadata['quiet_hours']
            if quiet_start <= current_hour <= quiet_end and anomaly.severity not in ['critical']:
                return False
        
        return True
    
    def _generate_subject(self, anomaly: Anomaly) -> str:
        """Generate intelligent alert subject."""
        
        severity_emoji = {
            'critical': '🚨',
            'high': '⚠️',
            'medium': '⚡',
            'low': 'ℹ️'
        }
        
        emoji = severity_emoji.get(anomaly.severity, '⚠️')
        
        return f"{emoji} {anomaly.severity.upper()}: {anomaly.device.name} - {anomaly.metric_name}"
    
    def _generate_message(self, anomaly: Anomaly, alert_config: Dict) -> str:
        """Generate intelligent alert message."""
        
        confidence = anomaly.metadata.get('confidence', 0.5) if anomaly.metadata else 0.5
        
        message = f"""
Anomaly detected on device: {anomaly.device.name}
Metric: {anomaly.metric_name}
Severity: {anomaly.severity.upper()}
Anomaly Score: {anomaly.anomaly_score:.3f}
Confidence: {confidence:.1%}
Detected: {anomaly.detected_at.strftime('%Y-%m-%d %H:%M:%S')}

Description: {anomaly.description}
"""
        
        # Add context from ensemble models
        if anomaly.metadata and 'individual_scores' in anomaly.metadata:
            message += "\nModel Breakdown:\n"
            for model, score in anomaly.metadata['individual_scores'].items():
                message += f"  - {model.title()}: {score:.3f}\n"
        
        # Add recommendations
        if anomaly.severity == 'critical':
            message += "\n🚨 IMMEDIATE ACTION REQUIRED"
        elif anomaly.severity == 'high':
            message += "\n⚠️ Please investigate soon"
        
        return message.strip()
    
    def _deliver_alert(self, alert: Alert, channels: List[str]) -> None:
        """Deliver alert through specified channels."""
        
        for channel in channels:
            try:
                if channel == 'websocket':
                    self._send_websocket_alert(alert)
                elif channel == 'email':
                    self._send_email_alert(alert)
                elif channel == 'sms':
                    self._send_sms_alert(alert)
                elif channel == 'webhook':
                    self._send_webhook_alert(alert)
                    
            except Exception as e:
                logger.error(f"Failed to send alert via {channel}: {e}")
    
    def _send_websocket_alert(self, alert: Alert) -> None:
        """Send real-time WebSocket alert."""
        
        from .tasks import send_realtime_anomaly_notification
        send_realtime_anomaly_notification.delay(alert.anomaly.id)
        
        alert.status = 'sent'
        alert.sent_at = timezone.now()
        alert.save()
    
    def _send_email_alert(self, alert: Alert) -> None:
        """Send email alert (placeholder)."""
        
        # TODO: Implement actual email sending
        logger.info(f"Would send email alert: {alert.subject} to {alert.recipient.email}")
        
        alert.status = 'sent'
        alert.sent_at = timezone.now()
        alert.save()
    
    def _send_sms_alert(self, alert: Alert) -> None:
        """Send SMS alert (placeholder)."""
        
        # TODO: Implement SMS sending
        logger.info(f"Would send SMS alert: {alert.subject}")
        
        alert.status = 'sent'
        alert.sent_at = timezone.now()
        alert.save()
    
    def _send_webhook_alert(self, alert: Alert) -> None:
        """Send webhook alert (placeholder)."""
        
        # TODO: Implement webhook sending
        logger.info(f"Would send webhook alert: {alert.subject}")
        
        alert.status = 'sent'
        alert.sent_at = timezone.now()
        alert.save()
    
    def _update_alert_history(self, anomaly: Anomaly, alert: Alert) -> None:
        """Update alert history for future filtering."""
        
        key = f"{anomaly.device.id}_{anomaly.metric_name}"
        
        if key not in self.alert_history:
            self.alert_history[key] = []
        
        self.alert_history[key].append({
            'timestamp': timezone.now(),
            'anomaly_id': anomaly.id,
            'alert_id': alert.id,
            'severity': anomaly.severity
        })
        
        # Keep only recent history (last 24 hours)
        cutoff = timezone.now() - timedelta(hours=24)
        self.alert_history[key] = [
            h for h in self.alert_history[key] 
            if h['timestamp'] >= cutoff
        ]
    
    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get intelligent alerting statistics."""
        
        total_anomalies = Anomaly.objects.count()
        total_alerts = Alert.objects.count()
        
        # Calculate alert rate
        alert_rate = (total_alerts / total_anomalies * 100) if total_anomalies > 0 else 0
        
        # Recent performance
        recent_anomalies = Anomaly.objects.filter(
            detected_at__gte=timezone.now() - timedelta(hours=24)
        ).count()
        
        recent_alerts = Alert.objects.filter(
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).count()
        
        recent_alert_rate = (recent_alerts / recent_anomalies * 100) if recent_anomalies > 0 else 0
        
        return {
            'total_anomalies': total_anomalies,
            'total_alerts': total_alerts,
            'overall_alert_rate': round(alert_rate, 1),
            'recent_24h_anomalies': recent_anomalies,
            'recent_24h_alerts': recent_alerts,
            'recent_alert_rate': round(recent_alert_rate, 1),
            'filtering_effectiveness': round(100 - recent_alert_rate, 1)
        }


# Global intelligent alert manager instance
intelligent_alert_manager = IntelligentAlertManager()
