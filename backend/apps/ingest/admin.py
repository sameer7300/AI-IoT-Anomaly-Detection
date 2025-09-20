"""
Admin configuration for ingest app.
"""

from django.contrib import admin
from .models import Device, SensorReading, DataWindow


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ['name', 'device_type', 'owner', 'is_active', 'last_seen', 'created_at']
    list_filter = ['device_type', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'location', 'owner__username']
    readonly_fields = ['id', 'api_key', 'created_at', 'updated_at', 'last_seen']
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'device_type', 'description', 'location', 'owner')
        }),
        ('Configuration', {
            'fields': ('sampling_rate', 'expected_range_min', 'expected_range_max')
        }),
        ('Status', {
            'fields': ('is_active', 'last_seen')
        }),
        ('Security', {
            'fields': ('api_key',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = ['device', 'metric_name', 'value', 'unit', 'timestamp', 'is_processed']
    list_filter = ['metric_name', 'is_processed', 'device__device_type', 'timestamp']
    search_fields = ['device__name', 'metric_name']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'timestamp'
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('device')


@admin.register(DataWindow)
class DataWindowAdmin(admin.ModelAdmin):
    list_display = ['device', 'metric_name', 'window_size', 'start_time', 'end_time', 'is_processed']
    list_filter = ['metric_name', 'is_processed', 'device__device_type', 'end_time']
    search_fields = ['device__name', 'metric_name']
    readonly_fields = ['id', 'created_at']
    date_hierarchy = 'end_time'
    
    def get_queryset(self, request):
        """Optimize queryset with select_related."""
        return super().get_queryset(request).select_related('device')
