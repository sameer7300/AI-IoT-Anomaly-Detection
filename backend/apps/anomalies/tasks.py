"""
Celery tasks for anomaly detection and alerting.
"""

from .simple_detector import simple_detector
from .phone_ml_model import phone_ml_detector
from .ensemble_detector import ensemble_detector
from .intelligent_alerts import intelligent_alert_manager
from celery import shared_task
from django.contrib.auth.models import User
from django.conf import settings
import logging
import asyncio
from typing import Dict, Any

from .models import Anomaly, Alert, AlertRule, AnomalyDetectionModel
from .consumers import send_anomaly_to_user, send_anomaly_to_device_subscribers
from ml_service.scoring.inference import get_inference_service

logger = logging.getLogger('anomaly_detection')


@shared_task
def detect_anomalies_for_window(window_id):
    """
    Run anomaly detection on a data window.
    Updated version that actually uses ML models.
    """
    from apps.ingest.models import DataWindow
    
    try:
        window = DataWindow.objects.get(id=window_id)
        
        # Get appropriate model for this device type and metric
        model = get_active_model_for_device(window.device, window.metric_name)
        
        if not model:
            logger.warning(f"No active model found for device {window.device.name}, metric {window.metric_name}")
            return
        
        # Get inference service
        inference_service = get_inference_service()
        
        # Prepare window data for inference
        window_data = get_window_data(window)
        
        if window_data is None or len(window_data) == 0:
            logger.warning(f"No data available for window {window_id}")
            return
        
        # Run inference
        try:
            result = inference_service.predict_anomaly(
                model_name=get_model_name(model),
                data=window_data,
                return_score=True
            )
            
            # Update model last used timestamp
            model.update_last_used()
            
            # Check if anomaly detected
            if result['is_anomaly']:
                # Determine severity based on score and confidence
                severity = determine_severity(result['anomaly_score'], result['confidence'])
                
                # Try ensemble model detection (v1.1 feature)
                try:
                    ensemble_result = ensemble_detector.detect_anomaly(window_data)
                    if ensemble_result and ensemble_result.get('is_anomaly'):
                        logger.info(f"Ensemble detector found anomaly: {ensemble_result}")
                        
                        anomaly = Anomaly.objects.create(
                            device=window.device,
                            data_window=window,
                            model=model,
                            metric_name=window.metric_name,
                            anomaly_score=ensemble_result.get('anomaly_score', 0.8),
                            threshold=0.6,  # Ensemble threshold
                            severity=ensemble_result.get('severity', 'medium'),
                            start_time=window.start_time,
                            end_time=window.end_time,
                            description=f"Ensemble anomaly detected (confidence: {ensemble_result.get('confidence', 0.0):.2f})",
                            # v1.1 Enhanced Intelligence & Analytics fields
                            confidence=ensemble_result.get('confidence', 0.0),
                            model_type='ensemble',
                            individual_scores=ensemble_result.get('individual_scores', {}),
                            detection_method='ensemble_ml',
                            raw_data={
                                'window_features': window.features,
                                'inference_result': result,
                                'window_stats': {
                                    'mean': window.mean_value,
                                    'std': window.std_value,
                                    'min': window.min_value,
                                    'max': window.max_value
                                },
                                'ensemble_result': ensemble_result
                            }
                        )
                        
                        logger.info(f"Created ensemble anomaly: {anomaly.id}")
                        
                        # Trigger alert processing
                        process_anomaly_alerts.delay(anomaly.id)
                        
                        # Send real-time notifications
                        send_realtime_anomaly_notification.delay(anomaly.id)
                        
                except Exception as e:
                    logger.error(f"Ensemble detection failed: {e}")
                    # Fall back to ML model detection
                    
                    try:
                        ml_result = phone_ml_detector.detect_anomaly(window_data)
                        if ml_result and ml_result.get('is_anomaly'):
                            logger.info(f"ML detector found anomaly: {ml_result}")
                            
                            anomaly = Anomaly.objects.create(
                                device=window.device,
                                data_window=window,
                                model=model,
                                metric_name=window.metric_name,
                                anomaly_score=ml_result.get('confidence', 0.8),
                                threshold=ml_result.get('threshold', 0.5),
                                severity='medium',
                                start_time=window.start_time,
                                end_time=window.end_time,
                                description=f"ML anomaly: {ml_result.get('anomaly_type', 'unknown')}",
                                # v1.1 Enhanced Intelligence & Analytics fields
                                confidence=ml_result.get('confidence', 0.0),
                                model_type='autoencoder',
                                individual_scores={'autoencoder': ml_result.get('confidence', 0.0)},
                                detection_method='autoencoder_ml',
                                raw_data={
                                    'window_features': window.features,
                                    'inference_result': result,
                                    'window_stats': {
                                        'mean': window.mean_value,
                                        'std': window.std_value,
                                        'min': window.min_value,
                                        'max': window.max_value
                                    },
                                    'ml_result': ml_result
                                }
                            )
                            
                            logger.info(f"Created ML anomaly: {anomaly.id}")
                            
                            # Trigger alert processing
                            process_anomaly_alerts.delay(anomaly.id)
                            
                            # Send real-time notifications
                            send_realtime_anomaly_notification.delay(anomaly.id)
                            
                    except Exception as e2:
                        logger.error(f"ML detection also failed: {e2}")
                        
            else:
                # Create anomaly record
                anomaly = Anomaly.objects.create(
                    device=window.device,
                    data_window=window,
                    model=model,
                    metric_name=window.metric_name,
                    anomaly_score=result['anomaly_score'],
                    threshold=result['threshold'],
                    severity=severity,
                    start_time=window.start_time,
                    end_time=window.end_time,
                    description=generate_anomaly_description(window, result),
                    # v1.1 Enhanced Intelligence & Analytics fields
                    confidence=result.get('confidence', 0.7),  # Statistical has moderate confidence
                    model_type='statistical',
                    individual_scores={'statistical': result.get('confidence', 0.7)},
                    detection_method='statistical_threshold',
                    raw_data={
                        'window_features': window.features,
                        'inference_result': result,
                        'window_stats': {
                            'mean': window.mean_value,
                            'std': window.std_value,
                            'min': window.min_value,
                            'max': window.max_value
                        }
                    }
                )
                
                logger.info(f"Anomaly detected: {anomaly}")
                
                # Trigger alert processing
                process_anomaly_alerts.delay(anomaly.id)
                
                # Send real-time notifications
                send_realtime_anomaly_notification.delay(anomaly.id)
                
        except Exception as e:
            logger.error(f"Error running inference for window {window_id}: {str(e)}")
            
        # Mark window as processed
        window.is_processed = True
        window.save(update_fields=['is_processed'])
        
    except DataWindow.DoesNotExist:
        logger.error(f"Window {window_id} not found")
    except Exception as e:
        logger.error(f"Error in anomaly detection for window {window_id}: {str(e)}")


