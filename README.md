# 🤖 AI-Powered IoT Anomaly Detection Platform

A comprehensive real-time anomaly detection system that monitors IoT sensor data using advanced machine learning algorithms. Features phone sensor integration, WebSocket real-time updates, and intelligent alert systems.

![Platform Status](https://img.shields.io/badge/Status-Production%20Ready-green)
![Python](https://img.shields.io/badge/Python-3.8+-blue)
![React](https://img.shields.io/badge/React-18+-blue)
![Django](https://img.shields.io/badge/Django-4.2+-green)

## 🎯 Project Overview

This platform provides real-time monitoring and anomaly detection for IoT devices with the following capabilities:

### 🎯 **Key Features**
- **📱 Phone Sensor Integration**: Use your smartphone as an IoT sensor
- **🔄 Real-time Processing**: Live data streaming with WebSocket updates  
- **🤖 ML-Powered Detection**: PyTorch-based anomaly detection models
- **🚨 Intelligent Alerts**: Smart notification system with severity levels
- **📊 Interactive Dashboard**: Real-time charts and anomaly visualization
- **⚡ Background Processing**: Celery-based async ML inference

### 🎯 **Use Cases**
- **Predictive Maintenance**: Detect equipment failures before they occur
- **Phone Drop Detection**: Monitor sudden movements and impacts
- **Temperature Monitoring**: Alert on overheating conditions
- **Battery Health**: Track battery degradation patterns
- **Signal Quality**: Monitor network connectivity issues

## 🏗️ Architecture

```
Sensors → (REST API/MQTT) → Django Backend → ML Models → Database → React Frontend
                                    ↓
                            Real-time WebSocket Updates
```

### Tech Stack
- **Backend**: Django + Django REST Framework + Django Channels
- **ML**: PyTorch (Autoencoder + LSTM/Transformer)
- **Database**: SQLite (dev) / TimescaleDB (production)
- **Frontend**: React + WebSocket client
- **Real-time**: Django Channels + Redis
- **Background Tasks**: Celery + Redis
- **Containerization**: Docker + Docker Compose

## 📁 Project Structure

```
anomaly-iot/
├─ backend/
│  ├─ django_project/
│  │  ├─ settings.py
│  │  ├─ urls.py
│  │  ├─ asgi.py  # Channels
│  ├─ apps/
│  │  ├─ ingest/
│  │  ├─ models_api/
│  │  ├─ anomalies/
│  ├─ ml_service/
│  │  ├─ models/
│  │  ├─ training/
│  │  └─ scoring/
│  ├─ celery.py
├─ ml/
│  ├─ experiments/
│  ├─ notebooks/
│  └─ datasets/
├─ frontend/
│  ├─ src/
│  └─ public/
├─ docker/
│  ├─ docker-compose.yml
│  └─ k8s/
└─ docs/
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- Redis (for real-time features)

### Backend Setup
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### Frontend Setup
```bash
cd frontend
npm install
npm start
```

### Start Background Services
```bash
# Terminal 1: Redis
redis-server

# Terminal 2: Celery Worker
cd backend
celery -A django_project worker -l info

# Terminal 3: Django Channels
cd backend
python manage.py runserver
```

## 🔧 Features

### For Users
- **Device Management**: Register and monitor IoT devices
- **Real-time Dashboard**: Live sensor data with anomaly overlays
- **Alert System**: Instant notifications for anomalies
- **Historical Analytics**: Trend analysis and anomaly logs
- **Device Details**: Deep dive into individual sensor behavior

### For Developers
- **Modular Architecture**: Easy to swap components
- **ML Pipeline**: Training, inference, and model management
- **Real-time Processing**: WebSocket-based live updates
- **Scalable Design**: Ready for production deployment

## 🤖 ML Models

### Autoencoder
- **Purpose**: Learns normal patterns, flags high reconstruction error
- **Use Case**: Unsupervised anomaly detection

### LSTM/Transformer
- **Purpose**: Predicts next values, flags large prediction errors
- **Use Case**: Time-series forecasting anomalies

### Ensemble Approach
- Combines multiple model scores
- Configurable thresholds
- Optional isolation forest on latent space

## 📊 Data Flow

1. **Ingestion**: Sensors push data via REST API or MQTT
2. **Storage**: Time-series data stored in database
3. **Processing**: Sliding windows created for ML models
4. **Inference**: Real-time anomaly scoring
5. **Alerts**: WebSocket notifications to frontend
6. **Visualization**: Live charts with anomaly overlays

## 🔒 Security & Production

- JWT authentication for API endpoints
- Rate limiting on ingestion
- TLS for WebSocket connections
- Model artifact versioning
- CI/CD pipeline ready
- Monitoring with Prometheus/Grafana

## 📈 Monitoring & Evaluation

- **Metrics**: Precision, Recall, F1, AUC-ROC, MTTD
- **Drift Detection**: Model and data distribution monitoring
- **Performance**: Latency and throughput tracking
- **Synthetic Testing**: Injected anomalies for validation

## 🚢 Deployment

### Development
```bash
docker-compose up
```

### Production
- Kubernetes manifests in `docker/k8s/`
- Separate inference microservice for scale
- GPU nodes for training, CPU for inference
- A/B testing for model updates

## 📚 Documentation

- [API Documentation](docs/api.md)
- [Model Training Guide](docs/training.md)
- [Deployment Guide](docs/deployment.md)
- [Contributing Guidelines](docs/contributing.md)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built with ❤️ for predictive maintenance and IoT monitoring**
