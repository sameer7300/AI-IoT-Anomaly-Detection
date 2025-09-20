"""
Admin configuration for anomalies app.
"""

from django.contrib import admin
from .models import AnomalyDetectionModel, Anomaly, Alert, AlertRule


@admin.register(AnomalyDetectionModel)
class AnomalyDetectionModelAdmin(admin.ModelAdmin):
    list_display = ['name', 'model_type', 'device_type', 'metric_name', 'status', 'created_at']
    list_filter = ['model_type', 'device_type', 'status', 'created_at']
    search_fields = ['name', 'device_type', 'metric_name']
    readonly_fields = ['id', 'created_at', 'updated_at', 'last_used']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'model_type', 'device_type', 'metric_name', 'version')
        }),
        ('Configuration', {
            'fields': ('status', 'file_path', 'window_size', 'threshold', 'hyperparameters')
        }),
        ('Performance Metrics', {
            'fields': ('training_accuracy', 'validation_accuracy', 'precision', 'recall', 'f1_score'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'last_used'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Anomaly)
class AnomalyAdmin(admin.ModelAdmin):
    list_display = ['device', 'metric_name', 'severity', 'status', 'anomaly_score', 'detected_at']
    list_filter = ['severity', 'status', 'metric_name', 'detected_at', 'device__device_type']
    search_fields = ['device__name', 'metric_name', 'description']
    readonly_fields = ['id', 'detected_at', 'anomaly_score', 'threshold']
    date_hierarchy = 'detected_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'device', 'data_window', 'model', 'metric_name')
        }),
        ('Detection Details', {
            'fields': ('anomaly_score', 'threshold', 'severity', 'detected_at', 'start_time', 'end_time')
        }),
        ('Status', {
            'fields': ('status', 'acknowledged_by', 'acknowledged_at', 'resolved_at')
        }),
        ('Additional Information', {
            'fields': ('description', 'notes', 'raw_data'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('device', 'model', 'acknowledged_by')


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'channel', 'subject', 'status', 'created_at', 'sent_at']
    list_filter = ['channel', 'status', 'created_at', 'anomaly__severity']
    search_fields = ['recipient__username', 'subject', 'message']
    readonly_fields = ['id', 'created_at', 'sent_at', 'delivered_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'anomaly', 'recipient', 'channel')
        }),
        ('Content', {
            'fields': ('subject', 'message')
        }),
        ('Status', {
            'fields': ('status', 'created_at', 'sent_at', 'delivered_at', 'error_message')
        }),
        ('Metadata', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('anomaly', 'recipient')


@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'condition_type', 'condition_value', 'is_active', 'last_triggered']
    list_filter = ['condition_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at', 'last_triggered']
    filter_horizontal = ['recipients']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'description', 'is_active')
        }),
        ('Conditions', {
            'fields': ('condition_type', 'condition_value')
        }),
        ('Alert Configuration', {
            'fields': ('channels', 'recipients', 'cooldown_minutes')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'last_triggered'),
            'classes': ('collapse',)
        }),
    )