@shared_task
def process_anomaly_alerts(anomaly_id):
    """
    Process alerts for a detected anomaly.
    """
    try:
        anomaly = Anomaly.objects.get(id=anomaly_id)
        
        # Get all active alert rules
        alert_rules = AlertRule.objects.filter(is_active=True)
        
        for rule in alert_rules:
            if rule.should_trigger(anomaly):
                # Trigger the alert rule
                rule.trigger(anomaly)
                logger.info(f"Triggered alert rule '{rule.name}' for anomaly {anomaly_id}")
        
        # Send alerts that were created
        pending_alerts = Alert.objects.filter(
            anomaly=anomaly,
            status='pending'
        )
        
        for alert in pending_alerts:
            send_alert.delay(alert.id)
            
    except Anomaly.DoesNotExist:
        logger.error(f"Anomaly {anomaly_id} not found")
    except Exception as e:
        logger.error(f"Error processing alerts for anomaly {anomaly_id}: {str(e)}")


@shared_task
def send_alert(alert_id):
    """
    Send an individual alert.
    """
    try:
        alert = Alert.objects.get(id=alert_id)
        
        if alert.channel == 'email':
            success = send_email_alert(alert)
        elif alert.channel == 'websocket':
            success = send_websocket_alert(alert)
        elif alert.channel == 'webhook':
            success = send_webhook_alert(alert)
        else:
            logger.warning(f"Unsupported alert channel: {alert.channel}")
            success = False
        
        if success:
            alert.mark_sent()
            logger.info(f"Alert {alert_id} sent successfully via {alert.channel}")
        else:
            alert.mark_failed("Failed to send alert")
            logger.error(f"Failed to send alert {alert_id} via {alert.channel}")
            
    except Alert.DoesNotExist:
        logger.error(f"Alert {alert_id} not found")
    except Exception as e:
        logger.error(f"Error sending alert {alert_id}: {str(e)}")


@shared_task
def send_realtime_anomaly_notification(anomaly_id):
    """
    Send real-time WebSocket notification for anomaly.
    """
    try:
        anomaly = Anomaly.objects.get(id=anomaly_id)
        
        # Serialize anomaly data
        from .serializers import AnomalySerializer
        serializer = AnomalySerializer(anomaly)
        anomaly_data = serializer.data
        
        # Send to device owner
        user_id = anomaly.device.owner.id
        
        # Use asyncio to send WebSocket messages
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # Send to user
            loop.run_until_complete(send_anomaly_to_user(user_id, anomaly_data))
            
            # Send to device subscribers
            loop.run_until_complete(send_anomaly_to_device_subscribers(
                str(anomaly.device.id), anomaly_data
            ))
            
            logger.info(f"Sent real-time notification for anomaly {anomaly_id}")
            
        finally:
            loop.close()
            
    except Anomaly.DoesNotExist:
        logger.error(f"Anomaly {anomaly_id} not found")
    except Exception as e:
        logger.error(f"Error sending real-time notification for anomaly {anomaly_id}: {str(e)}")


