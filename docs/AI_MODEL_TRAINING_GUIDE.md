# 🧠 AI Model Training Guide - Ensemble Machine Learning

This comprehensive guide covers training and managing the v1.1 Enhanced Intelligence & Analytics ensemble models for optimal anomaly detection performance.

## 🎯 Overview

The platform uses a sophisticated ensemble approach combining multiple AI algorithms:

- **Statistical Detector**: Z-score and threshold-based detection
- **Autoencoder Neural Network**: Pattern reconstruction for anomaly detection
- **LSTM Time Series Predictor**: Sequential pattern prediction
- **Isolation Forest**: Outlier detection in high-dimensional space

## 🚀 Quick Start Training

### Method 1: Web Dashboard (Recommended)

1. **Access the Dashboard**
   ```
   http://localhost:3000
   ```

2. **Navigate to v1.1 Analytics Section**
   - Scroll down to "v1.1 Enhanced Intelligence & Analytics"
   - Find the "Ensemble AI Status" card

3. **Start Training**
   - Click "Train Models" button
   - Select training parameters:
     - **Device**: Specific device or "All Devices"
     - **Data Window**: 24-48 hours (recommended)
     - **Force Retrain**: Override existing models

4. **Monitor Progress**
   - Training status updates in real-time
   - View model performance metrics
   - Check confidence scores

### Method 2: Management Commands

```bash
# Train models for all devices (recommended)
python manage.py train_ensemble_models --hours 48

# Train for specific device
python manage.py train_ensemble_models --device-id abc123 --hours 24

# Force retrain existing models
python manage.py train_ensemble_models --force --hours 48

# Check training status
python manage.py check_ensemble_status
```

### Method 3: API Endpoints

```bash
# Start training via API
curl -X POST http://localhost:8000/api/anomalies/anomalies/train_ensemble_models/ \
  -H "Authorization: Token your-auth-token" \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "optional-device-id",
    "hours": 48
  }'

# Check ensemble status
curl -X GET http://localhost:8000/api/anomalies/anomalies/ensemble_status/ \
  -H "Authorization: Token your-auth-token"
```

## 🏗️ Training Architecture

### Data Pipeline

```
Sensor Data → Data Windows → Feature Extraction → Model Training → Ensemble Weights → Deployment
```

#### 1. **Data Collection**
- **Minimum Data**: 24 hours of sensor readings
- **Recommended**: 48-72 hours for better accuracy
- **Optimal**: 1 week for seasonal patterns

#### 2. **Data Windows**
- **Window Size**: 100 readings (configurable)
- **Overlap**: 50% for better coverage
- **Features**: Statistical measures (mean, std, min, max, skewness, kurtosis)

#### 3. **Feature Engineering**
```python
# Automatic feature extraction
features = {
    'statistical': ['mean', 'std', 'min', 'max', 'skewness', 'kurtosis'],
    'temporal': ['trend', 'seasonality', 'autocorrelation'],
    'frequency': ['dominant_frequency', 'spectral_energy'],
    'cross_sensor': ['correlation_matrix', 'pca_components']
}
```

## 🤖 Individual Model Training

### 1. Statistical Detector

**Purpose**: Fast, interpretable baseline detection
**Training**: No training required (rule-based)

```python
# Configuration
statistical_config = {
    'z_score_threshold': 3.0,
    'rolling_window': 50,
    'min_samples': 30
}
```

**Best For**:
- Temperature anomalies
- Battery level drops
- Signal strength issues

### 2. Autoencoder Neural Network

**Purpose**: Learn normal patterns, detect reconstruction errors
**Architecture**: Encoder-Decoder with bottleneck

```python
# Model Architecture
class PhoneAnomalyAutoencoder(nn.Module):
    def __init__(self, input_size=8, hidden_size=32, latent_size=8):
        # Encoder: input_size -> hidden_size -> latent_size
        # Decoder: latent_size -> hidden_size -> input_size
```

**Training Process**:
1. **Data Preparation**: Normalize sensor readings
2. **Training**: Minimize reconstruction error on normal data
3. **Validation**: Test on held-out normal data
4. **Threshold**: Set based on validation reconstruction errors

