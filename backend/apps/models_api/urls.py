"""
URL configuration for models API.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Inference endpoints
    path('predict/', views.predict_anomaly, name='predict-anomaly'),
    path('batch-predict/', views.batch_predict, name='batch-predict'),
    
    # Model management
    path('models/', views.list_models, name='list-models'),
    path('models/<str:model_name>/', views.model_info, name='model-info'),
    path('train/', views.train_model, name='train-model'),
    
    # Data generation and testing
    path('generate-data/', views.generate_synthetic_data, name='generate-data'),
    path('create-detector/', views.create_realtime_detector, name='create-detector'),
]
