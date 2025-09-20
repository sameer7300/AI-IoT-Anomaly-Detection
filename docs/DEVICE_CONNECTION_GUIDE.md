# 📱 Device Connection Guide - Phone Sensor Integration

This guide will walk you through connecting your smartphone as an IoT sensor device to the AI-Powered Anomaly Detection Platform.

## 🎯 Overview

The platform includes a built-in phone sensor interface (`phone_sensor_app.html`) that turns your smartphone into a real-time IoT sensor. This is perfect for:

- **Drop Detection**: Monitor sudden movements and impacts
- **Temperature Monitoring**: Track device temperature changes
- **Motion Analysis**: Detect unusual movement patterns
- **Battery Health**: Monitor battery level anomalies
- **Signal Quality**: Track network connectivity issues

## 🚀 Quick Start

### Step 1: Start the Platform

1. **Start the Backend Server**
   ```bash
   cd backend
   python manage.py runserver
   ```

2. **Start the Frontend Dashboard**
   ```bash
   cd frontend
   npm start
   ```

3. **Start Background Services** (Optional for real-time processing)
   ```bash
   # Terminal 1: Redis
   redis-server
   
   # Terminal 2: Celery Worker
   cd backend
   celery -A django_project worker -l info
   ```

### Step 2: Access the Phone Sensor App

1. **Open your web browser** on your smartphone
2. **Navigate to**: `http://your-server-ip:8000/phone_sensor_app.html`
   - For local development: `http://localhost:8000/phone_sensor_app.html`
   - For network access: `http://192.168.1.100:8000/phone_sensor_app.html` (replace with your actual IP)

### Step 3: Register Your Device

1. **Create a User Account**
   - Go to `http://localhost:3000` (frontend dashboard)
   - Click "Sign Up" and create an account
   - Log in to your account

2. **Register Your Phone as a Device**
   - In the dashboard, go to "Devices" section
   - Click "Add Device"
   - Fill in device details:
     - **Name**: "My Phone" (or any descriptive name)
     - **Type**: "smartphone"
     - **Location**: Your location
     - **Description**: "Phone sensor for anomaly detection"

3. **Get Your Device API Key**
   - After creating the device, note down the **Device ID** and **API Key**
   - You'll need these for the phone sensor app

### Step 4: Configure the Phone Sensor App

1. **Open the Phone Sensor App** in your phone's browser
2. **Enter Configuration**:
   - **Server URL**: `http://your-server-ip:8000`
   - **Device ID**: (from Step 3)
   - **API Key**: (from Step 3)

3. **Grant Permissions**
   - Allow access to device sensors (accelerometer, gyroscope)
   - Allow location access (optional)
   - Allow camera access (for additional sensors)

## 📊 Available Sensors

The phone sensor app can collect data from multiple sensors:

### Core Sensors
- **Accelerometer**: Motion and vibration detection
  - X, Y, Z acceleration values
  - Perfect for drop detection
  - Sampling rate: 10-50 Hz

- **Gyroscope**: Rotation and orientation
  - Angular velocity in 3 axes
  - Detects sudden rotations
  - Sampling rate: 10-50 Hz

- **Magnetometer**: Magnetic field detection
  - Compass readings
  - Environmental magnetic anomalies

### Device Sensors
- **Battery Level**: Power monitoring
  - Battery percentage
  - Charging status
  - Detects rapid drain anomalies

- **Network Signal**: Connectivity quality
  - Signal strength
  - Connection type (WiFi, 4G, 5G)
  - Network quality metrics

- **Device Temperature**: Thermal monitoring
  - CPU temperature (if available)
  - Battery temperature
  - Overheating detection

### Environmental Sensors (if available)
- **Ambient Light**: Light level detection
- **Proximity**: Object detection
- **Pressure**: Atmospheric pressure
- **Humidity**: Moisture detection

## 🎯 Using the Phone Sensor App

### Starting Data Collection

1. **Open the App**: Navigate to the phone sensor app URL
2. **Configure Settings**:
   - **Sampling Rate**: 10 Hz (recommended for most use cases)
   - **Sensors to Enable**: Select which sensors to monitor
   - **Data Transmission**: Real-time or batched

3. **Start Monitoring**: Click "Start Monitoring"
4. **Verify Connection**: Check that data is flowing to the dashboard

### Monitoring Dashboard

1. **Real-time Data**: View live sensor readings in the dashboard
2. **Anomaly Detection**: Watch for anomaly alerts in real-time
3. **Historical Data**: Review past sensor data and anomalies

## 🧠 v1.1 AI Features for Phone Sensors

### Ensemble Detection
Your phone data will be processed by multiple AI models:

- **Statistical Detector**: Detects sudden spikes or drops
- **Autoencoder**: Learns normal patterns, flags unusual behavior
- **LSTM**: Predicts next values, detects prediction errors
- **Isolation Forest**: Finds outliers in multi-sensor data

### Smart Scenarios

