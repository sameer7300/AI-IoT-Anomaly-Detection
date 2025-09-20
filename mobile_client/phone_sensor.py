#!/usr/bin/env python3
"""
Phone Sensor Client - Send phone sensor data to IoT Anomaly Detection Platform
This script can run on Android (using Termux) or be adapted for other platforms.
"""

import requests
import json
import time
import random
import uuid
from datetime import datetime
import platform

class PhoneSensorClient:
    def __init__(self, api_base_url="http://192.168.1.100:8000", device_name="MyPhone"):
        """
        Initialize the phone sensor client.
        
        Args:
            api_base_url: Your computer's IP address where Django is running
            device_name: Name for your phone device
        """
        self.api_base_url = api_base_url.rstrip('/')
        self.device_name = device_name
        self.device_id = None
        self.auth_token = None
        
        # Generate a unique device ID based on phone info
        self.unique_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{platform.node()}-{device_name}"))
    
    def authenticate(self, username="admin", password="admin123"):
        """Authenticate with the platform."""
        try:
            response = requests.post(f"{self.api_base_url}/api/auth/login/", {
                "username": username,
                "password": password
            })
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data['token']
                print(f"✅ Authenticated as {data['user']['username']}")
                return True
            else:
                print(f"❌ Authentication failed: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return False
    
    def register_device(self):
        """Register the phone as a device."""
        if not self.auth_token:
            print("❌ Not authenticated")
            return False
        
        headers = {"Authorization": f"Token {self.auth_token}"}
        
        device_data = {
            "name": self.device_name,
            "device_type": "smartphone",
            "description": f"Phone sensor client - {platform.system()}",
            "location": "Mobile",
            "sampling_rate": 1.0,
            "is_active": True,
            "metadata": {
                "platform": platform.system(),
                "unique_id": self.unique_id,
                "client_type": "python_sensor"
            }
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/api/ingest/devices/",
                json=device_data,
                headers=headers
            )
            
            if response.status_code == 201:
                device = response.json()
                self.device_id = device['id']
                print(f"✅ Device registered: {device['name']} (ID: {self.device_id})")
                return True
            else:
                print(f"❌ Device registration failed: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Device registration error: {e}")
            return False
    
    def send_sensor_data(self, metric_name, value, metadata=None):
        """Send sensor data to the platform."""
        if not self.device_id or not self.auth_token:
            print("❌ Device not registered or not authenticated")
            return False
        
        headers = {"Authorization": f"Token {self.auth_token}"}
        
        sensor_data = {
            "device_id": self.device_id,
            "metric_name": metric_name,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/api/ingest/sensor-data/",
                json=sensor_data,
                headers=headers
            )
            
            if response.status_code == 201:
                print(f"📊 Sent {metric_name}: {value}")
                return True
            else:
                print(f"❌ Failed to send data: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Data sending error: {e}")
            return False
    
    def simulate_phone_sensors(self):
        """Simulate various phone sensors."""
        print("📱 Starting phone sensor simulation...")
        
        while True:
            try:
                # Simulate accelerometer data (movement detection)
                accel_x = random.uniform(-2.0, 2.0)
                accel_y = random.uniform(-2.0, 2.0)
                accel_z = random.uniform(8.0, 12.0)  # Gravity + movement
                
                self.send_sensor_data("accelerometer_x", accel_x)
                self.send_sensor_data("accelerometer_y", accel_y)
                self.send_sensor_data("accelerometer_z", accel_z)
                
                # Simulate battery level
                battery_level = random.uniform(20, 100)
                self.send_sensor_data("battery_level", battery_level)
                
                # Simulate temperature (phone temperature)
                phone_temp = random.uniform(25, 45)  # Celsius
                self.send_sensor_data("phone_temperature", phone_temp)
                
                # Simulate network signal strength
                signal_strength = random.uniform(-100, -30)  # dBm
                self.send_sensor_data("signal_strength", signal_strength)
                
                # Simulate step count (fitness data)
                step_count = random.randint(0, 50)  # Steps in last minute
                self.send_sensor_data("step_count", step_count)
                
                print(f"📡 Data sent at {datetime.now().strftime('%H:%M:%S')}")
                time.sleep(5)  # Send data every 5 seconds
                
            except KeyboardInterrupt:
                print("\n🛑 Stopping sensor simulation...")
                break
            except Exception as e:
                print(f"❌ Error in sensor loop: {e}")
                time.sleep(5)

def main():
    print("📱 IoT Anomaly Detection - Phone Sensor Client")
    print("=" * 50)
    
    # IMPORTANT: Replace with your computer's IP address
    # Find your IP with: ipconfig (Windows) or ifconfig (Mac/Linux)
    api_url = input("Enter your computer's IP address (e.g., 192.168.1.100): ").strip()
    if not api_url:
        api_url = "192.168.1.100"  # Default
    
    api_url = f"http://{api_url}:8000"
    
    device_name = input("Enter device name (default: MyPhone): ").strip()
    if not device_name:
        device_name = "MyPhone"
    
    # Initialize client
    client = PhoneSensorClient(api_url, device_name)
    
    # Authenticate
    if not client.authenticate():
        return
    
    # Register device
    if not client.register_device():
        return
    
    # Start sending sensor data
    client.simulate_phone_sensors()

if __name__ == "__main__":
    main()
