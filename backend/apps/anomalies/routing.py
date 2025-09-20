"""
WebSocket routing for anomaly detection.
"""

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/anomalies/$', consumers.AnomalyConsumer.as_asgi()),
    re_path(r'ws/device-status/$', consumers.DeviceStatusConsumer.as_asgi()),
]
