"""
Real-time inference service for anomaly detection.
"""

import torch
import torch.nn as nn
import numpy as np
import pickle
import os
from typing import Dict, List, Optional, Tuple, Any
import logging
from datetime import datetime
from sklearn.preprocessing import StandardScaler

from ..models.autoencoder import create_autoencoder
from ..models.lstm import create_lstm_model

logger = logging.getLogger('anomaly_detection')


class ModelInference:
    """
    Handles loading and inference for trained anomaly detection models.
    """
    
    def __init__(self, model_dir: str = "ml_service/models/saved"):
        """
        Initialize the inference service.
        
        Args:
            model_dir: Directory containing saved models
        """
        self.model_dir = model_dir
        self.loaded_models = {}
        self.scalers = {}
        self.model_metadata = {}
        
        logger.info(f"Initialized inference service with model_dir: {model_dir}")
    
    def load_model(self, model_name: str) -> bool:
        """
        Load a trained model and its associated artifacts.
        
        Args:
            model_name: Name of the model to load
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Paths to model files
            model_path = os.path.join(self.model_dir, f"{model_name}.pth")
            metadata_path = os.path.join(self.model_dir, f"{model_name}_metadata.pkl")
            scaler_path = os.path.join(self.model_dir, f"{model_name}_scaler.pkl")
            
            # Check if files exist
            if not all(os.path.exists(path) for path in [model_path, metadata_path, scaler_path]):
                logger.error(f"Model files not found for {model_name}")
                return False
            
            # Load metadata
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
            
            # Load scaler
            with open(scaler_path, 'rb') as f:
                scaler = pickle.load(f)
            
            # Create model instance based on metadata
            model_class = metadata['model_class']
            config = metadata['config']
            
            if 'AutoEncoder' in model_class:
                model = create_autoencoder(**config)
            elif 'LSTM' in model_class:
                model = create_lstm_model(**config)
            else:
                logger.error(f"Unknown model class: {model_class}")
                return False
            
            # Load model weights
            model.load_state_dict(torch.load(model_path, map_location='cpu'))
            model.eval()
            
            # Store loaded artifacts
            self.loaded_models[model_name] = model
            self.scalers[model_name] = scaler
            self.model_metadata[model_name] = metadata
            
            logger.info(f"Successfully loaded model: {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {str(e)}")
            return False
    
    def predict_anomaly(self, 
                       model_name: str,
                       data: np.ndarray,
                       return_score: bool = True) -> Dict[str, Any]:
        """
        Predict anomaly for given data using specified model.
        
        Args:
            model_name: Name of the model to use
            data: Input data (time series window)
            return_score: Whether to return anomaly score
            
        Returns:
            Dictionary with prediction results
        """
        if model_name not in self.loaded_models:
            if not self.load_model(model_name):
                raise ValueError(f"Model {model_name} not available")
        
        model = self.loaded_models[model_name]
        scaler = self.scalers[model_name]
        metadata = self.model_metadata[model_name]
        
        try:
            # Preprocess data
            data_normalized = scaler.transform(data.reshape(-1, 1)).flatten()
            
            # Ensure correct window size
            window_size = metadata['window_size']
            if len(data_normalized) != window_size:
                if len(data_normalized) > window_size:
                    # Take the last window_size points
                    data_normalized = data_normalized[-window_size:]
                else:
                    # Pad with zeros if too short
                    padding = np.zeros(window_size - len(data_normalized))
                    data_normalized = np.concatenate([padding, data_normalized])
            
            # Convert to tensor
            input_tensor = torch.FloatTensor(data_normalized).unsqueeze(0)  # Add batch dimension
            
            # Get anomaly score
            with torch.no_grad():
                if hasattr(model, 'compute_anomaly_score'):
                    anomaly_score = model.compute_anomaly_score(input_tensor).item()
                else:
                    # Fallback for models without this method
                    if 'AutoEncoder' in metadata['model_class']:
                        reconstructed = model(input_tensor)
                        mse = torch.mean((input_tensor - reconstructed) ** 2)
                        anomaly_score = mse.item()
                    else:
                        # For LSTM, we need target data - use prediction error
                        output = model(input_tensor.unsqueeze(-1))  # Add feature dimension
                        # Use last prediction as score (simplified)
                        anomaly_score = abs(output[0, -1, 0].item())
            
            # Determine if anomalous based on threshold
            threshold = metadata['evaluation'].get('threshold', 0.5)
            is_anomaly = anomaly_score > threshold
            
            # Calculate confidence (distance from threshold)
            confidence = abs(anomaly_score - threshold) / threshold
            
            result = {
                'is_anomaly': bool(is_anomaly),
                'confidence': float(confidence),
                'threshold': float(threshold),
                'timestamp': datetime.now().isoformat()
            }
            
            if return_score:
                result['anomaly_score'] = float(anomaly_score)
            
            return result
            
        except Exception as e:
            logger.error(f"Error during inference with {model_name}: {str(e)}")
            raise
    
    def batch_predict(self,
                     model_name: str,
                     data_batch: List[np.ndarray]) -> List[Dict[str, Any]]:
        """
        Predict anomalies for a batch of data windows.
        
        Args:
            model_name: Name of the model to use
            data_batch: List of data windows
            
        Returns:
            List of prediction results
        """
        results = []
        for data in data_batch:
            try:
                result = self.predict_anomaly(model_name, data)
                results.append(result)
            except Exception as e:
                logger.error(f"Error in batch prediction: {str(e)}")
                results.append({
                    'is_anomaly': False,
                    'confidence': 0.0,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
        
        return results
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a loaded model.
        
        Args:
            model_name: Name of the model
            
        Returns:
            Model information dictionary
        """
        if model_name not in self.model_metadata:
            if not self.load_model(model_name):
                return None
        
        metadata = self.model_metadata[model_name]
        return {
            'model_name': model_name,
            'model_class': metadata['model_class'],
            'config': metadata['config'],
            'evaluation': metadata['evaluation'],
            'window_size': metadata['window_size'],
            'loaded': True
        }
    
    def list_available_models(self) -> List[str]:
        """
        List all available models in the model directory.
        
        Returns:
            List of model names
        """
        if not os.path.exists(self.model_dir):
            return []
        
        model_files = [f for f in os.listdir(self.model_dir) if f.endswith('.pth')]
        model_names = [f.replace('.pth', '') for f in model_files]
        
        return model_names
    
    def unload_model(self, model_name: str) -> bool:
        """
        Unload a model from memory.
        
        Args:
            model_name: Name of the model to unload
            
        Returns:
            True if unloaded successfully
        """
        try:
            if model_name in self.loaded_models:
                del self.loaded_models[model_name]
                del self.scalers[model_name]
                del self.model_metadata[model_name]
                logger.info(f"Unloaded model: {model_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error unloading model {model_name}: {str(e)}")
            return False