**Hyperparameters**:
```python
autoencoder_config = {
    'hidden_size': 32,
    'latent_size': 8,
    'learning_rate': 0.001,
    'epochs': 100,
    'batch_size': 64,
    'dropout': 0.2
}
```

### 3. LSTM Time Series Predictor

**Purpose**: Predict next values, detect prediction errors
**Architecture**: Multi-layer LSTM with attention

```python
# Model Architecture
class LSTMAnomalyDetector(nn.Module):
    def __init__(self, input_size=8, hidden_size=64, num_layers=2, sequence_length=10):
        # LSTM layers with dropout
        # Fully connected output layer
```

**Training Process**:
1. **Sequence Creation**: Create input-output pairs
2. **Training**: Minimize prediction error
3. **Validation**: Test prediction accuracy
4. **Threshold**: Set based on prediction errors

**Hyperparameters**:
```python
lstm_config = {
    'hidden_size': 64,
    'num_layers': 2,
    'sequence_length': 10,
    'learning_rate': 0.001,
    'epochs': 50,
    'batch_size': 32,
    'dropout': 0.2
}
```

### 4. Isolation Forest

**Purpose**: Detect outliers in high-dimensional feature space
**Algorithm**: Tree-based isolation scoring

```python
# Configuration
isolation_forest_config = {
    'n_estimators': 100,
    'contamination': 0.1,
    'max_features': 1.0,
    'bootstrap': False
}
```

**Training Process**:
1. **Feature Extraction**: Multi-dimensional feature vectors
2. **Training**: Build isolation trees
3. **Scoring**: Calculate anomaly scores
4. **Threshold**: Set contamination rate

## 🎯 Ensemble Configuration

### Dynamic Weight Optimization

The ensemble uses sensor-specific weights for optimal performance:

```python
# Default weights
default_weights = {
    'statistical': 0.25,
    'autoencoder': 0.35,
    'lstm': 0.25,
    'isolation_forest': 0.15
}

# Sensor-specific adjustments
sensor_adjustments = {
    'accelerometer_x': {'lstm': 0.1, 'autoencoder': -0.05},
    'accelerometer_y': {'lstm': 0.1, 'autoencoder': -0.05},
    'accelerometer_z': {'lstm': 0.1, 'autoencoder': -0.05},
    'temperature': {'statistical': 0.1, 'lstm': -0.05},
    'battery_level': {'statistical': 0.15, 'isolation_forest': -0.05},
    'signal_strength': {'isolation_forest': 0.1, 'statistical': -0.05}
}
```

### Confidence Scoring

```python
def calculate_ensemble_confidence(individual_scores, weights):
    """
    Calculate ensemble confidence based on individual model agreements
    """
    # Weighted average of individual scores
    ensemble_score = sum(score * weight for score, weight in zip(individual_scores, weights))
    
    # Agreement factor (higher when models agree)
    agreement = 1.0 - np.std(individual_scores)
    
    # Final confidence
    confidence = ensemble_score * agreement
    return min(max(confidence, 0.0), 1.0)
```

## 📊 Training Monitoring

### Performance Metrics

The platform tracks comprehensive metrics for each model:

#### **Accuracy Metrics**
- **Precision**: True positives / (True positives + False positives)
- **Recall**: True positives / (True positives + False negatives)
- **F1 Score**: 2 * (Precision * Recall) / (Precision + Recall)
- **AUC-ROC**: Area under the receiver operating characteristic curve

#### **Confidence Metrics**
- **Average Confidence**: Mean confidence across all predictions
- **Confidence Distribution**: High (≥90%), Medium (70-89%), Low (<70%)
- **Calibration**: How well confidence matches actual accuracy

#### **Ensemble Metrics**
- **Model Agreement**: How often individual models agree
- **Weight Effectiveness**: Performance improvement from weighting
- **Detection Rate**: Percentage of anomalies caught

### Real-time Monitoring

```python
# Training progress tracking
training_metrics = {
    'epoch': current_epoch,
    'loss': current_loss,
    'validation_accuracy': val_accuracy,
    'training_time': elapsed_time,
    'model_size': model_parameters
}

# Model performance tracking
performance_metrics = {
    'precision': precision_score,
    'recall': recall_score,
    'f1': f1_score,
    'auc_roc': auc_score,
    'confidence_avg': avg_confidence,
    'false_positive_rate': fp_rate
}
```

