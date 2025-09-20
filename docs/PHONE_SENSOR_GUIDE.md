# 📱 Phone Sensor Testing Guide

## 🚀 **Use Your Phone to Test the IoT Anomaly Detection System**

Your smartphone has multiple sensors that are perfect for testing anomaly detection:
- **Accelerometer** - Motion, vibration, impacts
- **Gyroscope** - Rotation, orientation changes  
- **Magnetometer** - Magnetic field changes
- **Light sensor** - Ambient light levels
- **Proximity sensor** - Object detection
- **Barometer** - Air pressure (some phones)

---

## 📱 **Method 1: Phone Sensor Apps (Easiest)**

### **Step 1: Install a Sensor App**

#### **Android:**
- **Sensor Kinetics** (Free) - Best for real-time data
- **Physics Toolbox Sensor Suite** (Free) - Scientific grade
- **Sensors Multitool** (Free) - Simple interface

#### **iOS:**
- **Sensor Kinetics Pro** ($2.99) - Professional features
- **SensorLog** (Free) - Data logging
- **Gyroscope** (Free) - Simple sensor access

### **Step 2: Create Phone Device in Platform**
```bash
# Method A: Web Interface
# 1. Go to http://localhost:3000/devices
# 2. Click "Add Device"
# 3. Fill details:
#    - Name: "My Phone Accelerometer"
#    - Type: accelerometer
#    - Location: "Mobile Device"
# 4. Save and copy API key

# Method B: Command Line
cd backend
python manage.py add_device "My Phone Accelerometer" accelerometer \
  --description "iPhone/Android accelerometer sensor" \
  --location "Mobile Device"
```

### **Step 3: Send Data Manually**
Use the API key from Step 2:

```bash
# Send accelerometer data (example values)
curl -X POST http://localhost:8000/api/ingest/sensor-readings/ \
  -H "Content-Type: application/json" \
  -H "Authorization: DeviceAPIKey YOUR_PHONE_API_KEY" \
  -d '{
    "metric_name": "acceleration_x",
    "value": 0.15,
    "unit": "g",
    "timestamp": "2024-01-15T10:30:00Z"
  }'
```

---

## 🤖 **Method 2: Custom Phone App (Advanced)**

### **React Native App (Cross-Platform)**

Create: `PhoneSensorApp/App.js`

```javascript
import React, { useState, useEffect } from 'react';
import { View, Text, Button, StyleSheet, Alert } from 'react-native';
import { accelerometer, gyroscope, magnetometer } from 'react-native-sensors';

const DEVICE_API_KEY = 'your_device_api_key_here';
const SERVER_URL = 'http://YOUR_COMPUTER_IP:8000';

const PhoneSensorApp = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [sensorData, setSensorData] = useState({});
  const [subscription, setSubscription] = useState(null);

  const sendSensorData = async (sensorType, value, unit = 'units') => {
    const data = {
      metric_name: sensorType,
      value: parseFloat(value.toFixed(3)),
      unit: unit,
      timestamp: new Date().toISOString()
    };

    try {
      const response = await fetch(`${SERVER_URL}/api/ingest/sensor-readings/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `DeviceAPIKey ${DEVICE_API_KEY}`
        },
        body: JSON.stringify(data)
      });

      if (response.ok) {
        console.log(`✅ Sent ${sensorType}: ${value}`);
      } else {
        console.error(`❌ Error: ${response.status}`);
      }
    } catch (error) {
      console.error('❌ Network error:', error);
    }
  };

  const startRecording = () => {
    setIsRecording(true);
    
    // Subscribe to accelerometer
    const sub = accelerometer.subscribe(({ x, y, z, timestamp }) => {
      const magnitude = Math.sqrt(x*x + y*y + z*z);
      
      setSensorData(prev => ({
        ...prev,
        accel_x: x,
        accel_y: y,
        accel_z: z,
        accel_magnitude: magnitude
      }));

      // Send data every 2 seconds
      if (timestamp % 2000 < 100) {
        sendSensorData('acceleration_x', x, 'g');
        sendSensorData('acceleration_y', y, 'g');
        sendSensorData('acceleration_z', z, 'g');
        sendSensorData('acceleration_magnitude', magnitude, 'g');
      }
    });

    setSubscription(sub);
  };

  const stopRecording = () => {
    setIsRecording(false);
    if (subscription) {
      subscription.unsubscribe();
      setSubscription(null);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Phone Sensor → IoT Platform</Text>
      
      <View style={styles.dataContainer}>
        <Text>Accel X: {sensorData.accel_x?.toFixed(3) || '0.000'} g</Text>
        <Text>Accel Y: {sensorData.accel_y?.toFixed(3) || '0.000'} g</Text>
        <Text>Accel Z: {sensorData.accel_z?.toFixed(3) || '0.000'} g</Text>
        <Text>Magnitude: {sensorData.accel_magnitude?.toFixed(3) || '0.000'} g</Text>
      </View>

      <Button
        title={isRecording ? 'Stop Recording' : 'Start Recording'}
        onPress={isRecording ? stopRecording : startRecording}
      />
      
      <Text style={styles.status}>
        Status: {isRecording ? '🟢 Recording' : '🔴 Stopped'}
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 30,
  },
  dataContainer: {
    marginBottom: 30,
    padding: 20,
    backgroundColor: '#f0f0f0',
    borderRadius: 10,
  },
  status: {
    marginTop: 20,
    fontSize: 16,
  },
});

