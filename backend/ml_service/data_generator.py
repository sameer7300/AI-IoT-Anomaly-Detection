"""
Synthetic data generator for testing anomaly detection models.
Generates realistic sensor data with controllable anomalies.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import random
import logging

logger = logging.getLogger('anomaly_detection')


class SensorDataGenerator:
    """
    Generates synthetic sensor data with various patterns and anomalies.
    """
    
    def __init__(self, seed: int = 42):
        """Initialize the data generator with a random seed."""
        np.random.seed(seed)
        random.seed(seed)
        self.seed = seed
    
    def generate_normal_pattern(self, 
                              length: int,
                              base_value: float = 20.0,
                              amplitude: float = 5.0,
                              frequency: float = 0.1,
                              noise_level: float = 0.5,
                              trend: float = 0.0) -> np.ndarray:
        """
        Generate normal sensor data with sinusoidal pattern.
        
        Args:
            length: Number of data points
            base_value: Base value around which data oscillates
            amplitude: Amplitude of oscillation
            frequency: Frequency of oscillation
            noise_level: Standard deviation of noise
            trend: Linear trend (slope)
            
        Returns:
            Generated time series data
        """
        t = np.arange(length)
        
        # Sinusoidal pattern
        signal = base_value + amplitude * np.sin(2 * np.pi * frequency * t)
        
        # Add linear trend
        signal += trend * t
        
        # Add noise
        noise = np.random.normal(0, noise_level, length)
        signal += noise
        
        return signal
    
    def inject_point_anomalies(self, 
                             data: np.ndarray,
                             anomaly_rate: float = 0.05,
                             anomaly_factor: float = 3.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Inject point anomalies into the data.
        
        Args:
            data: Original time series data
            anomaly_rate: Fraction of points to make anomalous
            anomaly_factor: How much to multiply anomalous points
            
        Returns:
            Modified data and anomaly labels (1 for anomaly, 0 for normal)
        """
        data_copy = data.copy()
        labels = np.zeros(len(data), dtype=int)
        
        # Select random indices for anomalies
        num_anomalies = int(len(data) * anomaly_rate)
        anomaly_indices = np.random.choice(len(data), num_anomalies, replace=False)
        
        for idx in anomaly_indices:
            # Randomly decide to spike up or down
            direction = np.random.choice([-1, 1])
            data_copy[idx] *= (1 + direction * anomaly_factor)
            labels[idx] = 1
        
        return data_copy, labels
    
    def inject_contextual_anomalies(self,
                                  data: np.ndarray,
                                  window_size: int = 10,
                                  anomaly_rate: float = 0.03) -> Tuple[np.ndarray, np.ndarray]:
        """
        Inject contextual anomalies (values normal globally but anomalous in context).
        
        Args:
            data: Original time series data
            window_size: Size of context window
            anomaly_rate: Fraction of windows to make anomalous
            
        Returns:
            Modified data and anomaly labels
        """
        data_copy = data.copy()
        labels = np.zeros(len(data), dtype=int)
        
        num_windows = len(data) - window_size + 1
        num_anomalous_windows = int(num_windows * anomaly_rate)
        
        # Select random windows for anomalies
        anomalous_windows = np.random.choice(num_windows, num_anomalous_windows, replace=False)
        
        for window_start in anomalous_windows:
            window_end = window_start + window_size
            
            # Get context (surrounding data)
            context_start = max(0, window_start - window_size)
            context_end = min(len(data), window_end + window_size)
            context_data = data[context_start:context_end]
            
            # Calculate expected value based on context
            expected_mean = np.mean(context_data)
            expected_std = np.std(context_data)
            
            # Replace window with values that are contextually anomalous
            for i in range(window_start, window_end):
                # Generate value that's normal globally but anomalous locally
                global_mean = np.mean(data)
                global_std = np.std(data)
                
                # Value from global distribution but far from local expectation
                anomalous_value = np.random.normal(global_mean, global_std)
                while abs(anomalous_value - expected_mean) < 2 * expected_std:
                    anomalous_value = np.random.normal(global_mean, global_std)
                
                data_copy[i] = anomalous_value
                labels[i] = 1
        
        return data_copy, labels
    
    def inject_collective_anomalies(self,
                                  data: np.ndarray,
                                  anomaly_length: int = 20,
                                  num_anomalies: int = 2) -> Tuple[np.ndarray, np.ndarray]:
        """
        Inject collective anomalies (subsequences that are anomalous as a group).
        
        Args:
            data: Original time series data
            anomaly_length: Length of each anomalous subsequence
            num_anomalies: Number of anomalous subsequences
            
        Returns:
            Modified data and anomaly labels
        """
        data_copy = data.copy()
        labels = np.zeros(len(data), dtype=int)
        
        for _ in range(num_anomalies):
            # Select random start position
            max_start = len(data) - anomaly_length
            if max_start <= 0:
                continue
                
            start_idx = np.random.randint(0, max_start)
            end_idx = start_idx + anomaly_length
            
            # Choose type of collective anomaly
            anomaly_type = np.random.choice(['shift', 'trend', 'variance'])
            
            if anomaly_type == 'shift':
                # Level shift
                shift = np.random.normal(0, np.std(data))
                data_copy[start_idx:end_idx] += shift
                
            elif anomaly_type == 'trend':
                # Trend change
                trend_values = np.linspace(0, np.random.normal(0, np.std(data)), anomaly_length)
                data_copy[start_idx:end_idx] += trend_values
                
            elif anomaly_type == 'variance':
                # Variance change
                variance_factor = np.random.uniform(2, 5)
                segment_mean = np.mean(data_copy[start_idx:end_idx])
                data_copy[start_idx:end_idx] = segment_mean + variance_factor * (data_copy[start_idx:end_idx] - segment_mean)
            
            labels[start_idx:end_idx] = 1
        
        return data_copy, labels
    
    def generate_multivariate_data(self,
                                 length: int,
                                 num_sensors: int = 3,
                                 correlation_matrix: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Generate correlated multivariate sensor data.
        
        Args:
            length: Number of time points
            num_sensors: Number of sensors
            correlation_matrix: Correlation matrix between sensors
            
        Returns:
            Multivariate time series data of shape (length, num_sensors)
        """
        if correlation_matrix is None:
            # Generate random correlation matrix
            correlation_matrix = self._generate_correlation_matrix(num_sensors)
        
        # Generate independent time series for each sensor
        independent_series = []
        for i in range(num_sensors):
            base_value = np.random.uniform(10, 30)
            amplitude = np.random.uniform(2, 8)
            frequency = np.random.uniform(0.05, 0.2)
            noise_level = np.random.uniform(0.2, 1.0)
            
            series = self.generate_normal_pattern(
                length=length,
                base_value=base_value,
                amplitude=amplitude,
                frequency=frequency,
                noise_level=noise_level
            )
            independent_series.append(series)
        
        independent_data = np.array(independent_series).T  # Shape: (length, num_sensors)
        
        # Apply correlation
        L = np.linalg.cholesky(correlation_matrix)
        correlated_data = independent_data @ L.T
        
        return correlated_data
    
    def _generate_correlation_matrix(self, size: int) -> np.ndarray:
        """Generate a random positive definite correlation matrix."""
        # Generate random matrix
        A = np.random.randn(size, size)
        # Make it positive definite
        correlation_matrix = A @ A.T
        # Normalize to correlation matrix
        D = np.sqrt(np.diag(correlation_matrix))
        correlation_matrix = correlation_matrix / np.outer(D, D)
        return correlation_matrix
    
    def generate_device_data(self,
                           device_type: str,
                           duration_hours: int = 24,
                           sampling_rate: float = 1.0,
                           anomaly_rate: float = 0.05) -> Dict:
        """
        Generate realistic data for a specific device type.
        
        Args:
            device_type: Type of device ('temperature', 'vibration', etc.)
            duration_hours: Duration of data in hours
            sampling_rate: Samples per second
            anomaly_rate: Fraction of data points that are anomalous
            
        Returns:
            Dictionary with generated data and metadata
        """
        # Calculate number of data points
        total_seconds = duration_hours * 3600
        num_points = int(total_seconds * sampling_rate)
        
        # Generate timestamps
        start_time = datetime.now() - timedelta(hours=duration_hours)
        timestamps = [start_time + timedelta(seconds=i/sampling_rate) for i in range(num_points)]
        
        # Device-specific parameters
        device_params = self._get_device_parameters(device_type)
        
        # Generate base data
        data = self.generate_normal_pattern(
            length=num_points,
            **device_params
        )
        
        # Inject anomalies
        data_with_anomalies, labels = self.inject_mixed_anomalies(data, anomaly_rate)
        
        return {
            'device_type': device_type,
            'timestamps': timestamps,
            'values': data_with_anomalies,
            'labels': labels,
            'normal_data': data,
            'sampling_rate': sampling_rate,
            'duration_hours': duration_hours,
            'anomaly_rate': anomaly_rate,
            'parameters': device_params
        }
    
    def _get_device_parameters(self, device_type: str) -> Dict:
        """Get realistic parameters for different device types."""
        params = {
            'temperature': {
                'base_value': 22.0,
                'amplitude': 3.0,
                'frequency': 1/3600,  # Daily cycle
                'noise_level': 0.5,
                'trend': 0.0
            },
            'vibration': {
                'base_value': 0.1,
                'amplitude': 0.05,
                'frequency': 0.5,  # Higher frequency
                'noise_level': 0.02,
                'trend': 0.0
            },
            'pressure': {
                'base_value': 101.3,
                'amplitude': 2.0,
                'frequency': 1/7200,  # Semi-daily cycle
                'noise_level': 0.3,
                'trend': 0.0
            },
            'humidity': {
                'base_value': 45.0,
                'amplitude': 10.0,
                'frequency': 1/3600,  # Daily cycle
                'noise_level': 2.0,
                'trend': 0.0
            },
            'accelerometer': {
                'base_value': 0.0,
                'amplitude': 1.0,
                'frequency': 2.0,  # Higher frequency
                'noise_level': 0.1,
                'trend': 0.0
            }
        }
        
        return params.get(device_type, params['temperature'])
    
    def inject_mixed_anomalies(self,
                             data: np.ndarray,
                             total_anomaly_rate: float = 0.05) -> Tuple[np.ndarray, np.ndarray]:
        """
        Inject a mix of different types of anomalies.
        
        Args:
            data: Original time series data
            total_anomaly_rate: Total fraction of anomalous data points
            
        Returns:
            Modified data and anomaly labels
        """
        data_copy = data.copy()
        labels = np.zeros(len(data), dtype=int)
        
        # Distribute anomaly rate among different types
        point_rate = total_anomaly_rate * 0.6
        contextual_rate = total_anomaly_rate * 0.2
        collective_rate = total_anomaly_rate * 0.2
        
        # Inject point anomalies
        data_copy, point_labels = self.inject_point_anomalies(
            data_copy, anomaly_rate=point_rate
        )
        labels = np.logical_or(labels, point_labels)
        
        # Inject contextual anomalies
        data_copy, contextual_labels = self.inject_contextual_anomalies(
            data_copy, anomaly_rate=contextual_rate
        )
        labels = np.logical_or(labels, contextual_labels)
        
        # Inject collective anomalies
        num_collective = max(1, int(len(data) * collective_rate / 20))
        data_copy, collective_labels = self.inject_collective_anomalies(
            data_copy, num_anomalies=num_collective
        )
        labels = np.logical_or(labels, collective_labels)
        
        return data_copy, labels.astype(int)
    
    def generate_training_dataset(self,
                                num_devices: int = 10,
                                duration_hours: int = 168,  # 1 week
                                device_types: List[str] = None) -> List[Dict]:
        """
        Generate a complete training dataset with multiple devices.
        
        Args:
            num_devices: Number of devices to simulate
            duration_hours: Duration of data for each device
            device_types: List of device types to use
            
        Returns:
            List of device data dictionaries
        """
        if device_types is None:
            device_types = ['temperature', 'vibration', 'pressure', 'humidity', 'accelerometer']
        
        dataset = []
        
        for i in range(num_devices):
            device_type = np.random.choice(device_types)
            sampling_rate = np.random.uniform(0.1, 2.0)  # Random sampling rate
            anomaly_rate = np.random.uniform(0.02, 0.08)  # Random anomaly rate
            
            device_data = self.generate_device_data(
                device_type=device_type,
                duration_hours=duration_hours,
                sampling_rate=sampling_rate,
                anomaly_rate=anomaly_rate
            )
            
            device_data['device_id'] = f"device_{i:03d}"
            device_data['device_name'] = f"{device_type.title()} Sensor {i+1}"
            
            dataset.append(device_data)
            
            logger.info(f"Generated data for {device_data['device_name']}: "
                       f"{len(device_data['values'])} points, "
                       f"{np.sum(device_data['labels'])} anomalies")
        
        return dataset
    
    def save_dataset_to_csv(self, dataset: List[Dict], output_dir: str = "datasets"):
        """Save generated dataset to CSV files."""
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        for device_data in dataset:
            device_id = device_data['device_id']
            
            # Create DataFrame
            df = pd.DataFrame({
                'timestamp': device_data['timestamps'],
                'value': device_data['values'],
                'label': device_data['labels'],
                'device_type': device_data['device_type'],
                'device_id': device_id
            })
            
            # Save to CSV
            filename = os.path.join(output_dir, f"{device_id}.csv")
            df.to_csv(filename, index=False)
            
            logger.info(f"Saved {device_id} data to {filename}")


# Example usage and testing functions
def generate_sample_data():
    """Generate sample data for testing."""
    generator = SensorDataGenerator(seed=42)
    
    # Generate data for a single device
    device_data = generator.generate_device_data(
        device_type='temperature',
        duration_hours=24,
        sampling_rate=1.0,
        anomaly_rate=0.05
    )
    
    print(f"Generated {len(device_data['values'])} data points")
    print(f"Anomalies: {np.sum(device_data['labels'])}")
    print(f"Anomaly rate: {np.mean(device_data['labels']):.3f}")
    
    return device_data


def generate_training_data():
    """Generate training dataset."""
    generator = SensorDataGenerator(seed=42)
    
    # Generate dataset
    dataset = generator.generate_training_dataset(
        num_devices=5,
        duration_hours=48,  # 2 days
        device_types=['temperature', 'vibration', 'pressure']
    )
    
    # Save to CSV
    generator.save_dataset_to_csv(dataset, "ml/datasets")
    
    return dataset


if __name__ == "__main__":
    # Generate sample data
    sample_data = generate_sample_data()
    
    # Generate training dataset
    training_data = generate_training_data()
    
    print("Data generation completed!")
