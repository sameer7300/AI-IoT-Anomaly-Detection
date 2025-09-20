"""
Serializers for anomaly detection and alerting.
"""

from rest_framework import serializers
from django.contrib.auth.models import User
from .models import AnomalyDetectionModel, Anomaly, Alert, AlertRule


class AnomalyDetectionModelSerializer(serializers.ModelSerializer):
    """Serializer for ML models."""
    
    created_by = serializers.StringRelatedField(read_only=True)
    
    class Meta:
        model = AnomalyDetectionModel
        fields = [
            'id', 'name', 'model_type', 'device_type', 'metric_name',
            'version', 'status', 'file_path', 'window_size', 'threshold',
            'hyperparameters', 'training_accuracy', 'validation_accuracy',
            'precision', 'recall', 'f1_score', 'created_by', 'created_at',
            'updated_at', 'last_used'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_used']
    
    def create(self, validated_data):
        """Create model with current user as creator."""
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class AnomalySerializer(serializers.ModelSerializer):
    """Serializer for anomalies."""
    
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_type = serializers.CharField(source='device.device_type', read_only=True)
    model_name = serializers.CharField(source='model.name', read_only=True)
    acknowledged_by_name = serializers.CharField(source='acknowledged_by.username', read_only=True)
    
    class Meta:
        model = Anomaly
        fields = [
            'id', 'device', 'device_name', 'device_type', 'data_window',
            'model', 'model_name', 'metric_name', 'anomaly_score', 'threshold',
            'severity', 'detected_at', 'start_time', 'end_time', 'status',
            'acknowledged_by', 'acknowledged_by_name', 'acknowledged_at',
            'resolved_at', 'description', 'notes', 'raw_data',
            # v1.1 Enhanced Intelligence & Analytics fields
            'confidence', 'model_type', 'individual_scores', 'detection_method'
        ]
        read_only_fields = [
            'id', 'detected_at', 'device_name', 'device_type', 'model_name',
            'acknowledged_by_name'
        ]


class AnomalyCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating anomalies (used internally)."""
    
    class Meta:
        model = Anomaly
        fields = [
            'device', 'data_window', 'model', 'metric_name', 'anomaly_score',
            'threshold', 'severity', 'start_time', 'end_time', 'description',
            'raw_data'
        ]


class AnomalyUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating anomaly status."""
    
    class Meta:
        model = Anomaly
        fields = ['status', 'notes']
    
    def update(self, instance, validated_data):
        """Update anomaly with proper status handling."""
        status = validated_data.get('status')
        
        if status == 'acknowledged' and instance.status == 'new':
            instance.acknowledge(self.context['request'].user)
        elif status == 'resolved':
            instance.resolve()
        elif status == 'false_positive':
            instance.mark_false_positive()
        
        # Update notes
        if 'notes' in validated_data:
            instance.notes = validated_data['notes']
            instance.save(update_fields=['notes'])
        
        return instance


class AlertSerializer(serializers.ModelSerializer):
    """Serializer for alerts."""
    
    anomaly_device = serializers.CharField(source='anomaly.device.name', read_only=True)
    anomaly_severity = serializers.CharField(source='anomaly.severity', read_only=True)
    recipient_name = serializers.CharField(source='recipient.username', read_only=True)
    
    class Meta:
        model = Alert
        fields = [
            'id', 'anomaly', 'anomaly_device', 'anomaly_severity',
            'recipient', 'recipient_name', 'channel', 'subject', 'message',
            'status', 'created_at', 'sent_at', 'delivered_at', 'metadata',
            'error_message'
        ]
        read_only_fields = [
            'id', 'created_at', 'sent_at', 'delivered_at', 'anomaly_device',
            'anomaly_severity', 'recipient_name'
        ]


class AlertRuleSerializer(serializers.ModelSerializer):
    """Serializer for alert rules."""
    
    created_by = serializers.StringRelatedField(read_only=True)
    recipients_count = serializers.SerializerMethodField()
    
    class Meta:
        model = AlertRule
        fields = [
            'id', 'name', 'description', 'condition_type', 'condition_value',
            'channels', 'recipients', 'recipients_count', 'is_active',
            'created_by', 'created_at', 'updated_at', 'cooldown_minutes',
            'last_triggered'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_triggered']
    
    def get_recipients_count(self, obj):
        """Get number of recipients for this rule."""
        return obj.recipients.count()
    
    def create(self, validated_data):
        """Create alert rule with current user as creator."""
        recipients_data = validated_data.pop('recipients', [])
        validated_data['created_by'] = self.context['request'].user
        
        alert_rule = super().create(validated_data)
        alert_rule.recipients.set(recipients_data)
        
        return alert_rule


class AnomalyStatsSerializer(serializers.Serializer):
    """Serializer for anomaly statistics."""
    
    total_anomalies = serializers.IntegerField()
    new_anomalies = serializers.IntegerField()
    acknowledged_anomalies = serializers.IntegerField()
    resolved_anomalies = serializers.IntegerField()
    false_positives = serializers.IntegerField()
    
    severity_breakdown = serializers.DictField()
    device_breakdown = serializers.DictField()
    recent_anomalies = AnomalySerializer(many=True)
    
    anomaly_rate_24h = serializers.FloatField()
    avg_resolution_time = serializers.FloatField()


class DeviceAnomalyStatsSerializer(serializers.Serializer):
    """Serializer for device-specific anomaly statistics."""
    
    device_id = serializers.UUIDField()
    device_name = serializers.CharField()
    total_anomalies = serializers.IntegerField()
    recent_anomalies = serializers.IntegerField()
    last_anomaly = serializers.DateTimeField(allow_null=True)
    anomaly_rate = serializers.FloatField()
    avg_anomaly_score = serializers.FloatField()


class ModelPerformanceSerializer(serializers.Serializer):
    """Serializer for model performance metrics."""
    
    model_id = serializers.UUIDField()
    model_name = serializers.CharField()
    total_predictions = serializers.IntegerField()
    anomalies_detected = serializers.IntegerField()
    false_positive_rate = serializers.FloatField()
    avg_anomaly_score = serializers.FloatField()
    last_used = serializers.DateTimeField(allow_null=True)
    
    # Performance over time
    daily_stats = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=True
    )


class RealTimeAnomalySerializer(serializers.Serializer):
    """Serializer for real-time anomaly detection results."""
    
    device_id = serializers.UUIDField()
    device_name = serializers.CharField()
    metric_name = serializers.CharField()
    timestamp = serializers.DateTimeField()
    value = serializers.FloatField()
    
    is_anomaly = serializers.BooleanField()
    anomaly_score = serializers.FloatField()
    threshold = serializers.FloatField()
    confidence = serializers.FloatField()
    severity = serializers.CharField()
    
    model_used = serializers.CharField()
    
    # Additional context
    window_data = serializers.ListField(
        child=serializers.FloatField(),
        allow_empty=True,
        required=False
    )


class AnomalyFeedbackSerializer(serializers.Serializer):
    """Serializer for anomaly feedback (for model improvement)."""
    
    anomaly_id = serializers.UUIDField()
    feedback_type = serializers.ChoiceField(
        choices=[
            ('correct', 'Correct Detection'),
            ('false_positive', 'False Positive'),
            ('missed', 'Missed Anomaly'),
            ('severity_wrong', 'Wrong Severity')
        ]
    )
    comments = serializers.CharField(max_length=500, required=False, allow_blank=True)
    user_severity = serializers.ChoiceField(
        choices=Anomaly.SEVERITY_CHOICES,
        required=False,
        allow_null=True
    )
    
    def validate_anomaly_id(self, value):
        """Validate that anomaly exists."""
        try:
            Anomaly.objects.get(id=value)
            return value
        except Anomaly.DoesNotExist:
            raise serializers.ValidationError("Anomaly not found.")


class BulkAnomalyActionSerializer(serializers.Serializer):
    """Serializer for bulk actions on anomalies."""
    
    anomaly_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1,
        max_length=100
    )
    action = serializers.ChoiceField(
        choices=[
            ('acknowledge', 'Acknowledge'),
            ('resolve', 'Resolve'),
            ('mark_false_positive', 'Mark as False Positive')
        ]
    )
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    
    def validate_anomaly_ids(self, value):
        """Validate that all anomalies exist and are accessible."""
        user = self.context['request'].user
        
        # Check if all anomalies exist and belong to user's devices
        existing_anomalies = Anomaly.objects.filter(
            id__in=value,
            device__owner=user
        ).values_list('id', flat=True)
        
        if len(existing_anomalies) != len(value):
            missing_ids = set(value) - set(existing_anomalies)
            raise serializers.ValidationError(
                f"Anomalies not found or not accessible: {list(missing_ids)}"
            )
        
        return value