## 🔧 Advanced Training Configurations

### Custom Training Parameters

```python
# Advanced training configuration
advanced_config = {
    'data_preprocessing': {
        'normalization': 'z_score',  # 'z_score', 'min_max', 'robust'
        'outlier_removal': True,
        'missing_value_strategy': 'interpolate'
    },
    'feature_engineering': {
        'window_size': 100,
        'overlap_ratio': 0.5,
        'feature_selection': 'auto',  # 'auto', 'manual', 'pca'
        'temporal_features': True
    },
    'ensemble_optimization': {
        'weight_optimization': 'grid_search',  # 'grid_search', 'bayesian', 'genetic'
        'cross_validation_folds': 5,
        'optimization_metric': 'f1_score'
    }
}
```

### Hyperparameter Tuning

```python
# Automated hyperparameter tuning
from sklearn.model_selection import GridSearchCV

# Autoencoder hyperparameters
autoencoder_params = {
    'hidden_size': [16, 32, 64],
    'latent_size': [4, 8, 16],
    'learning_rate': [0.001, 0.01, 0.1],
    'dropout': [0.1, 0.2, 0.3]
}

# LSTM hyperparameters
lstm_params = {
    'hidden_size': [32, 64, 128],
    'num_layers': [1, 2, 3],
    'sequence_length': [5, 10, 20],
    'dropout': [0.1, 0.2, 0.3]
}

# Isolation Forest hyperparameters
isolation_params = {
    'n_estimators': [50, 100, 200],
    'contamination': [0.05, 0.1, 0.15],
    'max_features': [0.5, 0.75, 1.0]
}
```

## 📈 Training Best Practices

### Data Quality

1. **Sufficient Data Volume**
   ```
   Minimum: 1,000 sensor readings per device
   Recommended: 10,000+ readings
   Optimal: 100,000+ readings for complex patterns
   ```

2. **Data Diversity**
   - Include normal operational conditions
   - Capture seasonal variations
   - Include edge cases and boundary conditions

3. **Data Balance**
   - Normal data: 90-95%
   - Anomalous data: 5-10%
   - Synthetic anomalies if needed

### Training Strategy

1. **Incremental Training**
   ```python
   # Start with basic models
   train_statistical_detector()
   
   # Add neural networks
   train_autoencoder(data_window='24h')
   
   # Add time series prediction
   train_lstm(sequence_length=10)
   
   # Complete with ensemble
   train_isolation_forest()
   optimize_ensemble_weights()
   ```

2. **Cross-Validation**
   ```python
   # Time-series aware cross-validation
   from sklearn.model_selection import TimeSeriesSplit
   
   tscv = TimeSeriesSplit(n_splits=5)
   for train_idx, val_idx in tscv.split(data):
       train_model(data[train_idx])
       validate_model(data[val_idx])
   ```

3. **Model Validation**
   ```python
   # Comprehensive validation
   validation_metrics = {
       'accuracy': accuracy_score(y_true, y_pred),
       'precision': precision_score(y_true, y_pred),
       'recall': recall_score(y_true, y_pred),
       'f1': f1_score(y_true, y_pred),
       'auc_roc': roc_auc_score(y_true, y_scores),
       'confusion_matrix': confusion_matrix(y_true, y_pred)
   }
   ```

## 🔄 Model Management

### Model Versioning

```python
# Model versioning system
model_version = {
    'version': '1.1.0',
    'timestamp': datetime.now(),
    'training_data_hash': data_hash,
    'hyperparameters': model_config,
    'performance_metrics': validation_results,
    'model_artifacts': model_files
}
```

### Model Deployment

```python
# Automated model deployment
def deploy_trained_models(device_id, models):
    """
    Deploy trained models to production
    """
    # Validate model performance
    if validate_model_performance(models):
        # Save model artifacts
        save_model_artifacts(device_id, models)
        
        # Update ensemble weights
        update_ensemble_weights(device_id, models)
        
        # Enable in production
        enable_ensemble_detection(device_id)
        
        return True
    return False
```

