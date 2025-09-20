# 📡 API Documentation

## Overview

The IoT Anomaly Detection Platform provides a comprehensive REST API for device management, sensor data ingestion, and anomaly monitoring.

**Base URL**: `http://localhost:8000/api/`

## Authentication

All API endpoints require authentication using Django Token Authentication.

```bash
# Get token
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'

# Use token in requests
curl -H "Authorization: Token YOUR_TOKEN_HERE" \
  http://localhost:8000/api/ingest/devices/
```

## 📱 Device Management

### List Devices
```http
GET /api/ingest/devices/
```

**Response:**
```json
{
  "count": 1,
  "results": [
    {
      "id": "uuid-here",
      "name": "MyPhone",
      "device_type": "other",
      "location": "Home",
      "is_active": true,
      "created_at": "2025-01-20T00:00:00Z"
    }
  ]
}
```

### Create Device
```http
POST /api/ingest/devices/
```

**Request Body:**
```json
{
  "name": "MyPhone",
  "device_type": "other",
  "location": "Home",
  "metadata": {
    "model": "iPhone 14",
    "os": "iOS 17"
  }
}
```

### Get Device Details
```http
GET /api/ingest/devices/{device_id}/
```

## 📊 Sensor Data Ingestion

### Submit Sensor Reading
```http
POST /api/ingest/readings/
```

**Request Body:**
```json
{
  "device_id": "uuid-here",
  "metric_name": "accelerometer_x",
  "value": 2.5,
  "timestamp": "2025-01-20T00:00:00Z",
  "metadata": {
    "unit": "m/s²",
    "accuracy": "high"
  }
}
```

**Response:**
```json
{
  "id": "reading-uuid",
  "device": "uuid-here",
  "metric_name": "accelerometer_x",
  "value": 2.5,
  "timestamp": "2025-01-20T00:00:00Z",
  "created_at": "2025-01-20T00:00:00Z"
}
```

### Bulk Sensor Data
```http
POST /api/ingest/readings/bulk/
```

**Request Body:**
```json
{
  "readings": [
    {
      "device_id": "uuid-here",
      "metric_name": "temperature",
      "value": 25.5,
      "timestamp": "2025-01-20T00:00:00Z"
    },
    {
      "device_id": "uuid-here", 
      "metric_name": "humidity",
      "value": 60.0,
      "timestamp": "2025-01-20T00:00:00Z"
    }
  ]
}
```

## 🚨 Anomaly Management

### List Anomalies
```http
GET /api/anomalies/anomalies/
```

**Query Parameters:**
- `device`: Filter by device ID
- `severity`: Filter by severity (low, medium, high, critical)
- `status`: Filter by status (new, acknowledged, resolved)
- `start_date`: Filter from date
- `end_date`: Filter to date

**Response:**
```json
{
  "count": 5,
  "results": [
    {
      "id": "anomaly-uuid",
      "device": {
        "id": "device-uuid",
        "name": "MyPhone"
      },
      "metric_name": "accelerometer_x",
      "severity": "high",
      "anomaly_score": 0.95,
      "threshold": 3.0,
      "description": "Sudden movement detected",
      "detected_at": "2025-01-20T00:00:00Z",
      "status": "new"
    }
  ]
}
```

### Update Anomaly Status
```http
PATCH /api/anomalies/anomalies/{anomaly_id}/
```

**Request Body:**
```json
{
  "status": "acknowledged",
  "notes": "Investigating the issue"
}
```

## 🔔 Alert Management

### List Alerts
```http
GET /api/anomalies/alerts/
```

**Response:**
```json
{
  "count": 3,
  "results": [
    {
      "id": "alert-uuid",
      "anomaly": "anomaly-uuid",
      "recipient": "user-uuid",
      "channel": "websocket",
      "subject": "Anomaly Alert: accelerometer_x",
      "message": "Sudden movement detected",
      "status": "sent",
      "created_at": "2025-01-20T00:00:00Z",
      "sent_at": "2025-01-20T00:00:00Z"
    }
  ]
}
```

## 📈 Analytics & Statistics

### Dashboard Statistics
```http
GET /api/dashboard/stats/
```

**Response:**
```json
{
  "devices": {
    "total": 1,
    "active": 1,
    "inactive": 0
  },
  "anomalies": {
    "total_24h": 5,
    "severity_breakdown": {
      "high": 2,
      "medium": 2,
      "low": 1
    },
    "anomaly_rate_24h": 0.05
  },
  "alerts": {
    "total": 3,
    "sent": 3,
    "pending": 0
  }
}
```

### Device Metrics
```http
GET /api/ingest/devices/{device_id}/metrics/
```

**Query Parameters:**
- `start_date`: Start date for metrics
- `end_date`: End date for metrics
- `metric_name`: Specific metric to retrieve

## 🔌 WebSocket API

### Connection
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/anomalies/');
```

### Message Types

#### Anomaly Detection
```json
{
  "type": "anomaly_detected",
  "anomaly": {
    "id": "anomaly-uuid",
    "device_name": "MyPhone",
    "metric_name": "accelerometer_x",
    "severity": "high",
    "description": "Sudden movement detected",
    "detected_at": "2025-01-20T00:00:00Z",
    "anomaly_score": 0.95
  },
  "alert": {
    "id": "alert-uuid",
    "subject": "Anomaly Alert",
    "message": "Alert message"
  }
}
```

#### Device Status Update
```json
{
  "type": "device_status_update",
  "device": {
    "id": "device-uuid",
    "name": "MyPhone",
    "status": "online",
    "last_seen": "2025-01-20T00:00:00Z"
  }
}
```

## 📋 Error Handling

### Standard Error Response
```json
{
  "error": "Invalid request",
  "code": "VALIDATION_ERROR",
  "details": {
    "field_name": ["This field is required."]
  }
}
```

### HTTP Status Codes
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `429`: Rate Limited
- `500`: Internal Server Error

## 🔧 Rate Limiting

API endpoints are rate limited:
- **Authentication**: 5 requests/minute
- **Data Ingestion**: 1000 requests/hour per device
- **General API**: 100 requests/minute per user

## 📝 Examples

### Python Client Example
```python
import requests

# Authentication
response = requests.post('http://localhost:8000/api/auth/login/', {
    'username': 'admin',
    'password': 'admin'
})
token = response.json()['token']

headers = {'Authorization': f'Token {token}'}

# Submit sensor data
data = {
    'device_id': 'your-device-uuid',
    'metric_name': 'temperature',
    'value': 25.5
}
response = requests.post(
    'http://localhost:8000/api/ingest/readings/',
    json=data,
    headers=headers
)
```

### JavaScript Client Example
```javascript
// Fetch anomalies
const response = await fetch('/api/anomalies/anomalies/', {
  headers: {
    'Authorization': `Token ${token}`,
    'Content-Type': 'application/json'
  }
});
const anomalies = await response.json();

// WebSocket connection
const ws = new WebSocket('ws://localhost:8000/ws/anomalies/');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'anomaly_detected') {
    console.log('New anomaly:', data.anomaly);
  }
};
```

## 🔍 Testing

Use the provided test scripts:

```bash
# Test API endpoints
python manage.py test apps.ingest.tests
python manage.py test apps.anomalies.tests

# Load test with sample data
python manage.py loaddata fixtures/sample_data.json
```