@shared_task
def process_anomaly_feedback(feedback_data):
    """
    Process user feedback on anomaly detection.
    """
    try:
        anomaly_id = feedback_data['anomaly_id']
        feedback_type = feedback_data['feedback_type']
        user_id = feedback_data['user_id']
        
        anomaly = Anomaly.objects.get(id=anomaly_id)
        user = User.objects.get(id=user_id)
        
        # Update anomaly based on feedback
        if feedback_type == 'false_positive':
            anomaly.mark_false_positive()
            logger.info(f"Anomaly {anomaly_id} marked as false positive by user {user.username}")
            
        elif feedback_type == 'severity_wrong':
            new_severity = feedback_data.get('user_severity')
            if new_severity and new_severity in dict(Anomaly.SEVERITY_CHOICES):
                anomaly.severity = new_severity
                anomaly.save(update_fields=['severity'])
                logger.info(f"Anomaly {anomaly_id} severity updated to {new_severity}")
        
        # Store feedback for model improvement (could be used for retraining)
        # This is a placeholder for future ML model improvement features
        
        logger.info(f"Processed feedback for anomaly {anomaly_id}: {feedback_type}")
        
    except (Anomaly.DoesNotExist, User.DoesNotExist) as e:
        logger.error(f"Error processing feedback: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error processing feedback: {str(e)}")


@shared_task
def cleanup_old_anomalies():
    """
    Clean up old resolved anomalies and alerts.
    """
    try:
        # Keep resolved anomalies for 90 days
        cutoff_date = timezone.now() - timezone.timedelta(days=90)
        
        old_anomalies = Anomaly.objects.filter(
            status='resolved',
            resolved_at__lt=cutoff_date
        )
        
        count = old_anomalies.count()
        old_anomalies.delete()
        
        logger.info(f"Cleaned up {count} old resolved anomalies")
        
        # Clean up old alerts (keep for 30 days)
        alert_cutoff = timezone.now() - timezone.timedelta(days=30)
        old_alerts = Alert.objects.filter(created_at__lt=alert_cutoff)
        
        alert_count = old_alerts.count()
        old_alerts.delete()
        
        logger.info(f"Cleaned up {alert_count} old alerts")
        
    except Exception as e:
        logger.error(f"Error in cleanup task: {str(e)}")


# Helper functions
def get_active_model_for_device(device, metric_name):
    """Get the active ML model for a device type and metric."""
    try:
        return AnomalyDetectionModel.objects.filter(
            device_type=device.device_type,
            metric_name=metric_name,
            status='active'
        ).first()
    except Exception:
        return None


def get_window_data(window):
    """Extract data from a window for ML inference."""
    from apps.ingest.models import SensorReading
    import numpy as np
    
    try:
        # Get readings in the window
        readings = SensorReading.objects.filter(
            device=window.device,
            metric_name=window.metric_name,
            timestamp__gte=window.start_time,
            timestamp__lte=window.end_time
        ).order_by('timestamp').values_list('value', flat=True)
        
        return np.array(list(readings))
        
    except Exception as e:
        logger.error(f"Error extracting window data: {str(e)}")
        return None


def get_model_name(model):
    """Generate model name for inference service."""
    return f"{model.device_type}_{model.metric_name}_{model.model_type}"


def determine_severity(anomaly_score, confidence):
    """Determine anomaly severity based on score and confidence."""
    # Simple heuristic - can be made more sophisticated
    if anomaly_score > 0.9 and confidence > 0.8:
        return 'critical'
    elif anomaly_score > 0.7 and confidence > 0.6:
        return 'high'
    elif anomaly_score > 0.5 and confidence > 0.4:
        return 'medium'
    else:
        return 'low'


def generate_anomaly_description(window, result):
    """Generate a human-readable description of the anomaly."""
    return f"Anomaly detected in {window.metric_name} with score {result['anomaly_score']:.3f} " \
           f"(threshold: {result['threshold']:.3f}). " \
           f"Confidence: {result['confidence']:.3f}"


def send_email_alert(alert):
    """Send email alert (placeholder)."""
    # Implement email sending logic here
    # For now, just log the alert
    logger.info(f"Would send email alert: {alert.subject} to {alert.recipient.email}")
    return True


