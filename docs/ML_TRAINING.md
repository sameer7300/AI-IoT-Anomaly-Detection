# 🤖 Machine Learning Model Training Guide

## Overview

This guide covers training, evaluating, and deploying machine learning models for anomaly detection in the IoT platform.

## 🎯 Model Architecture

### Current Models

1. **Statistical Detector** (Active)
   - Threshold-based anomaly detection
   - Real-time processing
   - No training required

2. **PyTorch Autoencoder** (Implemented)
   - Reconstruction-based anomaly detection
   - Unsupervised learning
   - Suitable for pattern recognition

3. **LSTM Predictor** (Planned)
   - Time-series prediction
   - Sequence-based anomalies
   - Temporal pattern detection

## 📊 Data Pipeline

### Data Collection

The platform collects sensor data in real-time:

```python
# Sensor data structure
{
    "device_id": "uuid",
    "metric_name": "accelerometer_x",
    "value": 2.5,
    "timestamp": "2025-01-20T00:00:00Z",
    "metadata": {
        "unit": "m/s²",
        "accuracy": "high"
    }
}
```

### Supported Metrics

**Phone Sensors:**
- `accelerometer_x`, `accelerometer_y`, `accelerometer_z`
- `battery_level`
- `phone_temperature`
- `signal_strength`
- `step_count`
- `memory_usage`

**Industrial Sensors:**
- `temperature`
- `vibration`
- `pressure`
- `humidity`
- `power_consumption`

## 🔧 Statistical Detector

### Configuration

Located in `apps/anomalies/simple_detector.py`:

```python
sensor_ranges = {
    'accelerometer_x': {
        'min': -2.0, 
        'max': 2.0, 
        'anomaly_threshold': 3.0
    },
    'battery_level': {
        'min': 10.0, 
        'max': 100.0, 
        'anomaly_threshold': 5.0
    },
    'phone_temperature': {
        'min': 20.0, 
        'max': 45.0, 
        'anomaly_threshold': 50.0
    }
}
```

### Customization

1. **Adjust Thresholds**
```python
# Modify thresholds based on your use case
detector.sensor_ranges['accelerometer_x']['anomaly_threshold'] = 4.0
```

2. **Add New Sensors**
```python
detector.sensor_ranges['new_sensor'] = {
    'min': 0.0,
    'max': 100.0,
    'anomaly_threshold': 120.0
}
```

## 🧠 PyTorch Autoencoder

### Architecture

```python
class PhoneAnomalyAutoencoder(nn.Module):
    def __init__(self, input_size=8, hidden_size=4):
        super().__init__()
        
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
```

### Training Process

1. **Data Preparation**
```python
def get_training_data(device, hours=48):
    """Get recent sensor data for training."""
    since = timezone.now() - timedelta(hours=hours)
    
    readings = SensorReading.objects.filter(
        device=device,
        timestamp__gte=since,
        metric_name__in=sensor_order
    ).order_by('timestamp')
    
    # Group by timestamp and create feature vectors
    return process_readings_to_features(readings)
```

2. **Training Loop**
```python
def train_model(self, device, epochs=50):
    """Train the autoencoder on recent normal data."""
    
    # Get and normalize data
    data = self.get_recent_data(device, hours=48)
    normalized_data = self.normalize_data(data)
    X = torch.FloatTensor(normalized_data)
    
    # Training setup
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
    
    # Training loop
    self.model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        reconstructed = self.model(X)
        loss = criterion(reconstructed, X)
        loss.backward()
        optimizer.step()
        
        if epoch % 10 == 0:
            logger.info(f"Epoch {epoch}, Loss: {loss.item():.4f}")
```

3. **Anomaly Detection**
```python
def detect_anomaly(self, reading):
    """Detect anomaly using reconstruction error."""
    
    # Get recent context
    recent_data = self.get_recent_data(reading.device, hours=1)
    normalized_data = self.normalize_data(recent_data[-5:])
    X = torch.FloatTensor(normalized_data)
    
    # Calculate reconstruction error
    self.model.eval()
    with torch.no_grad():
        reconstructed = self.model(X)
        error = nn.MSELoss()(reconstructed[-1], X[-1]).item()
        
        if error > self.anomaly_threshold:
            return {
                'is_anomaly': True,
                'confidence': min(error / self.anomaly_threshold, 1.0),
                'reconstruction_error': error,
                'anomaly_type': 'ml_reconstruction_error'
            }
    
    return {'is_anomaly': False, 'reconstruction_error': error}
```

## 📈 Model Training Commands

### Manual Training

