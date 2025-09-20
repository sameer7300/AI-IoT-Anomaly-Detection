// React Native App for IoT Anomaly Detection
// This is a basic React Native component that can send phone sensor data

import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  Button,
  TextInput,
  StyleSheet,
  Alert,
  ScrollView,
} from 'react-native';
import { accelerometer, gyroscope, magnetometer } from 'react-native-sensors';

const API_BASE_URL = 'http://192.168.1.100:8000'; // Replace with your computer's IP

const IoTSensorApp = () => {
  const [serverUrl, setServerUrl] = useState(API_BASE_URL);
  const [deviceName, setDeviceName] = useState('MyAndroidPhone');
  const [isConnected, setIsConnected] = useState(false);
  const [authToken, setAuthToken] = useState(null);
  const [deviceId, setDeviceId] = useState(null);
  const [sensorData, setSensorData] = useState({});

  // Authenticate with the platform
  const authenticate = async () => {
    try {
      const response = await fetch(`${serverUrl}/api/auth/login/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          username: 'admin',
          password: 'admin123',
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setAuthToken(data.token);
        Alert.alert('Success', 'Authenticated successfully!');
        return true;
      } else {
        Alert.alert('Error', 'Authentication failed');
        return false;
      }
    } catch (error) {
      Alert.alert('Error', `Authentication error: ${error.message}`);
      return false;
    }
  };

  // Register device
  const registerDevice = async () => {
    if (!authToken) return false;

    try {
      const response = await fetch(`${serverUrl}/api/ingest/devices/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Token ${authToken}`,
        },
        body: JSON.stringify({
          name: deviceName,
          device_type: 'smartphone',
          description: 'Android phone sensor client',
          location: 'Mobile',
          sampling_rate: 1.0,
          is_active: true,
        }),
      });

      if (response.ok) {
        const device = await response.json();
        setDeviceId(device.id);
        setIsConnected(true);
        Alert.alert('Success', `Device registered: ${device.name}`);
        return true;
      } else {
        Alert.alert('Error', 'Device registration failed');
        return false;
      }
    } catch (error) {
      Alert.alert('Error', `Registration error: ${error.message}`);
      return false;
    }
  };

  // Send sensor data
  const sendSensorData = async (metricName, value) => {
    if (!deviceId || !authToken) return;

    try {
      const response = await fetch(`${serverUrl}/api/ingest/sensor-data/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Token ${authToken}`,
        },
        body: JSON.stringify({
          device_id: deviceId,
          metric_name: metricName,
          value: value,
          timestamp: new Date().toISOString(),
        }),
      });

      if (response.ok) {
        console.log(`Sent ${metricName}: ${value}`);
      }
    } catch (error) {
      console.error('Error sending data:', error);
    }
  };

  // Start sensor monitoring
  useEffect(() => {
    if (!isConnected) return;

    // Accelerometer
    const accelSubscription = accelerometer.subscribe(({ x, y, z }) => {
      setSensorData(prev => ({ ...prev, accel: { x, y, z } }));
      sendSensorData('accelerometer_x', x);
      sendSensorData('accelerometer_y', y);
      sendSensorData('accelerometer_z', z);
    });

    // Gyroscope
    const gyroSubscription = gyroscope.subscribe(({ x, y, z }) => {
      setSensorData(prev => ({ ...prev, gyro: { x, y, z } }));
      sendSensorData('gyroscope_x', x);
      sendSensorData('gyroscope_y', y);
      sendSensorData('gyroscope_z', z);
    });

    return () => {
      accelSubscription.unsubscribe();
      gyroSubscription.unsubscribe();
    };
  }, [isConnected]);

  const handleConnect = async () => {
    const authSuccess = await authenticate();
    if (authSuccess) {
      await registerDevice();
    }
  };

  return (
    <ScrollView style={styles.container}>
      <Text style={styles.title}>IoT Anomaly Detection</Text>
      <Text style={styles.subtitle}>Phone Sensor Client</Text>

      <TextInput
        style={styles.input}
        placeholder="Server URL (e.g., http://192.168.1.100:8000)"
        value={serverUrl}
        onChangeText={setServerUrl}
      />

      <TextInput
        style={styles.input}
        placeholder="Device Name"
        value={deviceName}
        onChangeText={setDeviceName}
      />

      <Button
        title={isConnected ? "Connected" : "Connect to Platform"}
        onPress={handleConnect}
        disabled={isConnected}
      />

      {isConnected && (
        <View style={styles.sensorContainer}>
          <Text style={styles.sensorTitle}>Live Sensor Data:</Text>
          
          {sensorData.accel && (
            <View style={styles.sensorData}>
              <Text>Accelerometer:</Text>
              <Text>X: {sensorData.accel.x.toFixed(2)}</Text>
              <Text>Y: {sensorData.accel.y.toFixed(2)}</Text>
              <Text>Z: {sensorData.accel.z.toFixed(2)}</Text>
            </View>
          )}

          {sensorData.gyro && (
            <View style={styles.sensorData}>
              <Text>Gyroscope:</Text>
              <Text>X: {sensorData.gyro.x.toFixed(2)}</Text>
              <Text>Y: {sensorData.gyro.y.toFixed(2)}</Text>
              <Text>Z: {sensorData.gyro.z.toFixed(2)}</Text>
            </View>
          )}
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 20,
    backgroundColor: '#f5f5f5',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 10,
  },
  subtitle: {
    fontSize: 16,
    textAlign: 'center',
    marginBottom: 30,
    color: '#666',
  },
  input: {
    borderWidth: 1,
    borderColor: '#ddd',
    padding: 10,
    marginBottom: 15,
    borderRadius: 5,
    backgroundColor: 'white',
  },
  sensorContainer: {
    marginTop: 30,
    padding: 15,
    backgroundColor: 'white',
    borderRadius: 5,
  },
  sensorTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 15,
  },
  sensorData: {
    marginBottom: 15,
    padding: 10,
    backgroundColor: '#f9f9f9',
    borderRadius: 5,
  },
});

export default IoTSensorApp;