def send_websocket_alert(alert):
    """Send WebSocket alert (placeholder)."""
    # WebSocket alerts are handled by send_realtime_anomaly_notification
    logger.info(f"WebSocket alert processed: {alert.subject}")
    return True


def send_webhook_alert(alert):
    """Send webhook alert (placeholder)."""
    # Implement webhook sending logic here
    logger.info(f"Would send webhook alert: {alert.subject}")
    return True


@shared_task
def train_ensemble_models_task(device_id=None, hours=48):
    """
    Celery task to train ensemble models for v1.1.
    
    Args:
        device_id: Optional device ID to train models for specific device
        hours: Hours of historical data to use for training
    """
    from apps.ingest.models import Device
    
    try:
        if device_id:
            # Train for specific device
            device = Device.objects.get(id=device_id)
            devices = [device]
            logger.info(f"Training ensemble models for device: {device.name}")
        else:
            # Train for all active devices
            devices = Device.objects.filter(is_active=True)
            logger.info(f"Training ensemble models for {devices.count()} active devices")
        
        results = []
        
        for device in devices:
            try:
                logger.info(f"Starting training for device: {device.name}")
                result = ensemble_detector.train_models(device, hours=hours)
                results.append({
                    'device_id': str(device.id),
                    'device_name': device.name,
                    'result': result
                })
                
                if result['status'] == 'success':
                    logger.info(f"Successfully trained ensemble models for {device.name}")
                else:
                    logger.warning(f"Training completed with status: {result['status']} for {device.name}")
                    
            except Exception as e:
                logger.error(f"Error training models for device {device.name}: {str(e)}")
                results.append({
                    'device_id': str(device.id),
                    'device_name': device.name,
                    'result': {'status': 'error', 'error': str(e)}
                })
        
        logger.info(f"Ensemble model training completed. Results: {results}")
        return results
        
    except Device.DoesNotExist:
        logger.error(f"Device with ID {device_id} not found")
        return {'error': f'Device {device_id} not found'}
    except Exception as e:
        logger.error(f"Error in ensemble model training task: {str(e)}")
        return {'error': str(e)}


@shared_task
def detect_anomaly_with_ensemble(reading_id):
    """
    Detect anomaly using ensemble detector for a specific reading.
    This is the main v1.1 anomaly detection task.
    """
    from apps.ingest.models import SensorReading
    
    try:
        reading = SensorReading.objects.get(id=reading_id)
        logger.info(f"Running ensemble anomaly detection for reading: {reading.id}")
        
        # Use ensemble detector
        result = ensemble_detector.detect_anomaly(reading)
        
        if result.get('is_anomaly'):
            # Create anomaly record
            anomaly = Anomaly.objects.create(
                device=reading.device,
                metric_name=reading.metric_name,
                anomaly_score=result.get('anomaly_score', 0.0),
                threshold=0.6,  # Ensemble threshold
                detected_at=reading.timestamp,
                description=result.get('description', f"Ensemble anomaly detected"),
                severity=result.get('severity', 'medium'),
                status='new',
                metadata=result
            )
            
            logger.info(f"Created ensemble anomaly: {anomaly.id} with score {result.get('anomaly_score'):.3f}")
            
            # Use intelligent alerting system (v1.1 feature)
            try:
                intelligent_alert = intelligent_alert_manager.process_anomaly(anomaly)
                if intelligent_alert:
                    logger.info(f"Intelligent alert created: {intelligent_alert.id}")
                else:
                    logger.info(f"Anomaly {anomaly.id} filtered by intelligent alerting")
            except Exception as e:
                logger.error(f"Intelligent alerting failed, falling back to standard alerts: {e}")
                # Fallback to standard alerting
                process_anomaly_alerts.delay(anomaly.id)
                send_realtime_anomaly_notification.delay(anomaly.id)
            
            return {
                'anomaly_created': True,
                'anomaly_id': str(anomaly.id),
                'result': result
            }
        else:
            logger.info(f"No anomaly detected for reading {reading.id}")
            return {
                'anomaly_created': False,
                'result': result
            }
            
    except SensorReading.DoesNotExist:
        logger.error(f"SensorReading with ID {reading_id} not found")
        return {'error': f'Reading {reading_id} not found'}
    except Exception as e:
        logger.error(f"Error in ensemble anomaly detection: {str(e)}")
        return {'error': str(e)}


@shared_task
def periodic_model_retraining():
    """
    Periodic task to retrain ensemble models.
    Should be run daily or weekly depending on data volume.
    """
    logger.info("Starting periodic ensemble model retraining")
    
    # Train models for all active devices using last 48 hours of data
    result = train_ensemble_models_task.delay(device_id=None, hours=48)
    
    logger.info("Periodic retraining task initiated")
    return "Retraining initiated"