class EnsembleInference:
    """
    Ensemble inference combining multiple models for better anomaly detection.
    """
    
    def __init__(self, model_dir: str = "ml_service/models/saved"):
        """Initialize ensemble inference."""
        self.inference = ModelInference(model_dir)
        self.ensemble_models = []
        self.weights = []
    
    def add_model(self, model_name: str, weight: float = 1.0) -> bool:
        """
        Add a model to the ensemble.
        
        Args:
            model_name: Name of the model to add
            weight: Weight for this model in ensemble
            
        Returns:
            True if model added successfully
        """
        if self.inference.load_model(model_name):
            self.ensemble_models.append(model_name)
            self.weights.append(weight)
            logger.info(f"Added model {model_name} to ensemble with weight {weight}")
            return True
        return False
    
    def predict_ensemble(self, data: np.ndarray) -> Dict[str, Any]:
        """
        Predict anomaly using ensemble of models.
        
        Args:
            data: Input data window
            
        Returns:
            Ensemble prediction result
        """
        if not self.ensemble_models:
            raise ValueError("No models in ensemble")
        
        predictions = []
        scores = []
        
        # Get predictions from all models
        for model_name in self.ensemble_models:
            try:
                result = self.inference.predict_anomaly(model_name, data)
                predictions.append(1 if result['is_anomaly'] else 0)
                scores.append(result.get('anomaly_score', result['confidence']))
            except Exception as e:
                logger.error(f"Error getting prediction from {model_name}: {str(e)}")
                predictions.append(0)
                scores.append(0.0)
        
        # Weighted ensemble
        weights = np.array(self.weights) / np.sum(self.weights)  # Normalize weights
        
        # Weighted average of scores
        ensemble_score = np.average(scores, weights=weights)
        
        # Weighted voting for binary decision
        weighted_votes = np.average(predictions, weights=weights)
        is_anomaly = weighted_votes > 0.5
        
        # Calculate confidence based on agreement
        agreement = 1.0 - np.std(predictions)  # Higher std = lower agreement
        confidence = agreement * abs(weighted_votes - 0.5) * 2  # Scale to [0, 1]
        
        return {
            'is_anomaly': bool(is_anomaly),
            'ensemble_score': float(ensemble_score),
            'confidence': float(confidence),
            'individual_predictions': predictions,
            'individual_scores': scores,
            'model_weights': weights.tolist(),
            'timestamp': datetime.now().isoformat()
        }


