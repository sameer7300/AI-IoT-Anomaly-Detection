"""
URL configuration for ingest app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'devices', views.DeviceViewSet, basename='device')
router.register(r'readings', views.SensorReadingViewSet, basename='reading')
router.register(r'windows', views.DataWindowViewSet, basename='window')

urlpatterns = [
    path('', include(router.urls)),
]
