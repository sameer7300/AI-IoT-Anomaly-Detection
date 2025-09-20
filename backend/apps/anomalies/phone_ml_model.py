"""
Simple ML model for phone sensor anomaly detection using PyTorch.
This creates a basic autoencoder for reconstruction-based anomaly detection.
"""

import torch
import torch.nn as nn
import numpy as np
from django.utils import timezone
from datetime import timedelta
from apps.ingest.models import SensorReading
import logging

logger = logging.getLogger('anomaly_detection')

class PhoneAnomalyAutoencoder(nn.Module):
    """Simple autoencoder for phone sensor anomaly detection."""
    
    def __init__(self, input_size=8, hidden_size=4):
        super(PhoneAnomalyAutoencoder, self).__init__()
        
        # Encoder
        self.encoder = nn.Sequential(
            nn.Linear(input_size, hidden_size * 2),
            nn.ReLU(),
            nn.Linear(hidden_size * 2, hidden_size),
            nn.ReLU()
        )
        
        # Decoder
        self.decoder = nn.Sequential(
            nn.Linear(hidden_size, hidden_size * 2),
            nn.ReLU(),
            nn.Linear(hidden_size * 2, input_size),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        encoded = self.encoder(x)
        decoded = self.decoder(encoded)
        return decoded

class PhoneMLDetector:
    """ML-based anomaly detector for phone sensors."""
    
    def __init__(self):
        self.model = PhoneAnomalyAutoencoder()
        self.is_trained = False
        self.sensor_order = [
            'accelerometer_x', 'accelerometer_y', 'accelerometer_z',
            'battery_level', 'phone_temperature', 'signal_strength',
            'step_count', 'memory_usage'
        ]
        self.scaler_params = {}
        self.anomaly_threshold = 0.1  # Reconstruction error threshold
        
    def normalize_data(self, data):
        """Normalize sensor data to 0-1 range."""
        normalized = np.zeros_like(data)
        
        for i, sensor in enumerate(self.sensor_order):
            if sensor in self.scaler_params:
                min_val, max_val = self.scaler_params[sensor]
                normalized[:, i] = (data[:, i] - min_val) / (max_val - min_val + 1e-8)
            else:
                # First time seeing this sensor, compute min/max
                min_val, max_val = data[:, i].min(), data[:, i].max()
                self.scaler_params[sensor] = (min_val, max_val)
                normalized[:, i] = (data[:, i] - min_val) / (max_val - min_val + 1e-8)
        
        return np.clip(normalized, 0, 1)
    
    def get_recent_data(self, device, hours=24):
        """Get recent sensor data for training/inference."""
        since = timezone.now() - timedelta(hours=hours)
        
        readings = SensorReading.objects.filter(
            device=device,
            timestamp__gte=since,
            metric_name__in=self.sensor_order
        ).order_by('timestamp')
        
        if not readings.exists():
            return None
        
        # Group readings by timestamp (approximately)
        data_points = {}
        for reading in readings:
            # Round timestamp to nearest minute for grouping
            time_key = reading.timestamp.replace(second=0, microsecond=0)
            if time_key not in data_points:
                data_points[time_key] = {}
            data_points[time_key][reading.metric_name] = float(reading.value)
        
        # Convert to numpy array
        data_list = []
        for time_key in sorted(data_points.keys()):
            row = []
            for sensor in self.sensor_order:
                value = data_points[time_key].get(sensor, 0.0)
                row.append(value)
            data_list.append(row)
        
        return np.array(data_list) if data_list else None
    
    def train_model(self, device, epochs=50):
        """Train the autoencoder on recent normal data."""
        logger.info(f"Training ML model for device {device.name}")
        
        # Get training data
        data = self.get_recent_data(device, hours=48)  # Use 48 hours of data
        if data is None or len(data) < 10:
            logger.warning("Not enough data for training")
            return False
        
        # Normalize data
        normalized_data = self.normalize_data(data)
        
        # Convert to PyTorch tensors
        X = torch.FloatTensor(normalized_data)
        
        # Training setup
        criterion = nn.MSELoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        
        # Training loop
        self.model.train()
        for epoch in range(epochs):
            optimizer.zero_grad()
            
            # Forward pass
            reconstructed = self.model(X)
            loss = criterion(reconstructed, X)
            
            # Backward pass
            loss.backward()
            optimizer.step()
            
            if epoch % 10 == 0:
                logger.info(f"Epoch {epoch}, Loss: {loss.item():.4f}")
        
        self.is_trained = True
        logger.info(f"Model training completed. Final loss: {loss.item():.4f}")
        return True
    
    def detect_anomaly(self, reading):
        """Detect anomaly in a single reading using the trained model."""
        if not self.is_trained:
            # Try to train on recent data
            if not self.train_model(reading.device):
                return None
        
        # Get recent context (last 10 readings)
        recent_data = self.get_recent_data(reading.device, hours=1)
        if recent_data is None or len(recent_data) < 5:
            return None
        
        # Use the last few data points for context
        context_data = recent_data[-5:]
        normalized_data = self.normalize_data(context_data)
        
        # Convert to tensor
        X = torch.FloatTensor(normalized_data)
        
        # Get reconstruction
        self.model.eval()
        with torch.no_grad():
            reconstructed = self.model(X)
            
            # Calculate reconstruction error for the latest point
            latest_error = nn.MSELoss()(reconstructed[-1], X[-1]).item()
            
            # Check if it's an anomaly
            if latest_error > self.anomaly_threshold:
                confidence = min(latest_error / self.anomaly_threshold, 1.0)
                
                return {
                    'is_anomaly': True,
                    'confidence': confidence,
                    'reconstruction_error': latest_error,
                    'anomaly_type': 'ml_reconstruction_error',
                    'severity': 'high' if confidence > 0.8 else 'medium',
                    'description': f"ML model detected anomaly (error: {latest_error:.4f})"
                }
        
        return {
            'is_anomaly': False,
            'confidence': 0.0,
            'reconstruction_error': latest_error
        }

# Global ML detector instance
ml_detector = PhoneMLDetector()
phone_ml_detector = ml_detector  # Alias for backward compatibility
