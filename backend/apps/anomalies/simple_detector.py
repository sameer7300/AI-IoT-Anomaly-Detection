"""
Simple anomaly detection without Celery - for development use.
This provides basic statistical anomaly detection for phone sensor data.
"""

import numpy as np
from django.utils import timezone
from datetime import timedelta
from .models import Anomaly
from apps.ingest.models import SensorReading
import logging

logger = logging.getLogger('anomaly_detection')

# Try to import PyTorch for ML model
try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not available. Using statistical detection only.")

class SimpleAnomalyDetector:
    """Simple statistical anomaly detector for phone sensors."""
    
    def __init__(self):
        # Define normal ranges for phone sensors
        self.sensor_ranges = {
            'accelerometer_x': {'min': -2.0, 'max': 2.0, 'anomaly_threshold': 3.0},
            'accelerometer_y': {'min': -2.0, 'max': 2.0, 'anomaly_threshold': 3.0},
            'accelerometer_z': {'min': 8.0, 'max': 12.0, 'anomaly_threshold': 5.0},
            'battery_level': {'min': 10.0, 'max': 100.0, 'anomaly_threshold': 5.0},
            'phone_temperature': {'min': 20.0, 'max': 45.0, 'anomaly_threshold': 50.0},
            'signal_strength': {'min': -100.0, 'max': -30.0, 'anomaly_threshold': -110.0},
            'step_count': {'min': 0.0, 'max': 100.0, 'anomaly_threshold': 200.0},
            'memory_usage': {'min': 20.0, 'max': 90.0, 'anomaly_threshold': 95.0},
        }
    
    def detect_anomalies(self, reading):
        """
        Detect anomalies in a sensor reading.
        Returns list of detected anomalies.
        """
        anomalies = []
        
        # Get sensor configuration
        sensor_config = self.sensor_ranges.get(reading.metric_name)
        if not sensor_config:
            return anomalies
        
        # Check for simple threshold anomalies
        anomaly_detected = False
        anomaly_type = None
        severity = 'low'
        description = ""
        
        value = float(reading.value)
        logger.info(f"Checking {reading.metric_name} = {value} for anomalies")
        
        if reading.metric_name.startswith('accelerometer'):
            # Detect sudden movements (drops, shakes)
            if abs(value) > sensor_config['anomaly_threshold']:
                anomaly_detected = True
                anomaly_type = 'sudden_movement'
                severity = 'medium' if abs(value) > 4.0 else 'low'
                description = f"Sudden movement detected: {reading.metric_name} = {value:.2f}"
                
        elif reading.metric_name == 'battery_level':
            # Detect rapid battery drain
            if value < 15.0:
                anomaly_detected = True
                anomaly_type = 'low_battery'
                severity = 'high' if value < 10.0 else 'medium'
                description = f"Low battery level: {value:.1f}%"
                
        elif reading.metric_name == 'phone_temperature':
            # Detect overheating
            if value > sensor_config['anomaly_threshold']:
                anomaly_detected = True
                anomaly_type = 'overheating'
                severity = 'high' if value > 55.0 else 'medium'
                description = f"Phone overheating: {value:.1f}°C"
                
        elif reading.metric_name == 'memory_usage':
            # Detect high memory usage
            if value > sensor_config['anomaly_threshold']:
                anomaly_detected = True
                anomaly_type = 'high_memory'
                severity = 'medium'
                description = f"High memory usage: {value:.1f}%"
                
        elif reading.metric_name == 'signal_strength':
            # Detect signal loss
            if value < sensor_config['anomaly_threshold']:
                anomaly_detected = True
                anomaly_type = 'signal_loss'
                severity = 'low'
                description = f"Weak signal: {value:.1f} dBm"
        
        # Create anomaly record if detected
        if anomaly_detected:
            try:
                # Create a simple data window for this reading
                from apps.ingest.models import DataWindow
                
                # Get or create a simple ML model record
                from .models import AnomalyDetectionModel
                model, created = AnomalyDetectionModel.objects.get_or_create(
                    device_type=reading.device.device_type,
                    metric_name=reading.metric_name,
                    version='1.0',
                    defaults={
                        'name': f"Statistical Detector - {reading.metric_name}",
                        'model_type': 'statistical',
                        'file_path': '/dev/null',  # No actual file for statistical detector
                        'status': 'active',
                        'created_by_id': reading.device.owner_id,
                        'threshold': sensor_config['anomaly_threshold']
                    }
                )
                if created:
                    logger.info(f"Created new ML model for {reading.metric_name}")
                
                # Create a data window for this reading
                window_start = reading.timestamp - timedelta(minutes=1)
                window_end = reading.timestamp + timedelta(minutes=1)
                
                data_window, _ = DataWindow.objects.get_or_create(
                    device=reading.device,
                    metric_name=reading.metric_name,
                    start_time=window_start,
                    end_time=window_end,
                    defaults={
                        'window_size': 2,
                        'mean_value': value,
                        'std_value': 0.0,
                        'min_value': value,
                        'max_value': value,
                        'features': {'reading_value': value},
                        'is_processed': True
                    }
                )
                
                anomaly = Anomaly.objects.create(
                    device=reading.device,
                    data_window=data_window,
                    model=model,
                    metric_name=reading.metric_name,
                    anomaly_score=0.8,  # Simple detector confidence
                    threshold=sensor_config['anomaly_threshold'],
                    severity=severity,
                    start_time=window_start,
                    end_time=window_end,
                    description=description,
                    status='new',
                    raw_data={'reading_value': value, 'threshold': sensor_config['anomaly_threshold']}
                )
                anomalies.append(anomaly)
                logger.info(f"Anomaly detected: {description}")
                
                # Trigger alert if severity is medium or high
                if severity in ['medium', 'high']:
                    self.create_alert(anomaly)
                    
            except Exception as e:
                logger.error(f"Error creating anomaly: {e}")
        
        return anomalies
    
    def create_alert(self, anomaly):
        """Create an alert for the anomaly."""
        from .models import Alert
        
        try:
            # Get the device owner as recipient
            from django.contrib.auth.models import User
            recipient = anomaly.device.owner
            
            alert = Alert.objects.create(
                anomaly=anomaly,
                recipient=recipient,
                channel='websocket',
                subject=f"Anomaly Alert: {anomaly.metric_name}",
                message=anomaly.description,
                status='sent',  # Set as sent immediately for demo
                sent_at=timezone.now()
            )
            
            logger.info(f"Alert created: {alert.subject}")
            
            # Send WebSocket notification
            self.send_websocket_alert(anomaly, alert)
            
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
    
    def send_websocket_alert(self, anomaly, alert):
        """Send real-time alert via WebSocket."""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            
            channel_layer = get_channel_layer()
            if channel_layer:
                # Send to anonymous users (for development)
                async_to_sync(channel_layer.group_send)(
                    "anonymous_user",  # Anonymous user group for development
                    {
                        'type': 'anomaly_detected',
                        'anomaly': {
                            'id': str(anomaly.id),
                            'device_name': anomaly.device.name,
                            'metric_name': anomaly.metric_name,
                            'severity': anomaly.severity,
                            'description': anomaly.description,
                            'detected_at': anomaly.detected_at.isoformat(),
                            'anomaly_score': anomaly.anomaly_score
                        },
                        'alert': {
                            'id': str(alert.id),
                            'subject': alert.subject,
                            'message': alert.message,
                            'channel': alert.channel,
                            'status': alert.status
                        }
                    }
                )
                
                # Also send to authenticated user group if available
                try:
                    user_id = anomaly.device.owner.id
                    async_to_sync(channel_layer.group_send)(
                        f"anomalies_user_{user_id}",
                        {
                            'type': 'anomaly_detected',
                            'anomaly': {
                                'id': str(anomaly.id),
                                'device_name': anomaly.device.name,
                                'metric_name': anomaly.metric_name,
                                'severity': anomaly.severity,
                                'description': anomaly.description,
                                'detected_at': anomaly.detected_at.isoformat(),
                                'anomaly_score': anomaly.anomaly_score
                            },
                            'alert': {
                                'id': str(alert.id),
                                'subject': alert.subject,
                                'message': alert.message,
                                'channel': alert.channel,
                                'status': alert.status
                            }
                        }
                    )
                except Exception as e:
                    logger.error(f"Error sending to user group: {e}")
                logger.info(f"WebSocket alert sent for anomaly {anomaly.id}")
        except Exception as e:
            logger.error(f"Error sending WebSocket alert: {e}")
    
    def get_recent_statistics(self, device=None, hours=24):
        """Get recent anomaly statistics."""
        since = timezone.now() - timedelta(hours=hours)
        
        queryset = Anomaly.objects.filter(detected_at__gte=since)
        if device:
            queryset = queryset.filter(device=device)
        
        total_anomalies = queryset.count()
        severity_breakdown = {
            'low': queryset.filter(severity='low').count(),
            'medium': queryset.filter(severity='medium').count(),
            'high': queryset.filter(severity='high').count(),
        }
        
        return {
            'total_anomalies': total_anomalies,
            'recent_anomalies': total_anomalies,  # Same for 24h window
            'severity_breakdown': severity_breakdown,
            'anomaly_rate_24h': total_anomalies / max(hours, 1) if hours > 0 else 0,
        }

# Global detector instance
detector = SimpleAnomalyDetector()
simple_detector = detector  # Alias for backward compatibility
