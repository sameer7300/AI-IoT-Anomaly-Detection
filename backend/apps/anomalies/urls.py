"""
URL configuration for anomalies app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'models', views.AnomalyDetectionModelViewSet, basename='anomaly-model')
router.register(r'anomalies', views.AnomalyViewSet, basename='anomaly')
router.register(r'alerts', views.AlertViewSet, basename='alert')
router.register(r'alert-rules', views.AlertRuleViewSet, basename='alert-rule')

urlpatterns = [
    path('', include(router.urls)),
]