class RealTimeAnomalyDetector:
    """
    Real-time anomaly detector that maintains sliding windows and detects anomalies.
    """
    
    def __init__(self, 
                 model_name: str,
                 window_size: int = 50,
                 model_dir: str = "ml_service/models/saved"):
        """
        Initialize real-time detector.
        
        Args:
            model_name: Name of the model to use
            window_size: Size of sliding window
            model_dir: Directory containing models
        """
        self.model_name = model_name
        self.window_size = window_size
        self.inference = ModelInference(model_dir)
        
        # Load the model
        if not self.inference.load_model(model_name):
            raise ValueError(f"Could not load model: {model_name}")
        
        # Sliding window buffer
        self.data_buffer = []
        self.anomaly_history = []
        
        logger.info(f"Initialized real-time detector with model: {model_name}")
    
    def add_data_point(self, value: float, timestamp: datetime = None) -> Optional[Dict[str, Any]]:
        """
        Add a new data point and check for anomalies.
        
        Args:
            value: New sensor value
            timestamp: Timestamp of the value
            
        Returns:
            Anomaly detection result if window is full, None otherwise
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Add to buffer
        self.data_buffer.append(value)
        
        # Maintain window size
        if len(self.data_buffer) > self.window_size:
            self.data_buffer.pop(0)
        
        # Only predict if we have a full window
        if len(self.data_buffer) == self.window_size:
            try:
                # Convert to numpy array
                window_data = np.array(self.data_buffer)
                
                # Get prediction
                result = self.inference.predict_anomaly(self.model_name, window_data)
                result['timestamp'] = timestamp.isoformat()
                result['value'] = float(value)
                
                # Store in history
                self.anomaly_history.append(result)
                
                # Keep only recent history (last 1000 predictions)
                if len(self.anomaly_history) > 1000:
                    self.anomaly_history.pop(0)
                
                return result
                
            except Exception as e:
                logger.error(f"Error in real-time detection: {str(e)}")
                return None
        
        return None
    
    def get_recent_anomalies(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent anomaly detections.
        
        Args:
            count: Number of recent results to return
            
        Returns:
            List of recent anomaly detection results
        """
        return self.anomaly_history[-count:] if self.anomaly_history else []
    
    def reset_buffer(self):
        """Reset the data buffer."""
        self.data_buffer.clear()
        logger.info("Reset data buffer")


# Global inference instance (singleton pattern)
_global_inference = None

def get_inference_service(model_dir: str = "ml_service/models/saved") -> ModelInference:
    """
    Get the global inference service instance.
    
    Args:
        model_dir: Directory containing models
        
    Returns:
        ModelInference instance
    """
    global _global_inference
    if _global_inference is None:
        _global_inference = ModelInference(model_dir)
    return _global_inference
