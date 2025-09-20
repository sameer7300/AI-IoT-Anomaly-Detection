"""
Views for anomaly detection and alerting.
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from .tasks import train_ensemble_models_task
from .ensemble_detector import ensemble_detector
import logging

from .models import AnomalyDetectionModel, Anomaly, Alert, AlertRule
from .serializers import (
    AnomalyDetectionModelSerializer, AnomalySerializer, AnomalyCreateSerializer,
    AnomalyUpdateSerializer, AlertSerializer, AlertRuleSerializer,
    AnomalyStatsSerializer, DeviceAnomalyStatsSerializer, ModelPerformanceSerializer,
    RealTimeAnomalySerializer, AnomalyFeedbackSerializer, BulkAnomalyActionSerializer
)
from .tasks import process_anomaly_feedback, process_anomaly_alerts

logger = logging.getLogger('anomaly_detection')


class AnomalyDetectionModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing ML models.
    """
    serializer_class = AnomalyDetectionModelSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['model_type', 'device_type', 'status']
    search_fields = ['name', 'device_type', 'metric_name']
    ordering_fields = ['created_at', 'last_used', 'name']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Return models created by the current user."""
        return AnomalyDetectionModel.objects.filter(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a model."""
        model = self.get_object()
        model.status = 'active'
        model.save(update_fields=['status'])
        
        serializer = self.get_serializer(model)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a model."""
        model = self.get_object()
        model.status = 'inactive'
        model.save(update_fields=['status'])
        
        serializer = self.get_serializer(model)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def performance(self, request, pk=None):
        """Get model performance metrics."""
        model = self.get_object()
        
        # Get anomalies detected by this model
        anomalies = model.detected_anomalies.all()
        
        # Calculate performance metrics
        total_predictions = anomalies.count()
        false_positives = anomalies.filter(status='false_positive').count()
        false_positive_rate = false_positives / total_predictions if total_predictions > 0 else 0
        
        avg_anomaly_score = anomalies.aggregate(
            avg_score=Avg('anomaly_score')
        )['avg_score'] or 0
        
        # Daily stats for the last 30 days
        thirty_days_ago = timezone.now() - timedelta(days=30)
        daily_stats = []
        
        for i in range(30):
            day = thirty_days_ago + timedelta(days=i)
            day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_anomalies = anomalies.filter(
                detected_at__gte=day_start,
                detected_at__lt=day_end
            )
            
            daily_stats.append({
                'date': day.date().isoformat(),
                'anomalies_detected': day_anomalies.count(),
                'false_positives': day_anomalies.filter(status='false_positive').count(),
                'avg_score': day_anomalies.aggregate(avg=Avg('anomaly_score'))['avg'] or 0
            })
        
        performance_data = {
            'model_id': model.id,
            'model_name': model.name,
            'total_predictions': total_predictions,
            'anomalies_detected': total_predictions,
            'false_positive_rate': false_positive_rate,
            'avg_anomaly_score': avg_anomaly_score,
            'last_used': model.last_used,
            'daily_stats': daily_stats
        }
        
        serializer = ModelPerformanceSerializer(performance_data)
        return Response(serializer.data)


class AnomalyViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing anomalies.
    """
    serializer_class = AnomalySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['severity', 'status', 'device', 'metric_name']
    search_fields = ['device__name', 'metric_name', 'description']
    ordering_fields = ['detected_at', 'anomaly_score', 'severity']
    ordering = ['-detected_at']
    
    def get_queryset(self):
        """Return anomalies for devices owned by the current user."""
        return Anomaly.objects.filter(device__owner=self.request.user)
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action in ['update', 'partial_update']:
            return AnomalyUpdateSerializer
        elif self.action == 'create':
            return AnomalyCreateSerializer
        return AnomalySerializer
    
    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        """Acknowledge an anomaly."""
        anomaly = self.get_object()
        anomaly.acknowledge(request.user)
        
        serializer = self.get_serializer(anomaly)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve an anomaly."""
        anomaly = self.get_object()
        anomaly.resolve()
        
        serializer = self.get_serializer(anomaly)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_false_positive(self, request, pk=None):
        """Mark anomaly as false positive."""
        anomaly = self.get_object()
        anomaly.mark_false_positive()
        
        serializer = self.get_serializer(anomaly)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get anomaly statistics."""
        try:
            from .simple_detector import detector
            
            # Get statistics from our simple detector
            stats = detector.get_recent_statistics()
            
            # Add device count
            from apps.ingest.models import Device
            device_count = Device.objects.filter(owner=self.request.user).count()
            stats['devices_with_anomalies'] = device_count
            
            return Response(stats)
            
        except Exception as e:
            # Fallback to basic counts if detector fails
            queryset = self.get_queryset()
        total_anomalies = queryset.count()
        new_anomalies = queryset.filter(status='new').count()
        acknowledged_anomalies = queryset.filter(status='acknowledged').count()
        resolved_anomalies = queryset.filter(status='resolved').count()
        false_positives = queryset.filter(status='false_positive').count()
        
        # Severity breakdown
        severity_breakdown = dict(
            queryset.values('severity').annotate(count=Count('id')).values_list('severity', 'count')
        )
        
        # Device breakdown
        device_breakdown = dict(
            queryset.values('device__name').annotate(count=Count('id')).values_list('device__name', 'count')
        )
        
        # Recent anomalies (last 10)
        recent_anomalies = queryset.order_by('-detected_at')[:10]
        
        # Anomaly rate in last 24 hours
        yesterday = timezone.now() - timedelta(days=1)
        anomalies_24h = queryset.filter(detected_at__gte=yesterday).count()
        total_readings_24h = 1440  # Assuming 1 reading per minute (simplified)
        anomaly_rate_24h = anomalies_24h / total_readings_24h if total_readings_24h > 0 else 0
        
        # Average resolution time
        resolved_anomalies_with_time = queryset.filter(
            status='resolved',
            resolved_at__isnull=False
        )
        
        avg_resolution_time = 0
        if resolved_anomalies_with_time.exists():
            resolution_times = []
            for anomaly in resolved_anomalies_with_time:
                if anomaly.acknowledged_at:
                    time_diff = (anomaly.resolved_at - anomaly.acknowledged_at).total_seconds() / 3600
                else:
                    time_diff = (anomaly.resolved_at - anomaly.detected_at).total_seconds() / 3600
                resolution_times.append(time_diff)
            
            avg_resolution_time = sum(resolution_times) / len(resolution_times)
        
        stats_data = {
            'total_anomalies': total_anomalies,
            'new_anomalies': new_anomalies,
            'acknowledged_anomalies': acknowledged_anomalies,
            'resolved_anomalies': resolved_anomalies,
            'false_positives': false_positives,
            'severity_breakdown': severity_breakdown,
            'device_breakdown': device_breakdown,
            'recent_anomalies': recent_anomalies,
            'anomaly_rate_24h': anomaly_rate_24h,
            'avg_resolution_time': avg_resolution_time
        }
        
        serializer = AnomalyStatsSerializer(stats_data)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_actions(self, request):
        """
        Perform bulk actions on anomalies.
        """
        serializer = BulkAnomalyActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        anomaly_ids = serializer.validated_data['anomaly_ids']
        action_type = serializer.validated_data['action']
        
        anomalies = Anomaly.objects.filter(id__in=anomaly_ids)
        
        if action_type == 'acknowledge':
            anomalies.update(status='acknowledged')
        elif action_type == 'resolve':
            anomalies.update(status='resolved', resolved_at=timezone.now())
        elif action_type == 'mark_false_positive':
            anomalies.update(is_false_positive=True)
        
        return Response({
            'message': f'{action_type} applied to {anomalies.count()} anomalies'
        })

    @action(detail=False, methods=['post'])
    def train_ensemble_models(self, request):
        """
        Train ensemble models for v1.1 (API endpoint).
        """
        device_id = request.data.get('device_id')
        hours = request.data.get('hours', 48)
        
        try:
            # Try to start async training task (requires Celery/Redis)
            task = train_ensemble_models_task.delay(device_id=device_id, hours=hours)
            
            return Response({
                'message': 'Ensemble model training started (async)',
                'task_id': task.id,
                'device_id': device_id,
                'training_hours': hours,
                'mode': 'async'
            })
            
        except Exception as e:
            # Fallback to synchronous training if Celery is not available
            logger.warning(f"Celery not available, running training synchronously: {e}")
            
            try:
                # Import the actual training function
                from .tasks import train_ensemble_models_task
                
                # Run training synchronously
                result = train_ensemble_models_task(device_id=device_id, hours=hours)
                
                return Response({
                    'message': 'Ensemble model training completed (sync)',
                    'result': result,
                    'device_id': device_id,
                    'training_hours': hours,
                    'mode': 'sync'
                })
                
            except Exception as sync_error:
                logger.error(f"Synchronous training also failed: {sync_error}")
                
                return Response({
                    'error': 'Training failed',
                    'message': 'Both async and sync training failed. Please check Celery/Redis setup or run training manually.',
                    'details': str(sync_error),
                    'device_id': device_id,
                    'training_hours': hours
                }, status=500)

    @action(detail=False, methods=['get'])
    def ensemble_status(self, request):
        """
        Get status of ensemble models for all devices.
        """
        from apps.ingest.models import Device
        
        devices = Device.objects.filter(is_active=True)
        device_status = []
        
        for device in devices:
            device_models = ensemble_detector._get_device_models(str(device.id))
            
            device_status.append({
                'device_id': str(device.id),
                'device_name': device.name,
                'models_trained': device_models.get('trained', False),
                'last_reading_count': device.readings.count(),
                'recent_readings': device.readings.filter(
                    timestamp__gte=timezone.now() - timedelta(hours=24)
                ).count()
            })
        
        return Response({
            'ensemble_detector_status': 'active',
            'devices': device_status,
            'total_devices': len(device_status),
            'trained_devices': len([d for d in device_status if d['models_trained']])
        })

    @action(detail=False, methods=['post'])
    def bulk_action(self, request):
        """Perform bulk actions on anomalies."""
        serializer = BulkAnomalyActionSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        anomaly_ids = serializer.validated_data['anomaly_ids']
        action_type = serializer.validated_data['action']
        notes = serializer.validated_data.get('notes', '')
        
        # Get anomalies
        anomalies = self.get_queryset().filter(id__in=anomaly_ids)
        
        # Perform action
        updated_count = 0
        for anomaly in anomalies:
            if action_type == 'acknowledge' and anomaly.status == 'new':
                anomaly.acknowledge(request.user)
                updated_count += 1
            elif action_type == 'resolve':
                anomaly.resolve()
                updated_count += 1
            elif action_type == 'mark_false_positive':
                anomaly.mark_false_positive()
                updated_count += 1
            
            # Add notes if provided
            if notes:
                anomaly.notes = f"{anomaly.notes}\n{notes}" if anomaly.notes else notes
                anomaly.save(update_fields=['notes'])
        
        return Response({
            'message': f'Successfully performed {action_type} on {updated_count} anomalies',
            'updated_count': updated_count
        })
    
    @action(detail=True, methods=['post'])
    def feedback(self, request, pk=None):
        """Submit feedback for an anomaly."""
        anomaly = self.get_object()
        
        serializer = AnomalyFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        feedback_data = serializer.validated_data
        feedback_data['anomaly_id'] = anomaly.id
        feedback_data['user_id'] = request.user.id
        
        # Process feedback asynchronously
        process_anomaly_feedback.delay(feedback_data)
        
        return Response({'message': 'Feedback submitted successfully'})


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing alerts (read-only).
    """
    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'channel', 'anomaly__severity']
    ordering_fields = ['created_at', 'sent_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Return alerts for the current user."""
        return Alert.objects.filter(recipient=self.request.user)
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark alert as read (delivered)."""
        alert = self.get_object()
        if alert.status == 'sent':
            alert.mark_delivered()
        
        serializer = self.get_serializer(alert)
        return Response(serializer.data)


class AlertRuleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing alert rules.
    """
    serializer_class = AlertRuleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['is_active', 'condition_type']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name', 'last_triggered']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Return alert rules created by the current user."""
        return AlertRule.objects.filter(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def test(self, request, pk=None):
        """Test an alert rule with sample data."""
        rule = self.get_object()
        
        # Create a mock anomaly for testing
        from apps.ingest.models import Device
        user_devices = Device.objects.filter(owner=request.user)
        
        if not user_devices.exists():
            return Response(
                {'error': 'No devices available for testing'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Use the first device for testing
        test_device = user_devices.first()
        
        # Create mock anomaly data
        mock_anomaly_data = {
            'device': test_device,
            'severity': 'high',
            'anomaly_score': 0.9,
            'metric_name': 'temperature'
        }
        
        # Create a temporary anomaly object (don't save to DB)
        from .models import Anomaly
        mock_anomaly = Anomaly(**mock_anomaly_data)
        
        # Test if rule would trigger
        would_trigger = rule.should_trigger(mock_anomaly)
        
        return Response({
            'would_trigger': would_trigger,
            'rule_name': rule.name,
            'condition': f"{rule.condition_type}: {rule.condition_value}",
            'test_data': mock_anomaly_data,
            'message': 'Alert rule would trigger' if would_trigger else 'Alert rule would not trigger'
        })
    
    @action(detail=False, methods=['get'])
    def recent_triggers(self, request):
        """Get recently triggered alert rules."""
        queryset = self.get_queryset().filter(
            last_triggered__isnull=False
        ).order_by('-last_triggered')[:10]
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
