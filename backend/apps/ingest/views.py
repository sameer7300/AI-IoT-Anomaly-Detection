"""
Views for data ingestion API.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db import transaction
from datetime import datetime, timedelta
import logging

from .models import Device, SensorReading, DataWindow
from .serializers import (
    DeviceSerializer, SensorReadingSerializer, BulkSensorReadingSerializer,
    DataWindowSerializer, DeviceStatusSerializer
)
from .authentication import DeviceAPIKeyAuthentication

logger = logging.getLogger('anomaly_detection')


class DeviceViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing IoT devices.
    """
    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['device_type', 'is_active']
    search_fields = ['name', 'description', 'location']
    ordering_fields = ['name', 'created_at', 'last_seen']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Return devices owned by the current user."""
        return Device.objects.filter(owner=self.request.user)
    
    @action(detail=True, methods=['post'])
    def regenerate_api_key(self, request, pk=None):
        """Regenerate API key for a device."""
        device = self.get_object()
        device.api_key = Device.generate_api_key()
        device.save(update_fields=['api_key'])
        
        serializer = self.get_serializer(device)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def status(self, request, pk=None):
        """Get device status and statistics."""
        device = self.get_object()
        serializer = DeviceStatusSerializer(device)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def recent_readings(self, request, pk=None):
        """Get recent readings for a device."""
        device = self.get_object()
        hours = int(request.query_params.get('hours', 24))
        
        since = timezone.now() - timedelta(hours=hours)
        readings = device.readings.filter(timestamp__gte=since)
        
        serializer = SensorReadingSerializer(readings, many=True)
        return Response(serializer.data)


class SensorReadingViewSet(viewsets.ModelViewSet):
    """
    ViewSet for sensor readings with bulk ingestion support.
    Supports both device API key authentication and user token authentication.
    """
    serializer_class = SensorReadingSerializer
    authentication_classes = [DeviceAPIKeyAuthentication, TokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['device', 'metric_name', 'is_processed']
    ordering_fields = ['timestamp', 'created_at']
    ordering = ['-timestamp']
    
    def get_queryset(self):
        """Return readings for devices owned by the current user."""
        if hasattr(self.request.user, 'device'):
            # Request from device API key
            return SensorReading.objects.filter(device=self.request.user.device)
        else:
            # Request from authenticated user
            return SensorReading.objects.filter(device__owner=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Create a single sensor reading."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Update device last_seen timestamp
        device_id = serializer.validated_data['device_id']
        Device.objects.filter(id=device_id).update(last_seen=timezone.now())
        
        # Save the reading
        reading = serializer.save()
        
        # Simple anomaly detection (synchronous)
        # Trigger ensemble anomaly detection (v1.1 feature)
        try:
            from apps.anomalies.tasks import detect_anomaly_with_ensemble
            # Run ensemble detection asynchronously
            detect_anomaly_with_ensemble.delay(reading.id)
        except Exception as e:
            # Celery/Redis not available, run synchronously as fallback
            logger.warning(f"Celery not available, skipping async ensemble detection: {e}")
            try:
                from apps.anomalies.tasks import detect_anomaly_with_ensemble
                # Run synchronously
                detect_anomaly_with_ensemble(reading.id)
            except Exception as sync_error:
                logger.error(f"Failed to run ensemble detection synchronously: {sync_error}")
        
        # Also run simple detector for immediate feedback (fallback)
        from apps.anomalies.simple_detector import simple_detector
        simple_anomalies = simple_detector.detect_anomalies(reading)
        
        if simple_anomalies:
            logger.info(f"Simple detector found {len(simple_anomalies)} anomalies for reading {reading.id}")
            
            # Send real-time updates for immediate feedback
            from apps.anomalies.consumers import send_anomaly_to_user
            for anomaly in simple_anomalies:
                # Send to WebSocket
                asyncio.create_task(send_anomaly_to_user(
                    request.user.id, 
                    {
                        'type': 'anomaly_detected',
                        'anomaly': {
                            'id': str(anomaly.id),
                            'device_name': anomaly.device.name,
                            'metric_name': anomaly.metric_name,
                            'severity': anomaly.severity,
                            'description': anomaly.description,
                            'detected_at': anomaly.detected_at.isoformat(),
                            'anomaly_score': float(anomaly.anomaly_score)
                        }
                    }
                ))
        
        logger.info(f"New reading ingested: {reading}")
        
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=False, methods=['post'])
    def bulk_ingest(self, request):
        """
        Bulk ingestion endpoint for multiple sensor readings.
        Expected format:
        {
            "device_id": "uuid",
            "readings": [
                {
                    "timestamp": "2023-01-01T12:00:00Z",
                    "metric_name": "temperature",
                    "value": "25.5",
                    "unit": "celsius"
                },
                ...
            ]
        }
        """
        serializer = BulkSensorReadingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        device_id = serializer.validated_data['device_id']
        readings_data = serializer.validated_data['readings']
        
        # Create readings in bulk
        readings_to_create = []
        for reading_data in readings_data:
            readings_to_create.append(SensorReading(
                device_id=device_id,
                timestamp=datetime.fromisoformat(reading_data['timestamp'].replace('Z', '+00:00')),
                metric_name=reading_data['metric_name'],
                value=float(reading_data['value']),
                unit=reading_data.get('unit', ''),
                quality_score=float(reading_data.get('quality_score', 1.0))
            ))
        
        with transaction.atomic():
            # Bulk create readings
            created_readings = SensorReading.objects.bulk_create(readings_to_create)
            
            # Update device last_seen timestamp
            Device.objects.filter(id=device_id).update(last_seen=timezone.now())
        
        # Trigger async processing for the latest readings
        try:
            from .tasks import process_bulk_readings
            reading_ids = [r.id for r in created_readings if r.id]
            if reading_ids:
                process_bulk_readings.delay(reading_ids)
        except Exception as e:
            logger.warning(f"Celery not available for bulk processing: {e}")
        
        logger.info(f"Bulk ingested {len(created_readings)} readings for device {device_id}")
        
        return Response({
            'message': f'Successfully ingested {len(created_readings)} readings',
            'device_id': device_id,
            'readings_count': len(created_readings)
        }, status=status.HTTP_201_CREATED)


class DataWindowViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing data windows (read-only).
    """
    serializer_class = DataWindowSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['device', 'metric_name', 'is_processed']
    ordering_fields = ['start_time', 'end_time', 'created_at']
    ordering = ['-end_time']
    
    def get_queryset(self):
        """Return windows for devices owned by the current user."""
        return DataWindow.objects.filter(device__owner=self.request.user)
