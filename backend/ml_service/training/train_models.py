"""
Training script for anomaly detection models.
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score
import os
import pickle
import logging
from typing import Dict, Tuple, Any
import argparse

# Import our models
from ..models.autoencoder import create_autoencoder, train_autoencoder
from ..models.lstm import create_lstm_model, train_lstm_model
from ..data_generator import SensorDataGenerator

logger = logging.getLogger('anomaly_detection')


class AnomalyDetectionTrainer:
    """
    Trainer class for anomaly detection models.
    """
    
    def __init__(self, 
                 window_size: int = 50,
                 device: str = 'cpu',
                 random_seed: int = 42):
        """
        Initialize the trainer.
        
        Args:
            window_size: Size of sliding windows for training
            device: Device to train on ('cpu' or 'cuda')
            random_seed: Random seed for reproducibility
        """
        self.window_size = window_size
        self.device = device
        self.random_seed = random_seed
        
        # Set random seeds
        torch.manual_seed(random_seed)
        np.random.seed(random_seed)
    
    def _create_simple_autoencoder(self, input_dim: int) -> nn.Module:
        """Create a simple autoencoder as fallback."""
        class SimpleAutoencoder(nn.Module):
            def __init__(self, input_dim):
                super().__init__()
                self.encoder = nn.Sequential(
                    nn.Linear(input_dim, 32),
                    nn.ReLU(),
                    nn.Linear(32, 16),
                    nn.ReLU(),
                    nn.Linear(16, 8)
                )
                self.decoder = nn.Sequential(
                    nn.Linear(8, 16),
                    nn.ReLU(),
                    nn.Linear(16, 32),
                    nn.ReLU(),
                    nn.Linear(32, input_dim)
                )
            
            def forward(self, x):
                encoded = self.encoder(x)
                decoded = self.decoder(encoded)
                return decoded
        
        return SimpleAutoencoder(input_dim)
    
    def _create_simple_lstm(self, input_size: int, hidden_size: int, num_layers: int) -> nn.Module:
        """Create a simple LSTM as fallback."""
        class SimpleLSTM(nn.Module):
            def __init__(self, input_size, hidden_size, num_layers):
                super().__init__()
                self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
                self.fc = nn.Linear(hidden_size, 1)
            
            def forward(self, x):
                out, _ = self.lstm(x)
                out = self.fc(out[:, -1, :])  # Take last output
                return out
        
        return SimpleLSTM(input_size, hidden_size, num_layers)
    
    def _simple_train(self, model: nn.Module, train_loader: DataLoader, val_loader: DataLoader, epochs: int = 5) -> Dict:
        """Simple training function as fallback."""
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        criterion = nn.MSELoss()
        
        train_losses = []
        val_losses = []
        
        for epoch in range(epochs):
            # Training
            model.train()
            train_loss = 0
            for batch_x, batch_y in train_loader:
                optimizer.zero_grad()
                output = model(batch_x)
                loss = criterion(output, batch_y)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            
            # Validation
            model.eval()
            val_loss = 0
            with torch.no_grad():
                for batch_x, batch_y in val_loader:
                    output = model(batch_x)
                    loss = criterion(output, batch_y)
                    val_loss += loss.item()
            
            avg_train_loss = train_loss / len(train_loader)
            avg_val_loss = val_loss / len(val_loader)
            
            train_losses.append(avg_train_loss)
            val_losses.append(avg_val_loss)
            
            logger.info(f"Epoch {epoch+1}/{epochs}, Train Loss: {avg_train_loss:.4f}, Val Loss: {avg_val_loss:.4f}")
        
        return {
            'train_loss': train_losses,
            'val_loss': val_losses,
            'epochs': epochs
        }
    
    def prepare_data(self, 
                    data: np.ndarray, 
                    labels: np.ndarray = None,
                    test_size: float = 0.2) -> Dict[str, Any]:
        """
        Prepare data for training by creating sliding windows.
        
        Args:
            data: Time series data
            labels: Anomaly labels (optional)
            test_size: Fraction of data for testing
            
        Returns:
            Dictionary with prepared datasets
        """
        # Normalize data
        scaler = StandardScaler()
        data_normalized = scaler.fit_transform(data.reshape(-1, 1)).flatten()
        
        # Create sliding windows
        windows = []
        window_labels = []
        
        for i in range(len(data_normalized) - self.window_size + 1):
            window = data_normalized[i:i + self.window_size]
            windows.append(window)
            
            if labels is not None:
                # Label window as anomalous if any point in window is anomalous
                window_label = int(np.any(labels[i:i + self.window_size]))
                window_labels.append(window_label)
        
        windows = np.array(windows)
        
        # Split data
        if labels is not None:
            window_labels = np.array(window_labels)
            X_train, X_test, y_train, y_test = train_test_split(
                windows, window_labels, test_size=test_size, random_state=self.random_seed
            )
        else:
            # For unsupervised training, use all data for training
            split_idx = int(len(windows) * (1 - test_size))
            X_train = windows[:split_idx]
            X_test = windows[split_idx:]
            y_train = None
            y_test = None
        
        return {
            'X_train': X_train,
            'X_test': X_test,
            'y_train': y_train,
            'y_test': y_test,
            'scaler': scaler,
            'original_data': data,
            'original_labels': labels
        }
    
    def prepare_lstm_data(self, 
                         data: np.ndarray,
                         labels: np.ndarray = None,
                         prediction_steps: int = 1,
                         test_size: float = 0.2) -> Dict[str, Any]:
        """
        Prepare data specifically for LSTM training (sequence prediction).
        
        Args:
            data: Time series data
            labels: Anomaly labels (optional)
            prediction_steps: Number of steps to predict ahead
            test_size: Fraction of data for testing
            
        Returns:
            Dictionary with prepared datasets
        """
        # Normalize data
        scaler = StandardScaler()
        data_normalized = scaler.fit_transform(data.reshape(-1, 1)).flatten()
        
        # Create sequences for LSTM
        X, y = [], []
        
        for i in range(len(data_normalized) - self.window_size - prediction_steps + 1):
            # Input sequence
            seq_x = data_normalized[i:i + self.window_size]
            # Target (next value(s))
            seq_y = data_normalized[i + self.window_size:i + self.window_size + prediction_steps]
            
            X.append(seq_x)
            y.append(seq_y)
        
        X = np.array(X)
        y = np.array(y)
        
        # Reshape for LSTM (batch_size, seq_len, features)
        X = X.reshape(X.shape[0], X.shape[1], 1)
        
        # Split data
        split_idx = int(len(X) * (1 - test_size))
        X_train = X[:split_idx]
        X_test = X[split_idx:]
        y_train = y[:split_idx]
        y_test = y[split_idx:]
        
        return {
            'X_train': X_train,
            'X_test': X_test,
            'y_train': y_train,
            'y_test': y_test,
            'scaler': scaler,
            'original_data': data,
            'original_labels': labels
        }
    
    def train_autoencoder_model(self, 
                               data_dict: Dict[str, Any],
                               model_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Train an autoencoder model.
        
        Args:
            data_dict: Prepared data dictionary
            model_config: Model configuration
            
        Returns:
            Training results
        """
        if model_config is None:
            model_config = {
                'model_type': 'standard',
                'input_dim': self.window_size,
                'hidden_dims': [32, 16, 8],
                'latent_dim': 4,
                'dropout_rate': 0.1
            }
        
        # Create model
        try:
            model = create_autoencoder(**model_config)
        except Exception as e:
            logger.error(f"Error creating autoencoder: {str(e)}")
            # Create a simple fallback model
            model = self._create_simple_autoencoder(model_config['input_dim'])
            logger.warning("Using fallback autoencoder model")
        
        # Prepare data loaders
        X_train = torch.FloatTensor(data_dict['X_train'])
        X_test = torch.FloatTensor(data_dict['X_test'])
        
        train_dataset = TensorDataset(X_train, X_train)  # Autoencoder: input = target
        test_dataset = TensorDataset(X_test, X_test)
        
        train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
        test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)
        
        # Train model
        try:
            history = train_autoencoder(
                model=model,
                train_loader=train_loader,
                val_loader=test_loader,
                epochs=100,
                learning_rate=0.001,
                device=self.device
            )
        except Exception as e:
            logger.error(f"Error in train_autoencoder: {str(e)}")
            logger.info("Falling back to simple training")
            # Use simple training as fallback
            history = self._simple_train(model, train_loader, test_loader, epochs=5)
        
        # Evaluate model
        evaluation = self.evaluate_autoencoder(model, data_dict)
        
        return {
            'model': model,
            'history': history,
            'evaluation': evaluation,
            'config': model_config,
            'scaler': data_dict['scaler']
        }
    
    def train_lstm_model(self,
                        data_dict: Dict[str, Any],
                        model_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Train an LSTM model.
        
        Args:
            data_dict: Prepared data dictionary
            model_config: Model configuration
            
        Returns:
            Training results
        """
        if model_config is None:
            model_config = {
                'model_type': 'standard',
                'input_size': 1,
                'hidden_size': 64,
                'num_layers': 2,
                'output_size': 1,
                'dropout': 0.2
            }
        
        # Create model
        try:
            model = create_lstm_model(**model_config)
        except Exception as e:
            logger.error(f"Error creating LSTM: {str(e)}")
            # Create a simple fallback model
            model = self._create_simple_lstm(
                model_config['input_size'], 
                model_config['hidden_size'], 
                model_config['num_layers']
            )
            logger.warning("Using fallback LSTM model")
        
        # Prepare data loaders
        X_train = torch.FloatTensor(data_dict['X_train'])
        X_test = torch.FloatTensor(data_dict['X_test'])
        y_train = torch.FloatTensor(data_dict['y_train'])
        y_test = torch.FloatTensor(data_dict['y_test'])
        
        train_dataset = TensorDataset(X_train, y_train)
        test_dataset = TensorDataset(X_test, y_test)
        
        train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
        test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)
        
        # Train model
        try:
            history = train_lstm_model(
                model=model,
                train_loader=train_loader,
                val_loader=test_loader,
                epochs=100,
                learning_rate=0.001,
                device=self.device
            )
        except Exception as e:
            logger.error(f"Error in train_lstm_model: {str(e)}")
            logger.info("Falling back to simple training")
            # Use simple training as fallback
            history = self._simple_train(model, train_loader, test_loader, epochs=5)
        
        # Evaluate model
        evaluation = self.evaluate_lstm(model, data_dict)
        
        return {
            'model': model,
            'history': history,
            'evaluation': evaluation,
            'config': model_config,
            'scaler': data_dict['scaler']
        }
    
    def evaluate_autoencoder(self, 
                           model: nn.Module, 
                           data_dict: Dict[str, Any],
                           threshold_percentile: float = 95) -> Dict[str, float]:
        """
        Evaluate autoencoder model performance.
        
        Args:
            model: Trained autoencoder model
            data_dict: Data dictionary with test data
            threshold_percentile: Percentile for anomaly threshold
            
        Returns:
            Evaluation metrics
        """
        model.eval()
        
        # Get test data
        X_test = torch.FloatTensor(data_dict['X_test'])
        
        # Compute anomaly scores
        with torch.no_grad():
            anomaly_scores = model.compute_anomaly_score(X_test).numpy()
        
        # Set threshold based on training data scores
        X_train = torch.FloatTensor(data_dict['X_train'])
        with torch.no_grad():
            train_scores = model.compute_anomaly_score(X_train).numpy()
        
        threshold = np.percentile(train_scores, threshold_percentile)
        
        # If we have labels, compute classification metrics
        if data_dict['y_test'] is not None:
            y_true = data_dict['y_test']
            y_pred = (anomaly_scores > threshold).astype(int)
            
            precision = precision_score(y_true, y_pred, zero_division=0)
            recall = recall_score(y_true, y_pred, zero_division=0)
            f1 = f1_score(y_true, y_pred, zero_division=0)
            
            try:
                auc = roc_auc_score(y_true, anomaly_scores)
            except ValueError:
                auc = 0.0
            
            return {
                'threshold': float(threshold),
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1),
                'auc_roc': float(auc),
                'mean_anomaly_score': float(np.mean(anomaly_scores)),
                'std_anomaly_score': float(np.std(anomaly_scores))
            }
        else:
            return {
                'threshold': float(threshold),
                'mean_anomaly_score': float(np.mean(anomaly_scores)),
                'std_anomaly_score': float(np.std(anomaly_scores))
            }
    
    def evaluate_lstm(self,
                     model: nn.Module,
                     data_dict: Dict[str, Any],
                     threshold_percentile: float = 95) -> Dict[str, float]:
        """
        Evaluate LSTM model performance.
        
        Args:
            model: Trained LSTM model
            data_dict: Data dictionary with test data
            threshold_percentile: Percentile for anomaly threshold
            
        Returns:
            Evaluation metrics
        """
        model.eval()
        
        # Get test data
        X_test = torch.FloatTensor(data_dict['X_test'])
        y_test = torch.FloatTensor(data_dict['y_test'])
        
        # Compute prediction errors (anomaly scores)
        with torch.no_grad():
            if hasattr(model, 'compute_anomaly_score'):
                anomaly_scores = model.compute_anomaly_score(X_test, y_test).numpy()
            else:
                # Fallback: compute MSE manually
                predictions = model(X_test)
                if predictions.dim() > y_test.dim():
                    predictions = predictions.squeeze(-1)
                mse = torch.mean((predictions - y_test) ** 2, dim=1)
                anomaly_scores = mse.numpy()
        
        # Set threshold based on training data
        X_train = torch.FloatTensor(data_dict['X_train'])
        y_train = torch.FloatTensor(data_dict['y_train'])
        
        with torch.no_grad():
            if hasattr(model, 'compute_anomaly_score'):
                train_scores = model.compute_anomaly_score(X_train, y_train).numpy()
            else:
                predictions = model(X_train)
                if predictions.dim() > y_train.dim():
                    predictions = predictions.squeeze(-1)
                mse = torch.mean((predictions - y_train) ** 2, dim=1)
                train_scores = mse.numpy()
        
        threshold = np.percentile(train_scores, threshold_percentile)
        
        return {
            'threshold': float(threshold),
            'mean_anomaly_score': float(np.mean(anomaly_scores)),
            'std_anomaly_score': float(np.std(anomaly_scores)),
            'mean_prediction_error': float(np.mean(anomaly_scores))
        }
    
    def save_model(self, 
                  model_results: Dict[str, Any],
                  model_name: str,
                  save_dir: str = "ml_service/models/saved") -> str:
        """
        Save trained model and associated artifacts.
        
        Args:
            model_results: Results from training
            model_name: Name for the saved model
            save_dir: Directory to save model
            
        Returns:
            Path to saved model
        """
        os.makedirs(save_dir, exist_ok=True)
        
        # Save model state dict
        model_path = os.path.join(save_dir, f"{model_name}.pth")
        torch.save(model_results['model'].state_dict(), model_path)
        
        # Save model configuration and metadata
        metadata = {
            'config': model_results['config'],
            'evaluation': model_results['evaluation'],
            'window_size': self.window_size,
            'device': self.device,
            'model_class': model_results['model'].__class__.__name__
        }
        
        metadata_path = os.path.join(save_dir, f"{model_name}_metadata.pkl")
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        
        # Save scaler
        scaler_path = os.path.join(save_dir, f"{model_name}_scaler.pkl")
        with open(scaler_path, 'wb') as f:
            pickle.dump(model_results['scaler'], f)
        
        logger.info(f"Model saved to {model_path}")
        return model_path


def train_models_from_synthetic_data():
    """
    Train models using synthetic data.
    """
    # Generate synthetic data
    generator = SensorDataGenerator(seed=42)
    device_data = generator.generate_device_data(
        device_type='temperature',
        duration_hours=168,  # 1 week
        sampling_rate=1.0,
        anomaly_rate=0.05
    )
    
    # Initialize trainer
    trainer = AnomalyDetectionTrainer(window_size=50, device='cpu')
    
    # Prepare data for autoencoder
    ae_data = trainer.prepare_data(
        data=device_data['values'],
        labels=device_data['labels']
    )
    
    # Train autoencoder
    logger.info("Training autoencoder...")
    ae_results = trainer.train_autoencoder_model(ae_data)
    
    # Save autoencoder
    ae_path = trainer.save_model(ae_results, "temperature_autoencoder")
    
    # Prepare data for LSTM
    lstm_data = trainer.prepare_lstm_data(
        data=device_data['values'],
        labels=device_data['labels']
    )
    
    # Train LSTM
    logger.info("Training LSTM...")
    lstm_results = trainer.train_lstm_model(lstm_data)
    
    # Save LSTM
    lstm_path = trainer.save_model(lstm_results, "temperature_lstm")
    
    logger.info("Training completed!")
    logger.info(f"Autoencoder evaluation: {ae_results['evaluation']}")
    logger.info(f"LSTM evaluation: {lstm_results['evaluation']}")
    
    return ae_results, lstm_results


def main():
    """Main training function."""
    parser = argparse.ArgumentParser(description='Train anomaly detection models')
    parser.add_argument('--device', type=str, default='cpu', help='Device to train on')
    parser.add_argument('--window-size', type=int, default=50, help='Window size for training')
    parser.add_argument('--epochs', type=int, default=100, help='Number of training epochs')
    parser.add_argument('--model-type', type=str, default='both', 
                       choices=['autoencoder', 'lstm', 'both'], help='Type of model to train')
    
    args = parser.parse_args()
    
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Train models
    if args.model_type in ['autoencoder', 'both']:
        logger.info("Training autoencoder models...")
        
    if args.model_type in ['lstm', 'both']:
        logger.info("Training LSTM models...")
    
    # For now, use synthetic data
    train_models_from_synthetic_data()


if __name__ == "__main__":
    main()
