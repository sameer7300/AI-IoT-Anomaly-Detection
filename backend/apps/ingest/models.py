"""
Models for IoT device data ingestion and storage.
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class Device(models.Model):
    """
    Represents an IoT device that sends sensor data.
    """
    DEVICE_TYPES = [
        ('temperature', 'Temperature Sensor'),
        ('vibration', 'Vibration Sensor'),
        ('pressure', 'Pressure Sensor'),
        ('humidity', 'Humidity Sensor'),
        ('accelerometer', 'Accelerometer'),
        ('gyroscope', 'Gyroscope'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    api_key = models.CharField(max_length=64, unique=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    
    # Configuration
    sampling_rate = models.FloatField(default=1.0, help_text="Expected sampling rate in Hz")
    expected_range_min = models.FloatField(null=True, blank=True, help_text="Expected minimum value")
    expected_range_max = models.FloatField(null=True, blank=True, help_text="Expected maximum value")
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.device_type})"
    
    def save(self, *args, **kwargs):
        if not self.api_key:
            self.api_key = self.generate_api_key()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_api_key():
        """Generate a unique API key for the device."""
        import secrets
        return secrets.token_urlsafe(48)
    
    def update_last_seen(self):
        """Update the last seen timestamp."""
        self.last_seen = timezone.now()
        self.save(update_fields=['last_seen'])


class SensorReading(models.Model):
    """
    Individual sensor reading from a device.
    Optimized for time-series data storage and querying.
    """
    id = models.BigAutoField(primary_key=True)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='readings')
    timestamp = models.DateTimeField(db_index=True)
    metric_name = models.CharField(max_length=50, db_index=True)
    value = models.FloatField()
    unit = models.CharField(max_length=20, blank=True)
    
    # Additional metadata
    quality_score = models.FloatField(default=1.0, help_text="Data quality score (0-1)")
    is_processed = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', 'timestamp']),
            models.Index(fields=['device', 'metric_name', 'timestamp']),
            models.Index(fields=['timestamp', 'is_processed']),
        ]
    
    def __str__(self):
        return f"{self.device.name} - {self.metric_name}: {self.value} at {self.timestamp}"


class DataWindow(models.Model):
    """
    Represents a sliding window of sensor data used for ML model input.
    Pre-computed windows for efficient anomaly detection.
    """
    id = models.BigAutoField(primary_key=True)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='windows')
    metric_name = models.CharField(max_length=50)
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField(db_index=True)
    window_size = models.IntegerField()
    
    # Aggregated statistics
    mean_value = models.FloatField()
    std_value = models.FloatField()
    min_value = models.FloatField()
    max_value = models.FloatField()
    
    # ML features (JSON field for flexibility)
    features = models.JSONField(default=dict, help_text="Extracted features for ML models")
    
    # Processing status
    is_processed = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-end_time']
        indexes = [
            models.Index(fields=['device', 'metric_name', 'end_time']),
            models.Index(fields=['end_time', 'is_processed']),
        ]
    
    def __str__(self):
        return f"Window {self.device.name} - {self.metric_name} ({self.start_time} to {self.end_time})"