```bash
# Train models for all devices
python manage.py train_models

# Train for specific device
python manage.py train_models --device-id uuid-here

# Train specific model type
python manage.py train_models --model-type autoencoder
```

### Automated Training

```python
# Schedule periodic retraining
from celery import Celery
from celery.schedules import crontab

app = Celery('anomaly_detection')

@app.task
def retrain_models():
    """Retrain models daily."""
    from apps.anomalies.ml_training import train_all_models
    train_all_models()

# Schedule daily at 2 AM
app.conf.beat_schedule = {
    'retrain-models': {
        'task': 'retrain_models',
        'schedule': crontab(hour=2, minute=0),
    },
}
```

## 🔍 Model Evaluation

### Metrics

1. **Reconstruction Error Distribution**
```python
def evaluate_reconstruction_errors(model, test_data):
    """Evaluate reconstruction errors on test data."""
    errors = []
    
    model.eval()
    with torch.no_grad():
        for batch in test_data:
            reconstructed = model(batch)
            error = nn.MSELoss(reduction='none')(reconstructed, batch)
            errors.extend(error.mean(dim=1).tolist())
    
    return {
        'mean_error': np.mean(errors),
        'std_error': np.std(errors),
        'percentiles': np.percentile(errors, [90, 95, 99])
    }
```

2. **Anomaly Detection Performance**
```python
def evaluate_anomaly_detection(model, labeled_data):
    """Evaluate anomaly detection performance."""
    y_true = []
    y_scores = []
    
    for data, label in labeled_data:
        score = model.get_anomaly_score(data)
        y_true.append(label)
        y_scores.append(score)
    
    from sklearn.metrics import roc_auc_score, precision_recall_curve
    
    auc = roc_auc_score(y_true, y_scores)
    precision, recall, _ = precision_recall_curve(y_true, y_scores)
    
    return {
        'auc_roc': auc,
        'avg_precision': np.mean(precision),
        'avg_recall': np.mean(recall)
    }
```

### Threshold Tuning

```python
def tune_threshold(model, validation_data, target_fpr=0.05):
    """Tune anomaly threshold for target false positive rate."""
    
    # Get reconstruction errors for normal data
    normal_errors = []
    for data in validation_data['normal']:
        error = model.get_reconstruction_error(data)
        normal_errors.append(error)
    
    # Set threshold at target percentile
    threshold = np.percentile(normal_errors, (1 - target_fpr) * 100)
    model.anomaly_threshold = threshold
    
    return threshold
```

## 🚀 Advanced Models

### LSTM Time Series Predictor

```python
class LSTMAnomalyDetector(nn.Module):
    def __init__(self, input_size, hidden_size=64, num_layers=2):
        super().__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size, 
            hidden_size, 
            num_layers, 
            batch_first=True,
            dropout=0.2
        )
        self.fc = nn.Linear(hidden_size, input_size)
        
    def forward(self, x):
        # x shape: (batch, sequence, features)
        lstm_out, _ = self.lstm(x)
        prediction = self.fc(lstm_out[:, -1, :])  # Last timestep
        return prediction
```

### Ensemble Model

```python
class EnsembleAnomalyDetector:
    def __init__(self):
        self.models = {
            'autoencoder': AutoencoderDetector(),
            'lstm': LSTMDetector(),
            'statistical': StatisticalDetector()
        }
        self.weights = {'autoencoder': 0.4, 'lstm': 0.4, 'statistical': 0.2}
    
    def detect_anomaly(self, data):
        """Ensemble prediction."""
        scores = {}
        
        for name, model in self.models.items():
            scores[name] = model.get_anomaly_score(data)
        
        # Weighted average
        ensemble_score = sum(
            scores[name] * self.weights[name] 
            for name in scores
        )
        
        return {
            'ensemble_score': ensemble_score,
            'individual_scores': scores,
            'is_anomaly': ensemble_score > self.threshold
        }
```

## 📊 Data Preprocessing

### Feature Engineering

```python
def create_features(readings, window_size=10):
    """Create features from raw sensor readings."""
    
    features = []
    
    for i in range(len(readings) - window_size + 1):
        window = readings[i:i + window_size]
        
        # Statistical features
        feature_vector = {
            'mean': np.mean(window),
            'std': np.std(window),
            'min': np.min(window),
            'max': np.max(window),
            'median': np.median(window),
            'skewness': scipy.stats.skew(window),
            'kurtosis': scipy.stats.kurtosis(window)
        }
        
        # Frequency domain features
        fft = np.fft.fft(window)
        feature_vector.update({
            'dominant_freq': np.argmax(np.abs(fft)),
            'spectral_energy': np.sum(np.abs(fft) ** 2)
        })
        
        features.append(list(feature_vector.values()))
    
    return np.array(features)
```

