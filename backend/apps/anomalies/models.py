"""
Models for anomaly detection and alerting.
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from apps.ingest.models import Device, SensorReading, DataWindow
import uuid


class AnomalyDetectionModel(models.Model):
    """
    Represents a trained ML model for anomaly detection.
    """
    MODEL_TYPES = [
        ('autoencoder', 'Autoencoder'),
        ('lstm', 'LSTM'),
        ('transformer', 'Transformer'),
        ('isolation_forest', 'Isolation Forest'),
        ('ensemble', 'Ensemble'),
    ]
    
    STATUS_CHOICES = [
        ('training', 'Training'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('deprecated', 'Deprecated'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=20, choices=MODEL_TYPES)
    device_type = models.CharField(max_length=20, help_text="Device type this model is trained for")
    metric_name = models.CharField(max_length=50, help_text="Metric this model analyzes")
    
    # Model metadata
    version = models.CharField(max_length=20, default='1.0.0')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='training')
    file_path = models.CharField(max_length=500, help_text="Path to the saved model file")
    
    # Training configuration
    window_size = models.IntegerField(default=50)
    threshold = models.FloatField(default=0.7, help_text="Anomaly detection threshold")
    hyperparameters = models.JSONField(default=dict, help_text="Model hyperparameters")
    
    # Performance metrics
    training_accuracy = models.FloatField(null=True, blank=True)
    validation_accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)
    
    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ml_models')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_used = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['device_type', 'metric_name', 'version']
    
    def __str__(self):
        return f"{self.name} ({self.model_type}) - {self.device_type}/{self.metric_name}"
    
    def update_last_used(self):
        """Update the last used timestamp."""
        self.last_used = timezone.now()
        self.save(update_fields=['last_used'])


class Anomaly(models.Model):
    """
    Represents a detected anomaly in sensor data.
    """
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('new', 'New'),
        ('acknowledged', 'Acknowledged'),
        ('investigating', 'Investigating'),
        ('resolved', 'Resolved'),
        ('false_positive', 'False Positive'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='anomalies')
    data_window = models.ForeignKey(DataWindow, on_delete=models.CASCADE, related_name='anomalies')
    model = models.ForeignKey(AnomalyDetectionModel, on_delete=models.CASCADE, related_name='detected_anomalies')
    
    # Anomaly details
    metric_name = models.CharField(max_length=50, db_index=True)
    anomaly_score = models.FloatField(help_text="Anomaly score from the ML model")
    threshold = models.FloatField(help_text="Threshold used for detection")
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, db_index=True)
    
    # v1.1 Enhanced Intelligence & Analytics fields
    confidence = models.FloatField(default=0.0, help_text="Detection confidence score (0.0-1.0)")
    model_type = models.CharField(max_length=20, default='statistical', help_text="Type of model used: statistical, autoencoder, lstm, ensemble")
    individual_scores = models.JSONField(default=dict, help_text="Individual model scores for ensemble detection")
    detection_method = models.CharField(max_length=50, default='threshold', help_text="Method used for detection")
    
    # Time information
    detected_at = models.DateTimeField(auto_now_add=True, db_index=True)
    start_time = models.DateTimeField(help_text="Start time of the anomalous window")
    end_time = models.DateTimeField(help_text="End time of the anomalous window")
    
    # Status and handling
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='new', db_index=True)
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_anomalies')
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Additional data
    description = models.TextField(blank=True, help_text="Auto-generated or manual description")
    notes = models.TextField(blank=True, help_text="User notes and comments")
    raw_data = models.JSONField(default=dict, help_text="Raw sensor data that triggered the anomaly")
    
    class Meta:
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['device', 'detected_at']),
            models.Index(fields=['severity', 'status', 'detected_at']),
            models.Index(fields=['metric_name', 'detected_at']),
        ]
    
    def __str__(self):
        return f"Anomaly {self.device.name} - {self.metric_name} ({self.severity}) at {self.detected_at}"
    
    def acknowledge(self, user):
        """Mark anomaly as acknowledged by a user."""
        self.status = 'acknowledged'
        self.acknowledged_by = user
        self.acknowledged_at = timezone.now()
        self.save(update_fields=['status', 'acknowledged_by', 'acknowledged_at'])
    
    def resolve(self):
        """Mark anomaly as resolved."""
        self.status = 'resolved'
        self.resolved_at = timezone.now()
        self.save(update_fields=['status', 'resolved_at'])
    
    def mark_false_positive(self):
        """Mark anomaly as false positive."""
        self.status = 'false_positive'
        self.save(update_fields=['status'])


class Alert(models.Model):
    """
    Represents an alert sent to users about anomalies.
    """
    CHANNEL_CHOICES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('webhook', 'Webhook'),
        ('websocket', 'WebSocket'),
        ('push', 'Push Notification'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('delivered', 'Delivered'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    anomaly = models.ForeignKey(Anomaly, on_delete=models.CASCADE, related_name='alerts')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_alerts')
    
    # Alert details
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    
    # Status tracking
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    metadata = models.JSONField(default=dict, help_text="Channel-specific metadata")
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'status', 'created_at']),
            models.Index(fields=['channel', 'status']),
        ]
    
    def __str__(self):
        return f"Alert to {self.recipient.username} via {self.channel} - {self.subject}"
    
    def mark_sent(self):
        """Mark alert as sent."""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save(update_fields=['status', 'sent_at'])
    
    def mark_delivered(self):
        """Mark alert as delivered."""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])
    
    def mark_failed(self, error_message):
        """Mark alert as failed with error message."""
        self.status = 'failed'
        self.error_message = error_message
        self.save(update_fields=['status', 'error_message'])


class AlertRule(models.Model):
    """
    Defines rules for when and how to send alerts.
    """
    CONDITION_CHOICES = [
        ('severity_gte', 'Severity Greater Than or Equal'),
        ('score_gte', 'Score Greater Than or Equal'),
        ('device_type', 'Device Type Equals'),
        ('metric_name', 'Metric Name Equals'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Rule conditions
    condition_type = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    condition_value = models.CharField(max_length=100)
    
    # Alert configuration
    channels = models.JSONField(default=list, help_text="List of channels to send alerts")
    recipients = models.ManyToManyField(User, related_name='alert_rules')
    
    # Status
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_alert_rules')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Rate limiting
    cooldown_minutes = models.IntegerField(default=60, help_text="Minimum minutes between alerts")
    last_triggered = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Alert Rule: {self.name}"
    
    def should_trigger(self, anomaly):
        """Check if this rule should trigger for the given anomaly."""
        if not self.is_active:
            return False
        
        # Check cooldown
        if self.last_triggered:
            cooldown_delta = timezone.now() - self.last_triggered
            if cooldown_delta.total_seconds() < (self.cooldown_minutes * 60):
                return False
        
        # Check conditions
        if self.condition_type == 'severity_gte':
            severity_order = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
            return severity_order.get(anomaly.severity, 0) >= severity_order.get(self.condition_value, 0)
        elif self.condition_type == 'score_gte':
            return anomaly.anomaly_score >= float(self.condition_value)
        elif self.condition_type == 'device_type':
            return anomaly.device.device_type == self.condition_value
        elif self.condition_type == 'metric_name':
            return anomaly.metric_name == self.condition_value
        
        return False
    
    def trigger(self, anomaly):
        """Trigger this alert rule for the given anomaly."""
        self.last_triggered = timezone.now()
        self.save(update_fields=['last_triggered'])
        
        # Create alerts for all recipients
        for recipient in self.recipients.all():
            for channel in self.channels:
                Alert.objects.create(
                    anomaly=anomaly,
                    recipient=recipient,
                    channel=channel,
                    subject=f"Anomaly Alert: {anomaly.device.name}",
                    message=self.generate_alert_message(anomaly)
                )
    
    def generate_alert_message(self, anomaly):
        """Generate alert message for the anomaly."""
        return f"""
        Anomaly detected on device: {anomaly.device.name}
        Metric: {anomaly.metric_name}
        Severity: {anomaly.severity.upper()}
        Score: {anomaly.anomaly_score:.3f}
        Time: {anomaly.start_time} - {anomaly.end_time}
        Location: {anomaly.device.location or 'Unknown'}
        
        Please investigate this anomaly promptly.
        """
