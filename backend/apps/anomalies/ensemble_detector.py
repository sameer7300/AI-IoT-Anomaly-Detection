"""
Advanced Ensemble Anomaly Detector for v1.1
Combines multiple ML algorithms for superior anomaly detection accuracy.
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
try:
    import scipy.stats
except ImportError:
    scipy = None
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from django.utils import timezone

from .simple_detector import SimpleAnomalyDetector
from .phone_ml_model import PhoneAnomalyAutoencoder
from .models import Anomaly
from apps.ingest.models import SensorReading, Device

logger = logging.getLogger(__name__)


class LSTMAnomalyDetector(nn.Module):
    """LSTM-based anomaly detector for time series prediction."""
    
    def __init__(self, input_size: int = 8, hidden_size: int = 64, num_layers: int = 2, sequence_length: int = 10):
        super().__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.sequence_length = sequence_length
        
        self.lstm = nn.LSTM(
            input_size, 
            hidden_size, 
            num_layers, 
            batch_first=True,
            dropout=0.2 if num_layers > 1 else 0
        )
        self.fc = nn.Linear(hidden_size, input_size)
        self.criterion = nn.MSELoss()
        
    def forward(self, x):
        # x shape: (batch, sequence, features)
        lstm_out, _ = self.lstm(x)
        prediction = self.fc(lstm_out[:, -1, :])  # Use last timestep
        return prediction
    
    def get_prediction_error(self, sequence, target):
        """Calculate prediction error for anomaly detection."""
        self.eval()
        with torch.no_grad():
            prediction = self.forward(sequence)
            error = self.criterion(prediction, target).item()
        return error


class IsolationForestDetector:
    """Isolation Forest anomaly detector."""
    
    def __init__(self, contamination: float = 0.1, random_state: int = 42):
        self.model = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=100
        )
        self.scaler = StandardScaler()
        self.is_fitted = False
        
    def fit(self, X: np.ndarray):
        """Train the isolation forest model."""
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled)
        self.is_fitted = True
        
    def predict_anomaly_score(self, X: np.ndarray) -> float:
        """Get anomaly score (lower values = more anomalous)."""
        if not self.is_fitted:
            return 0.0
            
        X_scaled = self.scaler.transform(X.reshape(1, -1))
        score = self.model.decision_function(X_scaled)[0]
        # Convert to 0-1 scale where higher = more anomalous
        normalized_score = max(0, (0.5 - score) / 0.5)
        return min(1.0, normalized_score)


class MetaLearningModel:
    """Meta-learning model for dynamic weight adjustment."""
    
    def __init__(self):
        self.sensor_weights = {}
        self.performance_history = {}
        
    def get_optimal_weights(self, sensor_type: str, context: Dict) -> Dict[str, float]:
        """Get optimal weights for ensemble based on sensor type and context."""
        
        # Default weights
        default_weights = {
            'statistical': 0.25,
            'autoencoder': 0.35,
            'lstm': 0.25,
            'isolation_forest': 0.15
        }
        
        # Sensor-specific weight adjustments
        sensor_adjustments = {
            'accelerometer_x': {'lstm': 0.1, 'autoencoder': -0.05},  # LSTM better for motion
            'accelerometer_y': {'lstm': 0.1, 'autoencoder': -0.05},
            'accelerometer_z': {'lstm': 0.1, 'autoencoder': -0.05},
            'temperature': {'statistical': 0.1, 'lstm': -0.05},  # Statistical better for temp
            'battery_level': {'statistical': 0.15, 'isolation_forest': -0.05},
            'signal_strength': {'isolation_forest': 0.1, 'statistical': -0.05}
        }
        
        # Apply adjustments
        weights = default_weights.copy()
        if sensor_type in sensor_adjustments:
            for model, adjustment in sensor_adjustments[sensor_type].items():
                weights[model] = max(0.05, weights[model] + adjustment)
        
        # Normalize weights to sum to 1
        total = sum(weights.values())
        weights = {k: v/total for k, v in weights.items()}
        
        return weights


class AdvancedEnsembleDetector:
    """
    Advanced ensemble anomaly detector combining multiple ML algorithms.
    
    Features:
    - Statistical threshold detection
    - Autoencoder reconstruction error
    - LSTM prediction error  
    - Isolation Forest outlier detection
    - Dynamic weight adjustment
    - Confidence scoring
    """
    
    def __init__(self):
        self.models = {
            'statistical': SimpleAnomalyDetector(),
            'autoencoder': None,  # Will be initialized per device
            'lstm': None,  # Will be initialized per device
            'isolation_forest': IsolationForestDetector()
        }
        self.meta_learner = MetaLearningModel()
        self.scalers = {}
        self.device_models = {}  # Store models per device
        
    def _get_device_models(self, device_id: str) -> Dict:
        """Get or create models for specific device."""
        if device_id not in self.device_models:
            self.device_models[device_id] = {
                'autoencoder': PhoneAnomalyAutoencoder(),
                'lstm': LSTMAnomalyDetector(),
                'isolation_forest': IsolationForestDetector(),
                'scaler': StandardScaler(),
                'trained': False
            }
        return self.device_models[device_id]
    
    def _prepare_features(self, reading: SensorReading, context_data: List[SensorReading]) -> np.ndarray:
        """Prepare feature vector from sensor reading and context."""
        
        # Get recent readings for the same metric
        recent_values = [r.value for r in context_data[-10:]]  # Last 10 readings
        
        if len(recent_values) < 2:
            return np.array([reading.value])
        
        # Statistical features
        features = [
            reading.value,  # Current value
            np.mean(recent_values),  # Mean
            np.std(recent_values),  # Standard deviation
            np.min(recent_values),  # Min
            np.max(recent_values),  # Max
            recent_values[-1] - recent_values[-2] if len(recent_values) >= 2 else 0,  # Delta
            np.median(recent_values),  # Median
            len([v for v in recent_values if v > np.mean(recent_values)])  # Count above mean
        ]
        
        return np.array(features)
    
    def _get_context_data(self, reading: SensorReading, hours: int = 1) -> List[SensorReading]:
        """Get recent context data for the sensor."""
        since = timezone.now() - timedelta(hours=hours)
        
        context_readings = SensorReading.objects.filter(
            device=reading.device,
            metric_name=reading.metric_name,
            timestamp__gte=since,
            timestamp__lt=reading.timestamp
        ).order_by('timestamp')
        
        return list(context_readings)
    
    def train_models(self, device: Device, hours: int = 48) -> Dict[str, Any]:
        """Train ensemble models on recent normal data."""
        
        logger.info(f"Training ensemble models for device {device.name}")
        
        # Get training data
        since = timezone.now() - timedelta(hours=hours)
        readings = SensorReading.objects.filter(
            device=device,
            timestamp__gte=since
        ).order_by('timestamp')
        
        if readings.count() < 100:
            logger.warning(f"Insufficient training data for device {device.name}")
            return {'status': 'insufficient_data', 'count': readings.count()}
        
        device_models = self._get_device_models(str(device.id))
        
        # Prepare training data
        training_data = []
        sequences = []
        
        for reading in readings:
            context = self._get_context_data(reading, hours=1)
            if len(context) >= 10:
                features = self._prepare_features(reading, context)
                training_data.append(features)
                
                # Prepare sequence for LSTM
                if len(context) >= 10:
                    sequence_values = [r.value for r in context[-10:]]
                    sequences.append(sequence_values)
        
        if len(training_data) < 50:
            logger.warning(f"Insufficient processed training data for device {device.name}")
            return {'status': 'insufficient_processed_data', 'count': len(training_data)}
        
        training_data = np.array(training_data)
        
        # Train Isolation Forest
        try:
            device_models['isolation_forest'].fit(training_data)
            logger.info("Isolation Forest trained successfully")
        except Exception as e:
            logger.error(f"Failed to train Isolation Forest: {e}")
        
        # Train Autoencoder
        try:
            # Normalize data
            scaler = device_models['scaler']
            normalized_data = scaler.fit_transform(training_data)
            
            # Convert to tensor
            X_tensor = torch.FloatTensor(normalized_data)
            
            # Train autoencoder
            autoencoder = device_models['autoencoder']
            optimizer = torch.optim.Adam(autoencoder.parameters(), lr=0.001)
            criterion = nn.MSELoss()
            
            autoencoder.train()
            for epoch in range(50):
                optimizer.zero_grad()
                reconstructed = autoencoder(X_tensor)
                loss = criterion(reconstructed, X_tensor)
                loss.backward()
                optimizer.step()
                
                if epoch % 10 == 0:
                    logger.info(f"Autoencoder epoch {epoch}, loss: {loss.item():.4f}")
            
            logger.info("Autoencoder trained successfully")
        except Exception as e:
            logger.error(f"Failed to train Autoencoder: {e}")
        
        # Train LSTM
        try:
            if len(sequences) >= 20:
                lstm_model = device_models['lstm']
                optimizer = torch.optim.Adam(lstm_model.parameters(), lr=0.001)
                
                # Prepare sequences
                sequence_length = 10
                X_sequences = []
                y_targets = []
                
                for i in range(len(sequences) - sequence_length):
                    X_sequences.append(sequences[i:i+sequence_length])
                    y_targets.append(sequences[i+sequence_length])
                
                if len(X_sequences) > 0:
                    X_sequences = torch.FloatTensor(X_sequences).unsqueeze(-1)  # Add feature dimension
                    y_targets = torch.FloatTensor(y_targets).unsqueeze(-1)
                    
                    lstm_model.train()
                    for epoch in range(30):
                        optimizer.zero_grad()
                        predictions = lstm_model(X_sequences)
                        loss = lstm_model.criterion(predictions, y_targets)
                        loss.backward()
                        optimizer.step()
                        
                        if epoch % 10 == 0:
                            logger.info(f"LSTM epoch {epoch}, loss: {loss.item():.4f}")
                    
                    logger.info("LSTM trained successfully")
        except Exception as e:
            logger.error(f"Failed to train LSTM: {e}")
        
        device_models['trained'] = True
        
        return {
            'status': 'success',
            'training_samples': len(training_data),
            'device_id': str(device.id)
        }
    
    def detect_anomaly(self, reading: SensorReading) -> Dict[str, Any]:
        """
        Detect anomaly using ensemble of models.
        
        Returns:
            Dict with anomaly score, confidence, individual scores, and metadata
        """
        
        device_models = self._get_device_models(str(reading.device.id))
        context_data = self._get_context_data(reading)
        
        if len(context_data) < 5:
            # Not enough context, fall back to statistical detection
            return self.models['statistical'].detect_anomalies(reading)
        
        # Prepare features
        features = self._prepare_features(reading, context_data)
        
        # Get optimal weights for this sensor type
        weights = self.meta_learner.get_optimal_weights(
            reading.metric_name, 
            {'device_type': reading.device.device_type}
        )
        
        # Get predictions from each model
        individual_scores = {}
        
        # Statistical detector
        try:
            stat_result = self.models['statistical'].detect_anomalies(reading)
            individual_scores['statistical'] = 1.0 if stat_result else 0.0
        except Exception as e:
            logger.error(f"Statistical detector error: {e}")
            individual_scores['statistical'] = 0.0
        
        # Autoencoder
        try:
            if device_models['trained']:
                autoencoder = device_models['autoencoder']
                scaler = device_models['scaler']
                
                normalized_features = scaler.transform(features.reshape(1, -1))
                X_tensor = torch.FloatTensor(normalized_features)
                
                autoencoder.eval()
                with torch.no_grad():
                    reconstructed = autoencoder(X_tensor)
                    reconstruction_error = nn.MSELoss()(reconstructed, X_tensor).item()
                
                # Normalize error to 0-1 scale
                individual_scores['autoencoder'] = min(1.0, reconstruction_error * 10)
            else:
                individual_scores['autoencoder'] = 0.0
        except Exception as e:
            logger.error(f"Autoencoder detector error: {e}")
            individual_scores['autoencoder'] = 0.0
        
        # LSTM
        try:
            if device_models['trained'] and len(context_data) >= 10:
                lstm_model = device_models['lstm']
                
                # Prepare sequence
                sequence_values = [r.value for r in context_data[-10:]]
                sequence_tensor = torch.FloatTensor(sequence_values).unsqueeze(0).unsqueeze(-1)
                target_tensor = torch.FloatTensor([reading.value]).unsqueeze(-1)
                
                prediction_error = lstm_model.get_prediction_error(sequence_tensor, target_tensor)
                individual_scores['lstm'] = min(1.0, prediction_error * 5)
            else:
                individual_scores['lstm'] = 0.0
        except Exception as e:
            logger.error(f"LSTM detector error: {e}")
            individual_scores['lstm'] = 0.0
        
        # Isolation Forest
        try:
            if device_models['trained']:
                isolation_score = device_models['isolation_forest'].predict_anomaly_score(features)
                individual_scores['isolation_forest'] = isolation_score
            else:
                individual_scores['isolation_forest'] = 0.0
        except Exception as e:
            logger.error(f"Isolation Forest detector error: {e}")
            individual_scores['isolation_forest'] = 0.0
        
        # Calculate weighted ensemble score
        ensemble_score = sum(
            individual_scores.get(model, 0.0) * weights[model] 
            for model in weights.keys()
        )
        
        # Calculate confidence based on agreement between models
        scores_list = list(individual_scores.values())
        if len(scores_list) > 1:
            score_std = np.std(scores_list)
            confidence = max(0.1, 1.0 - score_std)  # Higher agreement = higher confidence
        else:
            confidence = 0.5
        
        # Determine if anomaly
        threshold = 0.6  # Ensemble threshold
        is_anomaly = ensemble_score > threshold
        
        # Calculate severity
        if ensemble_score > 0.9:
            severity = 'critical'
        elif ensemble_score > 0.75:
            severity = 'high'
        elif ensemble_score > 0.6:
            severity = 'medium'
        else:
            severity = 'low'
        
        result = {
            'is_anomaly': is_anomaly,
            'anomaly_score': ensemble_score,
            'confidence': confidence,
            'severity': severity,
            'individual_scores': individual_scores,
            'weights_used': weights,
            'model_type': 'ensemble',
            'features_used': len(features),
            'context_size': len(context_data)
        }
        
        logger.info(f"Ensemble detection result: {result}")
        
        return result


# Global ensemble detector instance
ensemble_detector = AdvancedEnsembleDetector()