### Data Augmentation

```python
def augment_data(data, noise_level=0.01):
    """Add noise for data augmentation."""
    
    augmented = []
    
    for sample in data:
        # Original sample
        augmented.append(sample)
        
        # Add Gaussian noise
        noisy = sample + np.random.normal(0, noise_level, sample.shape)
        augmented.append(noisy)
        
        # Time shift
        shift = np.random.randint(-2, 3)
        if shift != 0:
            shifted = np.roll(sample, shift)
            augmented.append(shifted)
    
    return np.array(augmented)
```

## 🔧 Model Management

### Model Versioning

```python
class ModelManager:
    def __init__(self):
        self.model_registry = {}
    
    def save_model(self, model, name, version, metadata=None):
        """Save model with version control."""
        
        model_path = f"models/{name}_v{version}.pth"
        torch.save(model.state_dict(), model_path)
        
        # Save metadata
        AnomalyDetectionModel.objects.create(
            name=name,
            version=version,
            model_type='autoencoder',
            file_path=model_path,
            status='active',
            hyperparameters=metadata or {},
            created_by=user
        )
    
    def load_model(self, name, version=None):
        """Load model by name and version."""
        
        if version is None:
            # Get latest version
            model_record = AnomalyDetectionModel.objects.filter(
                name=name, status='active'
            ).order_by('-created_at').first()
        else:
            model_record = AnomalyDetectionModel.objects.get(
                name=name, version=version
            )
        
        model = self.create_model_instance(model_record.model_type)
        model.load_state_dict(torch.load(model_record.file_path))
        
        return model
```

### A/B Testing

```python
def ab_test_models(model_a, model_b, test_data, duration_days=7):
    """A/B test two models."""
    
    results = {'model_a': [], 'model_b': []}
    
    for data_point in test_data:
        # Randomly assign to model
        model = model_a if random.random() < 0.5 else model_b
        model_name = 'model_a' if model == model_a else 'model_b'
        
        # Get prediction
        prediction = model.detect_anomaly(data_point)
        results[model_name].append(prediction)
    
    # Compare performance
    return compare_model_performance(results)
```

## 📋 Best Practices

### Training Guidelines

1. **Data Quality**
   - Ensure sufficient normal data (>1000 samples)
   - Remove outliers from training data
   - Validate data consistency

2. **Model Selection**
   - Start with statistical methods
   - Use autoencoders for pattern recognition
   - Apply LSTM for temporal dependencies

3. **Hyperparameter Tuning**
   - Use validation set for tuning
   - Monitor overfitting
   - Cross-validate results

4. **Deployment**
   - Test thoroughly before deployment
   - Monitor model performance
   - Plan for model updates

### Monitoring

```python
def monitor_model_performance():
    """Monitor deployed model performance."""
    
    # Check prediction latency
    latency_metrics = get_prediction_latency()
    
    # Monitor accuracy on labeled data
    accuracy_metrics = evaluate_on_test_set()
    
    # Check for data drift
    drift_metrics = detect_data_drift()
    
    # Alert if performance degrades
    if accuracy_metrics['f1_score'] < 0.8:
        send_alert("Model performance degraded")
    
    return {
        'latency': latency_metrics,
        'accuracy': accuracy_metrics,
        'drift': drift_metrics
    }
```

## 🆘 Troubleshooting

### Common Issues

1. **Poor Model Performance**
   - Check data quality and quantity
   - Verify feature engineering
   - Tune hyperparameters
   - Consider ensemble methods

2. **High False Positive Rate**
   - Adjust anomaly threshold
   - Retrain with more normal data
   - Improve feature selection

3. **Training Convergence Issues**
   - Reduce learning rate
   - Add regularization
   - Check data normalization

### Debugging Tools

```python
# Visualize reconstruction errors
def plot_reconstruction_errors(model, data):
    errors = []
    for sample in data:
        error = model.get_reconstruction_error(sample)
        errors.append(error)
    
    plt.hist(errors, bins=50)
    plt.xlabel('Reconstruction Error')
    plt.ylabel('Frequency')
    plt.title('Distribution of Reconstruction Errors')
    plt.show()

# Monitor training progress
def plot_training_loss(losses):
    plt.plot(losses)
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.title('Training Loss Over Time')
    plt.show()
```

## 📚 Further Reading

- [PyTorch Documentation](https://pytorch.org/docs/)
- [Anomaly Detection Papers](https://github.com/hoya012/awesome-anomaly-detection)
- [Time Series Analysis](https://otexts.com/fpp3/)
- [MLOps Best Practices](https://ml-ops.org/)
