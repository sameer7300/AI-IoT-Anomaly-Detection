"""
API views for ML model management and inference.
"""

from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.conf import settings
import numpy as np
import logging
from typing import Dict, Any

from ml_service.scoring.inference import get_inference_service, RealTimeAnomalyDetector
from ml_service.training.train_models import AnomalyDetectionTrainer
from ml_service.data_generator import SensorDataGenerator
from apps.anomalies.models import AnomalyDetectionModel

logger = logging.getLogger('anomaly_detection')


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def predict_anomaly(request):
    """
    Predict anomaly for given sensor data.
    
    Expected payload:
    {
        "model_name": "temperature_autoencoder",
        "data": [1.2, 1.5, 1.8, ...],  // Array of sensor values
        "device_id": "uuid-string" (optional)
    }
    """
    try:
        model_name = request.data.get('model_name')
        data = request.data.get('data')
        device_id = request.data.get('device_id')
        
        if not model_name or not data:
            return Response({
                'error': 'model_name and data are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate data format
        if not isinstance(data, list) or len(data) == 0:
            return Response({
                'error': 'data must be a non-empty array of numbers'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Convert to numpy array
        try:
            data_array = np.array(data, dtype=float)
        except (ValueError, TypeError):
            return Response({
                'error': 'data must contain only numeric values'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get inference service
        inference_service = get_inference_service()
        
        # Run prediction
        result = inference_service.predict_anomaly(
            model_name=model_name,
            data=data_array,
            return_score=True
        )
        
        # Add metadata
        result['model_name'] = model_name
        result['data_points'] = len(data)
        
        if device_id:
            result['device_id'] = device_id
        
        return Response(result)
        
    except ValueError as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"Error in anomaly prediction: {str(e)}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def batch_predict(request):
    """
    Predict anomalies for multiple data windows.
    
    Expected payload:
    {
        "model_name": "temperature_autoencoder",
        "data_batch": [
            [1.2, 1.5, 1.8, ...],
            [2.1, 2.3, 2.0, ...],
            ...
        ]
    }
    """
    try:
        model_name = request.data.get('model_name')
        data_batch = request.data.get('data_batch')
        
        if not model_name or not data_batch:
            return Response({
                'error': 'model_name and data_batch are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not isinstance(data_batch, list) or len(data_batch) == 0:
            return Response({
                'error': 'data_batch must be a non-empty array of data windows'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Convert to numpy arrays
        numpy_batch = []
        for i, data in enumerate(data_batch):
            try:
                numpy_batch.append(np.array(data, dtype=float))
            except (ValueError, TypeError):
                return Response({
                    'error': f'data_batch[{i}] must contain only numeric values'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get inference service
        inference_service = get_inference_service()
        
        # Run batch prediction
        results = inference_service.batch_predict(
            model_name=model_name,
            data_batch=numpy_batch
        )
        
        return Response({
            'model_name': model_name,
            'batch_size': len(results),
            'results': results
        })
        
    except ValueError as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"Error in batch prediction: {str(e)}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def list_models(request):
    """
    List available ML models from both database and inference service.
    """
    try:
        # Get models from database
        db_models = AnomalyDetectionModel.objects.all()
        db_models_info = []
        
        for model in db_models:
            db_models_info.append({
                'id': str(model.id),
                'name': model.name,
                'type': model.model_type,
                'device_type': model.device_type,
                'metric_name': model.metric_name,
                'version': model.version,
                'status': model.status,
                'file_path': model.file_path,
                'window_size': model.window_size,
                'threshold': model.threshold,
                'performance': {
                    'training_accuracy': model.training_accuracy,
                    'precision': model.precision,
                    'recall': model.recall,
                    'f1_score': model.f1_score
                },
                'created_at': model.created_at.isoformat() if model.created_at else None,
                'last_used': model.last_used.isoformat() if model.last_used else None,
                'hyperparameters': model.hyperparameters
            })
        
        # Also try to get models from inference service
        inference_models = []
        try:
            inference_service = get_inference_service()
            available_models = inference_service.list_available_models()
            
            for model_name in available_models:
                model_info = inference_service.get_model_info(model_name)
                if model_info:
                    inference_models.append(model_info)
        except Exception as e:
            logger.warning(f"Could not get inference models: {str(e)}")
        
        return Response({
            'database_models': db_models_info,
            'inference_models': inference_models,
            'total_count': len(db_models_info) + len(inference_models),
            'database_count': len(db_models_info),
            'inference_count': len(inference_models)
        })
        
    except Exception as e:
        logger.error(f"Error listing models: {str(e)}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def model_info(request, model_name):
    """
    Get detailed information about a specific model.
    """
    try:
        inference_service = get_inference_service()
        model_info = inference_service.get_model_info(model_name)
        
        if not model_info:
            return Response({
                'error': f'Model {model_name} not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
        return Response(model_info)
        
    except Exception as e:
        logger.error(f"Error getting model info: {str(e)}")
        return Response({
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def train_model(request):
    """
    Train a new anomaly detection model.
    
    Expected payload:
    {
        "model_type": "autoencoder",  // or "lstm"
        "device_type": "temperature",
        "metric_name": "temperature",
        "config": {
            "window_size": 50,
            "epochs": 100,
            ...
        }
    }
    """
    try:
        model_type = request.data.get('model_type')
        device_type = request.data.get('device_type')
        metric_name = request.data.get('metric_name')
        config = request.data.get('config', {})
        
        if not all([model_type, device_type, metric_name]):
            return Response({
                'error': 'model_type, device_type, and metric_name are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if model_type not in ['autoencoder', 'lstm']:
            return Response({
                'error': 'model_type must be either "autoencoder" or "lstm"'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate synthetic training data
        logger.info(f"Generating synthetic data for {device_type} {metric_name}")
        generator = SensorDataGenerator(seed=42)
        device_data = generator.generate_device_data(
            device_type=device_type,
            duration_hours=config.get('duration_hours', 168),  # 1 week
            sampling_rate=config.get('sampling_rate', 1.0),
            anomaly_rate=config.get('anomaly_rate', 0.05)
        )
        
        logger.info(f"Generated {len(device_data['values'])} data points with {np.sum(device_data['labels']) if device_data['labels'] is not None else 0} anomalies")
        
        # Initialize trainer
        logger.info(f"Initializing trainer with window_size={config.get('window_size', 50)}, device=cpu")
        trainer = AnomalyDetectionTrainer(
            window_size=config.get('window_size', 50),
            device='cpu',  # Use CPU for now
            random_seed=42
        )
        
        # Prepare data - convert to numpy arrays
        logger.info(f"Converting data to numpy arrays. Values type: {type(device_data['values'])}, Labels type: {type(device_data['labels'])}")
        
        if model_type == 'autoencoder':
            data_array = np.array(device_data['values'])
            labels_array = np.array(device_data['labels']) if device_data['labels'] is not None else None
            
            logger.info(f"Data array shape: {data_array.shape}, Labels array shape: {labels_array.shape if labels_array is not None else None}")
            
            data_dict = trainer.prepare_data(
                data=data_array,
                labels=labels_array
            )
            
            # Train autoencoder
            model_config = {
                'model_type': 'standard',
                'input_dim': config.get('window_size', 50),
                'hidden_dims': config.get('hidden_dims', [32, 16, 8]),
                'latent_dim': config.get('latent_dim', 4),
                'dropout_rate': config.get('dropout_rate', 0.1)
            }
            
            logger.info(f"Starting autoencoder training with config: {model_config}")
            results = trainer.train_autoencoder_model(data_dict, model_config)
            
        else:  # LSTM
            data_array = np.array(device_data['values'])
            labels_array = np.array(device_data['labels']) if device_data['labels'] is not None else None
            
            logger.info(f"Data array shape: {data_array.shape}, Labels array shape: {labels_array.shape if labels_array is not None else None}")
            
            data_dict = trainer.prepare_lstm_data(
                data=data_array,
                labels=labels_array
            )
            
            # Train LSTM
            model_config = {
                'model_type': 'standard',
                'input_size': 1,
                'hidden_size': config.get('hidden_size', 64),
                'num_layers': config.get('num_layers', 2),
                'output_size': 1,
                'dropout': config.get('dropout', 0.2)
            }
            
            logger.info(f"Starting LSTM training with config: {model_config}")
            results = trainer.train_lstm_model(data_dict, model_config)
        
        # Save model
        model_name = f"{device_type}_{metric_name}_{model_type}"
        model_path = trainer.save_model(results, model_name)
        
        # Register model in database
        try:
            # Check if model already exists
            existing_model = AnomalyDetectionModel.objects.filter(
                device_type=device_type,
                metric_name=metric_name,
                model_type=model_type
            ).first()
            
            if existing_model:
                # Update existing model
                existing_model.status = 'active'
                existing_model.file_path = model_path
                existing_model.window_size = config.get('window_size', 50)
                existing_model.hyperparameters = results['config']
                existing_model.training_accuracy = results['evaluation'].get('accuracy', 0.0)
                existing_model.precision = results['evaluation'].get('precision', 0.0)
                existing_model.recall = results['evaluation'].get('recall', 0.0)
                existing_model.f1_score = results['evaluation'].get('f1_score', 0.0)
                existing_model.save()
                logger.info(f"Updated existing model: {existing_model.id}")
            else:
                # Create new model record
                db_model = AnomalyDetectionModel.objects.create(
                    name=f"{device_type.title()} {metric_name.title()} {model_type.title()}",
                    model_type=model_type,
                    device_type=device_type,
                    metric_name=metric_name,
                    version='1.0.0',
                    status='active',
                    file_path=model_path,
                    window_size=config.get('window_size', 50),
                    threshold=0.7,  # Default threshold
                    hyperparameters=results['config'],
                    training_accuracy=results['evaluation'].get('accuracy', 0.0),
                    precision=results['evaluation'].get('precision', 0.0),
                    recall=results['evaluation'].get('recall', 0.0),
                    f1_score=results['evaluation'].get('f1_score', 0.0),
                    created_by=request.user
                )
                logger.info(f"Created new model record: {db_model.id}")
                
        except Exception as e:
            logger.error(f"Error registering model in database: {str(e)}")
            # Don't fail the entire request if DB registration fails
        
        return Response({
            'message': 'Model trained successfully',
            'model_name': model_name,
            'model_path': model_path,
            'evaluation': results['evaluation'],
            'training_history': {
                'final_train_loss': results['history']['train_loss'][-1] if results['history']['train_loss'] else None,
                'final_val_loss': results['history']['val_loss'][-1] if results['history']['val_loss'] else None,
                'epochs': len(results['history']['train_loss'])
            }
        })
        
    except Exception as e:
        logger.error(f"Error training model: {str(e)}")
        return Response({
            'error': f'Training failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def generate_synthetic_data(request):
    """
    Generate synthetic sensor data for testing.
    
    Expected payload:
    {
        "device_type": "temperature",
        "duration_hours": 24,
        "sampling_rate": 1.0,
        "anomaly_rate": 0.05
    }
    """
    try:
        device_type = request.data.get('device_type', 'temperature')
        duration_hours = request.data.get('duration_hours', 24)
        sampling_rate = request.data.get('sampling_rate', 1.0)
        anomaly_rate = request.data.get('anomaly_rate', 0.05)
        
        # Validate parameters
        if duration_hours <= 0 or duration_hours > 168:  # Max 1 week
            return Response({
                'error': 'duration_hours must be between 1 and 168'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if sampling_rate <= 0 or sampling_rate > 10:  # Max 10 Hz
            return Response({
                'error': 'sampling_rate must be between 0.1 and 10'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if anomaly_rate < 0 or anomaly_rate > 0.5:  # Max 50% anomalies
            return Response({
                'error': 'anomaly_rate must be between 0 and 0.5'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate data
        generator = SensorDataGenerator(seed=42)
        device_data = generator.generate_device_data(
            device_type=device_type,
            duration_hours=duration_hours,
            sampling_rate=sampling_rate,
            anomaly_rate=anomaly_rate
        )
        
        # Convert timestamps to ISO format
        timestamps = [ts.isoformat() for ts in device_data['timestamps']]
        
        return Response({
            'device_type': device_data['device_type'],
            'data_points': len(device_data['values']),
            'anomaly_count': int(np.sum(device_data['labels'])),
            'anomaly_rate': float(np.mean(device_data['labels'])),
            'timestamps': timestamps,
            'values': device_data['values'].tolist(),
            'labels': device_data['labels'].tolist(),
            'parameters': device_data['parameters']
        })
        
    except Exception as e:
        logger.error(f"Error generating synthetic data: {str(e)}")
        return Response({
            'error': f'Data generation failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_realtime_detector(request):
    """
    Create a real-time anomaly detector for a device.
    
    Expected payload:
    {
        "device_id": "uuid-string",
        "model_name": "temperature_autoencoder"
    }
    """
    try:
        device_id = request.data.get('device_id')
        model_name = request.data.get('model_name')
        
        if not device_id or not model_name:
            return Response({
                'error': 'device_id and model_name are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verify device ownership
        from apps.ingest.models import Device
        try:
            device = Device.objects.get(id=device_id, owner=request.user)
        except Device.DoesNotExist:
            return Response({
                'error': 'Device not found or access denied'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Create real-time detector
        detector = RealTimeAnomalyDetector(
            model_name=model_name,
            window_size=getattr(settings, 'ML_WINDOW_SIZE', 50)
        )
        
        # Store detector in session or cache (simplified approach)
        # In production, you might want to use Redis or similar
        detector_key = f"detector_{device_id}_{request.user.id}"
        
        return Response({
            'message': 'Real-time detector created successfully',
            'detector_key': detector_key,
            'device_id': device_id,
            'model_name': model_name,
            'window_size': detector.window_size
        })
        
    except Exception as e:
        logger.error(f"Error creating real-time detector: {str(e)}")
        return Response({
            'error': f'Failed to create detector: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
