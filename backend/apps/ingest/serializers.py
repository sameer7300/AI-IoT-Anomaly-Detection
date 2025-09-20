"""
Serializers for data ingestion API.
"""

from rest_framework import serializers
from .models import Device, SensorReading, DataWindow


class DeviceSerializer(serializers.ModelSerializer):
    """Serializer for Device model."""
    
    api_key = serializers.CharField(read_only=True)
    owner = serializers.StringRelatedField(read_only=True)
    last_seen = serializers.DateTimeField(read_only=True)
    
    class Meta:
        model = Device
        fields = [
            'id', 'name', 'device_type', 'description', 'location',
            'api_key', 'owner', 'is_active', 'created_at', 'updated_at',
            'last_seen', 'sampling_rate', 'expected_range_min', 'expected_range_max'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Create device with current user as owner."""
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class SensorReadingSerializer(serializers.ModelSerializer):
    """Serializer for SensorReading model."""
    
    device_id = serializers.UUIDField(write_only=True)
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = SensorReading
        fields = [
            'id', 'device_id', 'device_name', 'timestamp', 'metric_name',
            'value', 'unit', 'quality_score', 'is_processed', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'is_processed']
    
    def validate_device_id(self, value):
        """Validate that device exists and is active."""
        try:
            device = Device.objects.get(id=value, is_active=True)
            return value
        except Device.DoesNotExist:
            raise serializers.ValidationError("Device not found or inactive.")
    
    def validate_value(self, value):
        """Validate sensor value is within reasonable bounds."""
        if not isinstance(value, (int, float)):
            raise serializers.ValidationError("Value must be a number.")
        
        # Check for extreme values that might indicate sensor malfunction
        if abs(value) > 1e6:
            raise serializers.ValidationError("Value is outside reasonable bounds.")
        
        return value


class BulkSensorReadingSerializer(serializers.Serializer):
    """Serializer for bulk sensor reading ingestion."""
    
    device_id = serializers.UUIDField()
    readings = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        ),
        min_length=1,
        max_length=1000  # Limit bulk size
    )
    
    def validate_device_id(self, value):
        """Validate that device exists and is active."""
        try:
            device = Device.objects.get(id=value, is_active=True)
            return value
        except Device.DoesNotExist:
            raise serializers.ValidationError("Device not found or inactive.")
    
    def validate_readings(self, value):
        """Validate each reading in the bulk data."""
        required_fields = ['timestamp', 'metric_name', 'value']
        
        for i, reading in enumerate(value):
            # Check required fields
            for field in required_fields:
                if field not in reading:
                    raise serializers.ValidationError(
                        f"Reading {i}: Missing required field '{field}'"
                    )
            
            # Validate value is numeric
            try:
                float(reading['value'])
            except (ValueError, TypeError):
                raise serializers.ValidationError(
                    f"Reading {i}: Value must be numeric"
                )
        
        return value


class DataWindowSerializer(serializers.ModelSerializer):
    """Serializer for DataWindow model."""
    
    device_name = serializers.CharField(source='device.name', read_only=True)
    
    class Meta:
        model = DataWindow
        fields = [
            'id', 'device', 'device_name', 'metric_name', 'start_time',
            'end_time', 'window_size', 'mean_value', 'std_value',
            'min_value', 'max_value', 'features', 'is_processed', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class DeviceStatusSerializer(serializers.ModelSerializer):
    """Serializer for device status information."""
    
    total_readings = serializers.SerializerMethodField()
    recent_readings = serializers.SerializerMethodField()
    anomaly_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Device
        fields = [
            'id', 'name', 'device_type', 'is_active', 'last_seen',
            'total_readings', 'recent_readings', 'anomaly_count'
        ]
    
    def get_total_readings(self, obj):
        """Get total number of readings for this device."""
        return obj.readings.count()
    
    def get_recent_readings(self, obj):
        """Get number of readings in the last 24 hours."""
        from django.utils import timezone
        from datetime import timedelta
        
        yesterday = timezone.now() - timedelta(days=1)
        return obj.readings.filter(timestamp__gte=yesterday).count()
    
    def get_anomaly_count(self, obj):
        """Get number of anomalies detected for this device."""
        # This will be implemented when we create the anomalies app
        return 0