export default PhoneSensorApp;
```

### **Setup Instructions:**
```bash
# Install React Native CLI
npm install -g react-native-cli

# Create new project
npx react-native init PhoneSensorApp
cd PhoneSensorApp

# Install sensor library
npm install react-native-sensors

# Replace App.js with code above
# Update DEVICE_API_KEY and SERVER_URL

# Run on device
npx react-native run-android
# or
npx react-native run-ios
```

---

## 🌐 **Method 3: Web App (Browser-Based)**

### **HTML5 Sensor Web App**

Create: `phone_sensor_web.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Phone Sensor → IoT Platform</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 400px;
            margin: 0 auto;
            padding: 20px;
            text-align: center;
        }
        .sensor-data {
            background: #f0f0f0;
            padding: 20px;
            margin: 20px 0;
            border-radius: 10px;
        }
        .status {
            font-size: 18px;
            margin: 20px 0;
        }
        button {
            padding: 15px 30px;
            font-size: 16px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
        }
        .start { background: #4CAF50; color: white; }
        .stop { background: #f44336; color: white; }
        .config {
            background: #e0e0e0;
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
        }
        input {
            width: 100%;
            padding: 8px;
            margin: 5px 0;
            border: 1px solid #ccc;
            border-radius: 3px;
        }
    </style>
</head>
<body>
    <h1>📱 Phone Sensor Test</h1>
    
    <div class="config">
        <h3>Configuration</h3>
        <input type="text" id="apiKey" placeholder="Device API Key" />
        <input type="text" id="serverUrl" placeholder="Server URL" value="http://localhost:8000" />
    </div>

    <div class="sensor-data">
        <h3>📊 Live Sensor Data</h3>
        <div id="accelData">
            <p>Accel X: <span id="accelX">0.000</span> g</p>
            <p>Accel Y: <span id="accelY">0.000</span> g</p>
            <p>Accel Z: <span id="accelZ">0.000</span> g</p>
            <p>Magnitude: <span id="accelMag">0.000</span> g</p>
        </div>
        
        <div id="gyroData" style="margin-top: 15px;">
            <p>Gyro X: <span id="gyroX">0.000</span> °/s</p>
            <p>Gyro Y: <span id="gyroY">0.000</span> °/s</p>
            <p>Gyro Z: <span id="gyroZ">0.000</span> °/s</p>
        </div>
    </div>

    <button id="toggleBtn" class="start" onclick="toggleRecording()">
        Start Recording
    </button>

    <div class="status">
        <p id="status">🔴 Stopped</p>
        <p id="counter">Sent: 0 readings</p>
    </div>

    <script>
        let isRecording = false;
        let sentCount = 0;
        let accelPermission = false;
        let gyroPermission = false;

        // Request sensor permissions
        async function requestPermissions() {
            try {
                if (typeof DeviceMotionEvent.requestPermission === 'function') {
                    const accelResponse = await DeviceMotionEvent.requestPermission();
                    accelPermission = accelResponse === 'granted';
                }
                
                if (typeof DeviceOrientationEvent.requestPermission === 'function') {
                    const gyroResponse = await DeviceOrientationEvent.requestPermission();
                    gyroPermission = gyroResponse === 'granted';
                }
                
                if (!accelPermission && !gyroPermission) {
                    // For non-iOS devices, assume permission is granted
                    accelPermission = true;
                    gyroPermission = true;
                }
            } catch (error) {
                console.error('Permission error:', error);
                accelPermission = true;
                gyroPermission = true;
            }
        }

        async function sendSensorData(metricName, value, unit = 'units') {
            const apiKey = document.getElementById('apiKey').value;
            const serverUrl = document.getElementById('serverUrl').value;
            
            if (!apiKey) {
                alert('Please enter your Device API Key');
                return;
            }

            const data = {
                metric_name: metricName,
                value: parseFloat(value.toFixed(3)),
                unit: unit,
                timestamp: new Date().toISOString()
            };

            try {
                const response = await fetch(`${serverUrl}/api/ingest/sensor-readings/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `DeviceAPIKey ${apiKey}`
                    },
                    body: JSON.stringify(data)
                });

                if (response.ok) {
                    sentCount++;
                    document.getElementById('counter').textContent = `Sent: ${sentCount} readings`;
                    console.log(`✅ Sent ${metricName}: ${value}`);
                } else {
                    console.error(`❌ Error: ${response.status}`);
                }
            } catch (error) {
                console.error('❌ Network error:', error);
            }
        }

        function handleDeviceMotion(event) {
            if (!isRecording) return;

            const accel = event.accelerationIncludingGravity;
            if (accel) {
                const x = accel.x || 0;
                const y = accel.y || 0;
                const z = accel.z || 0;
                const magnitude = Math.sqrt(x*x + y*y + z*z);

                // Update display
                document.getElementById('accelX').textContent = x.toFixed(3);
                document.getElementById('accelY').textContent = y.toFixed(3);
                document.getElementById('accelZ').textContent = z.toFixed(3);
                document.getElementById('accelMag').textContent = magnitude.toFixed(3);

                // Send data every 2 seconds
                if (Date.now() % 2000 < 100) {
                    sendSensorData('acceleration_x', x, 'g');
                    sendSensorData('acceleration_y', y, 'g');
                    sendSensorData('acceleration_z', z, 'g');
                    sendSensorData('acceleration_magnitude', magnitude, 'g');
                }
            }
        }

        function handleDeviceOrientation(event) {
            if (!isRecording) return;

            const alpha = event.alpha || 0; // Z axis
            const beta = event.beta || 0;   // X axis
            const gamma = event.gamma || 0; // Y axis

            // Update display
            document.getElementById('gyroX').textContent = beta.toFixed(3);
            document.getElementById('gyroY').textContent = gamma.toFixed(3);
            document.getElementById('gyroZ').textContent = alpha.toFixed(3);

            // Send data every 3 seconds
            if (Date.now() % 3000 < 100) {
                sendSensorData('orientation_x', beta, '°');
                sendSensorData('orientation_y', gamma, '°');
                sendSensorData('orientation_z', alpha, '°');
            }
        }

        async function toggleRecording() {
            if (!isRecording) {
                await requestPermissions();
                
                if (accelPermission) {
                    window.addEventListener('devicemotion', handleDeviceMotion);
                }
                
                if (gyroPermission) {
                    window.addEventListener('deviceorientation', handleDeviceOrientation);
                }
                
                isRecording = true;
                document.getElementById('toggleBtn').textContent = 'Stop Recording';
                document.getElementById('toggleBtn').className = 'stop';
                document.getElementById('status').textContent = '🟢 Recording';
            } else {
                window.removeEventListener('devicemotion', handleDeviceMotion);
                window.removeEventListener('deviceorientation', handleDeviceOrientation);
                
                isRecording = false;
                document.getElementById('toggleBtn').textContent = 'Start Recording';
                document.getElementById('toggleBtn').className = 'start';
                document.getElementById('status').textContent = '🔴 Stopped';
            }
        }

        // Initialize
        window.addEventListener('load', () => {
            console.log('📱 Phone Sensor Web App Ready');
        });
    </script>
</body>
</html>
```

### **Usage:**
1. **Save the HTML file** on your computer
2. **Get your device API key** from the platform
3. **Find your computer's IP address**:
   ```bash
   # Windows
   ipconfig
   
   # Mac/Linux
   ifconfig
   ```
4. **Open the HTML file** on your phone's browser
5. **Enter API key** and server URL (e.g., `http://192.168.1.100:8000`)
6. **Click "Start Recording"** and move your phone around!

---

## 🎯 **Method 4: Python Script with Phone Sensors**

### **Using Android Debug Bridge (ADB)**

Create: `phone_sensor_bridge.py`

```python
#!/usr/bin/env python3
"""
Phone Sensor Bridge - Extract sensor data from Android phone via ADB
"""

import subprocess
import json
import requests
import time
import re
from datetime import datetime

class PhoneSensorBridge:
    def __init__(self, device_api_key, server_url="http://localhost:8000"):
        self.device_api_key = device_api_key
        self.server_url = server_url
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"DeviceAPIKey {device_api_key}"
        })
    
    def get_sensor_data(self):
        """Get sensor data from Android phone via ADB."""
        try:
            # Get accelerometer data
            result = subprocess.run([
                'adb', 'shell', 'dumpsys', 'sensorservice'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                return self.parse_sensor_output(result.stdout)
            else:
                print(f"❌ ADB error: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            print("❌ ADB timeout")
            return None
        except FileNotFoundError:
            print("❌ ADB not found. Install Android SDK Platform Tools")
            return None
    
    def parse_sensor_output(self, output):
        """Parse sensor data from ADB output."""
        # This is a simplified parser - actual implementation would be more complex
        sensors = {}
        
        # Look for accelerometer data
        accel_match = re.search(r'Accelerometer.*?x=([-\d.]+).*?y=([-\d.]+).*?z=([-\d.]+)', output)
        if accel_match:
            sensors['accel_x'] = float(accel_match.group(1))
            sensors['accel_y'] = float(accel_match.group(2))
            sensors['accel_z'] = float(accel_match.group(3))
        
        return sensors
    
    def send_sensor_data(self, metric_name, value, unit="units"):
        """Send sensor data to IoT platform."""
        data = {
            "metric_name": metric_name,
            "value": value,
            "unit": unit,
            "timestamp": datetime.now().isoformat() + "Z"
        }
        
        try:
            response = self.session.post(
                f"{self.server_url}/api/ingest/sensor-readings/",
                json=data
            )
            
            if response.status_code == 201:
                print(f"✅ Sent {metric_name}: {value} {unit}")
                return True
            else:
                print(f"❌ Error {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Network error: {e}")
            return False
    
    def run_monitoring(self, interval=5):
        """Run continuous sensor monitoring."""
        print("📱 Starting phone sensor monitoring via ADB...")
        print("🔌 Make sure your phone is connected via USB with USB debugging enabled")
        print("Press Ctrl+C to stop\n")
        
        try:
            while True:
                sensors = self.get_sensor_data()
                
                if sensors:
                    for sensor_name, value in sensors.items():
                        unit = 'g' if 'accel' in sensor_name else 'units'
                        self.send_sensor_data(sensor_name, value, unit)
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n🛑 Monitoring stopped")

# Usage
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python phone_sensor_bridge.py YOUR_DEVICE_API_KEY")
        sys.exit(1)
    
    api_key = sys.argv[1]
    bridge = PhoneSensorBridge(api_key)
    bridge.run_monitoring()
```

### **Setup ADB:**
```bash
# Install Android SDK Platform Tools
# Download from: https://developer.android.com/studio/releases/platform-tools

# Enable USB Debugging on your phone:
# Settings → About Phone → Tap "Build Number" 7 times
# Settings → Developer Options → USB Debugging → Enable

# Connect phone via USB and run:
adb devices

# Run the bridge
python phone_sensor_bridge.py YOUR_DEVICE_API_KEY
```

---

## 🧪 **Testing Scenarios with Your Phone**

### **1. 🚶 Motion Detection**
- **Normal**: Phone in pocket while walking
- **Anomaly**: Sudden drops, impacts, or vigorous shaking
- **Sensor**: Accelerometer
- **Threshold**: >3g magnitude = anomaly

### **2. 🏠 Environment Monitoring**
- **Normal**: Stable light levels indoors
- **Anomaly**: Sudden darkness or bright flashes
- **Sensor**: Light sensor
- **Use Case**: Security, occupancy detection

### **3. 📍 Orientation Changes**
- **Normal**: Gradual phone rotation
- **Anomaly**: Rapid spinning or flipping
- **Sensor**: Gyroscope
- **Use Case**: Device tampering detection

### **4. 🧭 Magnetic Interference**
- **Normal**: Stable magnetic field
- **Anomaly**: Near strong magnets or electrical equipment
- **Sensor**: Magnetometer
- **Use Case**: Equipment interference detection

---

## 📊 **Expected Results in Dashboard**

Once you start sending phone sensor data:

1. **📱 Device appears** in the devices list
2. **📈 Real-time charts** show your phone's sensor data
3. **🤖 AI models** learn your phone's normal patterns
4. **🚨 Anomalies detected** when you:
   - Shake the phone vigorously
   - Drop it (carefully!)
   - Spin it rapidly
   - Move from dark to bright environments

5. **📊 v1.1 Analytics** show:
   - Confidence scores for detections
   - Ensemble model breakdown
   - Alert filtering effectiveness

---

## 🎯 **Quick Start with Your Phone**

### **Easiest Method:**
```bash
# 1. Add phone device
cd backend
python manage.py add_device "My Phone Accelerometer" accelerometer \
  --description "iPhone/Android motion sensor" \
  --location "Mobile Device"

# 2. Copy the API key from output

# 3. Open phone_sensor_web.html on your phone
# 4. Enter API key and your computer's IP
# 5. Click "Start Recording"
# 6. Move your phone around!

# 7. Watch the dashboard at http://localhost:3000
```

### **Generate Anomalies:**
- **🤏 Gentle movement** = Normal readings
- **🤜 Tap the phone** = Small anomaly
- **📳 Shake vigorously** = Clear anomaly
- **🎢 Rapid orientation changes** = Rotation anomaly

---

## 🎉 **Success!**

Your phone is now a **fully functional IoT sensor** for testing the anomaly detection platform! You can:

- ✅ **Send real sensor data** from your phone
- ✅ **Generate realistic anomalies** by moving it around
- ✅ **Test v1.1 AI models** with actual motion patterns
- ✅ **See confidence scores** and model breakdowns
- ✅ **Monitor real-time detection** in the unified dashboard

This is perfect for **demos, testing, and development** without needing physical IoT hardware! 📱🚀