#### **Drop Detection**
- **Sensors Used**: Accelerometer + Gyroscope
- **Detection Method**: Ensemble (LSTM + Statistical)
- **Confidence**: Very High (90%+)
- **Alert**: Immediate notification on sudden impact

#### **Overheating Detection**
- **Sensors Used**: Battery + Temperature
- **Detection Method**: Statistical + Autoencoder
- **Confidence**: High (85%+)
- **Alert**: Progressive alerts as temperature rises

#### **Battery Anomaly**
- **Sensors Used**: Battery Level + Charging Status
- **Detection Method**: LSTM + Statistical
- **Confidence**: High (85%+)
- **Alert**: Unusual drain patterns or charging issues

#### **Motion Pattern Analysis**
- **Sensors Used**: Accelerometer + Gyroscope + Magnetometer
- **Detection Method**: Full Ensemble
- **Confidence**: Very High (92%+)
- **Alert**: Unusual movement patterns or device handling

## 🔧 Troubleshooting

### Common Issues

#### **1. Sensors Not Working**
```
Problem: No sensor data appearing in dashboard
Solutions:
- Check browser permissions for device sensors
- Try HTTPS connection (some sensors require secure context)
- Verify device API key and server URL
- Check browser console for JavaScript errors
```

#### **2. Connection Issues**
```
Problem: Cannot connect to server
Solutions:
- Verify server is running on correct port
- Check firewall settings
- Ensure phone and server are on same network
- Try IP address instead of localhost
```

#### **3. High Battery Drain**
```
Problem: Phone battery draining quickly
Solutions:
- Reduce sampling rate (try 5 Hz instead of 10 Hz)
- Disable unnecessary sensors
- Use batched transmission instead of real-time
- Monitor only during specific time periods
```

#### **4. Inconsistent Data**
```
Problem: Sensor readings seem incorrect
Solutions:
- Calibrate device sensors in phone settings
- Restart the sensor app
- Check for phone case interference
- Verify sensor permissions are granted
```

### Performance Optimization

#### **For Better Battery Life**
- **Sampling Rate**: Use 5-10 Hz for most applications
- **Sensor Selection**: Only enable needed sensors
- **Transmission**: Use batched mode (every 30-60 seconds)
- **Background**: Minimize other apps running

#### **For Better Accuracy**
- **Stable Placement**: Keep phone in consistent position
- **Calibration**: Calibrate sensors before use
- **Environment**: Avoid magnetic interference
- **Updates**: Keep browser updated for latest sensor APIs

## 📈 Advanced Configuration

### Custom Sensor Configurations

```javascript
// Example configuration for different use cases

// Drop Detection Setup
const dropDetectionConfig = {
  sensors: ['accelerometer', 'gyroscope'],
  samplingRate: 50, // High frequency for impact detection
  threshold: {
    acceleration: 20, // m/s²
    angular: 10 // rad/s
  }
};

// Temperature Monitoring Setup
const temperatureConfig = {
  sensors: ['battery', 'temperature'],
  samplingRate: 1, // Low frequency for temperature
  alertThreshold: 40 // °C
};

// Motion Analysis Setup
const motionConfig = {
  sensors: ['accelerometer', 'gyroscope', 'magnetometer'],
  samplingRate: 20, // Medium frequency
  windowSize: 100 // samples for pattern analysis
};
```

### API Integration

```javascript
// Direct API calls for custom integration
const sendSensorData = async (sensorData) => {
  const response = await fetch('/api/ingest/readings/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Device-Key ${API_KEY}`
    },
    body: JSON.stringify({
      device_id: DEVICE_ID,
      readings: sensorData
    })
  });
  return response.json();
};
```

## 🎯 Use Case Examples

### Example 1: Package Delivery Monitoring
```
Scenario: Monitor package handling during delivery
Sensors: Accelerometer + Gyroscope
Alerts: Rough handling, drops, excessive vibration
Confidence: 95%+ for impact detection
```

### Example 2: Equipment Vibration Analysis
```
Scenario: Monitor machinery vibration patterns
Sensors: Accelerometer (phone attached to equipment)
Alerts: Unusual vibration patterns indicating wear
Confidence: 88%+ for pattern anomalies
```

### Example 3: Personal Activity Monitoring
```
Scenario: Detect falls or unusual movements
Sensors: Full sensor suite
Alerts: Sudden falls, prolonged inactivity
Confidence: 92%+ for fall detection
```

## 📚 Next Steps

1. **Explore the Dashboard**: Check out the v1.1 analytics features
2. **Train Custom Models**: Use the [AI Model Training Guide](AI_MODEL_TRAINING_GUIDE.md)
3. **Set Up Alerts**: Configure notification preferences
4. **Scale Up**: Add more devices to your monitoring network

---

**📱 Your Phone is Now a Smart IoT Sensor! 🎉**

For more advanced configurations and troubleshooting, check the [Development Setup Guide](DEVELOPMENT_SETUP.md) or contact support.
