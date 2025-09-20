"""
Celery tasks for data processing and anomaly detection.
"""

from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging
import numpy as np

from .models import SensorReading, DataWindow, Device

logger = logging.getLogger('anomaly_detection')


@shared_task
def process_new_reading(reading_id):
    """
    Process a new sensor reading for anomaly detection.
    """
    try:
        reading = SensorReading.objects.get(id=reading_id)
        
        # Create or update data windows
        create_data_windows_for_reading(reading)
        
        # Mark reading as processed
        reading.is_processed = True
        reading.save(update_fields=['is_processed'])
        
        logger.info(f"Processed reading {reading_id}")
        
    except SensorReading.DoesNotExist:
        logger.error(f"Reading {reading_id} not found")
    except Exception as e:
        logger.error(f"Error processing reading {reading_id}: {str(e)}")


@shared_task
def process_bulk_readings(reading_ids):
    """
    Process multiple sensor readings in bulk.
    """
    try:
        readings = SensorReading.objects.filter(id__in=reading_ids)
        
        for reading in readings:
            create_data_windows_for_reading(reading)
        
        # Mark all readings as processed
        SensorReading.objects.filter(id__in=reading_ids).update(is_processed=True)
        
        logger.info(f"Processed {len(reading_ids)} readings in bulk")
        
    except Exception as e:
        logger.error(f"Error processing bulk readings: {str(e)}")


def create_data_windows_for_reading(reading):
    """
    Create sliding windows for a new reading.
    """
    from django.conf import settings
    
    window_size = getattr(settings, 'ML_WINDOW_SIZE', 50)
    
    # Get recent readings for the same device and metric
    recent_readings = SensorReading.objects.filter(
        device=reading.device,
        metric_name=reading.metric_name,
        timestamp__lte=reading.timestamp
    ).order_by('-timestamp')[:window_size]
    
    if len(recent_readings) >= window_size:
        # Create a new data window
        readings_list = list(recent_readings)
        readings_list.reverse()  # Chronological order
        
        values = [r.value for r in readings_list]
        
        # Calculate statistics
        mean_val = np.mean(values)
        std_val = np.std(values)
        min_val = np.min(values)
        max_val = np.max(values)
        
        # Extract features
        features = extract_features(values)
        
        # Create the window
        window = DataWindow.objects.create(
            device=reading.device,
            metric_name=reading.metric_name,
            start_time=readings_list[0].timestamp,
            end_time=readings_list[-1].timestamp,
            window_size=len(readings_list),
            mean_value=mean_val,
            std_value=std_val,
            min_value=min_val,
            max_value=max_val,
            features=features
        )
        
        # Trigger anomaly detection
        detect_anomalies_for_window.delay(window.id)


def extract_features(values):
    """
    Extract features from a time series window.
    """
    values = np.array(values)
    
    features = {
        'mean': float(np.mean(values)),
        'std': float(np.std(values)),
        'min': float(np.min(values)),
        'max': float(np.max(values)),
        'median': float(np.median(values)),
        'range': float(np.max(values) - np.min(values)),
        'skewness': float(calculate_skewness(values)),
        'kurtosis': float(calculate_kurtosis(values)),
    }
    
    # Add trend features
    if len(values) > 1:
        # Linear trend
        x = np.arange(len(values))
        slope, intercept = np.polyfit(x, values, 1)
        features['trend_slope'] = float(slope)
        features['trend_intercept'] = float(intercept)
        
        # First and second derivatives
        diff1 = np.diff(values)
        features['mean_diff1'] = float(np.mean(diff1))
        features['std_diff1'] = float(np.std(diff1))
        
        if len(diff1) > 1:
            diff2 = np.diff(diff1)
            features['mean_diff2'] = float(np.mean(diff2))
            features['std_diff2'] = float(np.std(diff2))
    
    return features


def calculate_skewness(values):
    """Calculate skewness of the values."""
    mean_val = np.mean(values)
    std_val = np.std(values)
    if std_val == 0:
        return 0
    return np.mean(((values - mean_val) / std_val) ** 3)


def calculate_kurtosis(values):
    """Calculate kurtosis of the values."""
    mean_val = np.mean(values)
    std_val = np.std(values)
    if std_val == 0:
        return 0
    return np.mean(((values - mean_val) / std_val) ** 4) - 3


@shared_task
def detect_anomalies_for_window(window_id):
    """
    Run anomaly detection on a data window.
    This will be implemented when we create the ML models.
    """
    try:
        window = DataWindow.objects.get(id=window_id)
        
        # Placeholder for ML model inference
        # This will be implemented in the ml_service module
        
        logger.info(f"Anomaly detection triggered for window {window_id}")
        
    except DataWindow.DoesNotExist:
        logger.error(f"Window {window_id} not found")
    except Exception as e:
        logger.error(f"Error in anomaly detection for window {window_id}: {str(e)}")


@shared_task
def cleanup_old_data():
    """
    Periodic task to clean up old sensor readings and windows.
    """
    try:
        # Keep data for 30 days by default
        cutoff_date = timezone.now() - timedelta(days=30)
        
        # Delete old readings
        old_readings = SensorReading.objects.filter(timestamp__lt=cutoff_date)
        readings_count = old_readings.count()
        old_readings.delete()
        
        # Delete old windows
        old_windows = DataWindow.objects.filter(end_time__lt=cutoff_date)
        windows_count = old_windows.count()
        old_windows.delete()
        
        logger.info(f"Cleaned up {readings_count} old readings and {windows_count} old windows")
        
    except Exception as e:
        logger.error(f"Error in cleanup task: {str(e)}")


@shared_task
def generate_device_statistics():
    """
    Generate daily statistics for all devices.
    """
    try:
        devices = Device.objects.filter(is_active=True)
        yesterday = timezone.now() - timedelta(days=1)
        
        for device in devices:
            # Count readings from yesterday
            reading_count = device.readings.filter(
                timestamp__gte=yesterday,
                timestamp__lt=timezone.now()
            ).count()
            
            # This could be expanded to store daily statistics
            logger.info(f"Device {device.name}: {reading_count} readings yesterday")
            
    except Exception as e:
        logger.error(f"Error generating device statistics: {str(e)}")