### Model Monitoring

```python
# Continuous model monitoring
monitoring_config = {
    'performance_degradation_threshold': 0.05,
    'data_drift_detection': True,
    'model_drift_detection': True,
    'retraining_trigger': 'performance_drop',
    'monitoring_frequency': 'daily'
}
```

## 🚨 Troubleshooting Training Issues

### Common Problems

#### **1. Poor Model Performance**
```
Symptoms: Low accuracy, high false positives
Solutions:
- Increase training data volume
- Improve data quality (remove outliers)
- Adjust hyperparameters
- Check for data leakage
- Validate feature engineering
```

#### **2. Training Convergence Issues**
```
Symptoms: Loss not decreasing, unstable training
Solutions:
- Reduce learning rate
- Add gradient clipping
- Increase batch size
- Check for vanishing/exploding gradients
- Simplify model architecture
```

#### **3. Overfitting**
```
Symptoms: High training accuracy, low validation accuracy
Solutions:
- Add regularization (dropout, L1/L2)
- Reduce model complexity
- Increase training data
- Use early stopping
- Apply data augmentation
```

#### **4. Memory Issues**
```
Symptoms: Out of memory errors during training
Solutions:
- Reduce batch size
- Use gradient accumulation
- Implement data streaming
- Optimize model architecture
- Use mixed precision training
```

### Performance Optimization

#### **Training Speed**
```python
# Optimization techniques
optimization_config = {
    'mixed_precision': True,
    'gradient_accumulation_steps': 4,
    'dataloader_num_workers': 4,
    'pin_memory': True,
    'persistent_workers': True
}
```

#### **Memory Efficiency**
```python
# Memory optimization
memory_config = {
    'gradient_checkpointing': True,
    'model_sharding': False,
    'activation_checkpointing': True,
    'optimizer_state_sharding': False
}
```

## 📊 Training Results Analysis

### Model Comparison

```python
# Compare individual model performance
model_comparison = {
    'statistical': {
        'accuracy': 0.75,
        'precision': 0.70,
        'recall': 0.80,
        'f1': 0.75,
        'training_time': '1 min',
        'inference_time': '1 ms'
    },
    'autoencoder': {
        'accuracy': 0.85,
        'precision': 0.82,
        'recall': 0.88,
        'f1': 0.85,
        'training_time': '30 min',
        'inference_time': '5 ms'
    },
    'lstm': {
        'accuracy': 0.90,
        'precision': 0.88,
        'recall': 0.92,
        'f1': 0.90,
        'training_time': '45 min',
        'inference_time': '10 ms'
    },
    'isolation_forest': {
        'accuracy': 0.80,
        'precision': 0.78,
        'recall': 0.82,
        'f1': 0.80,
        'training_time': '10 min',
        'inference_time': '3 ms'
    },
    'ensemble': {
        'accuracy': 0.92,
        'precision': 0.90,
        'recall': 0.94,
        'f1': 0.92,
        'training_time': '90 min',
        'inference_time': '20 ms'
    }
}
```

### Expected Performance Targets

#### **v1.1 Performance Benchmarks**
- **Overall Accuracy**: ≥92%
- **False Positive Rate**: ≤5%
- **Detection Latency**: ≤100ms
- **Training Time**: ≤2 hours per device
- **Model Size**: ≤50MB per device

#### **Confidence Score Targets**
- **High Confidence (≥90%)**: 60% of detections
- **Medium Confidence (70-89%)**: 30% of detections
- **Low Confidence (<70%)**: ≤10% of detections

## 🎯 Next Steps

1. **Monitor Performance**: Use the v1.1 analytics dashboard
2. **Iterate and Improve**: Retrain with new data regularly
3. **Scale Up**: Train models for multiple devices
4. **Custom Models**: Develop domain-specific detectors
5. **Production Deployment**: Move to production infrastructure

---

**🧠 Your AI Models are Now Enterprise-Ready! 🎉**

For advanced configurations and production deployment, check the [Development Setup Guide](DEVELOPMENT_SETUP.md) or explore the API documentation.
