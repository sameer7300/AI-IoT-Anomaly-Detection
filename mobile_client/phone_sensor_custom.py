#!/usr/bin/env python3
"""
Phone Sensor Client - Customized for IP 192.168.0.101
Send phone sensor data to IoT Anomaly Detection Platform
"""

import requests
import json
import time
import random
import uuid
from datetime import datetime
import platform

class PhoneSensorClient:
    def __init__(self, api_base_url="http://192.168.0.101:8000", device_name="MyPhone"):
        """Initialize the phone sensor client with your specific IP."""
        self.api_base_url = api_base_url.rstrip('/')
        self.device_name = device_name
        self.device_id = None
        self.auth_token = None
        self.device_api_key = None
        
        # Generate a unique device ID
        self.unique_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{platform.node()}-{device_name}"))
        
        print(f"🔗 Connecting to: {self.api_base_url}")
    
    def authenticate(self, username="admin", password="admin123"):
        """Authenticate with the platform."""
        print("🔐 Authenticating...")
        try:
            response = requests.post(f"{self.api_base_url}/api/auth/login/", {
                "username": username,
                "password": password
            }, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data['token']
                print(f"✅ Authenticated as {data['user']['username']}")
                return True
            else:
                print(f"❌ Authentication failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Connection error: {e}")
            print("💡 Make sure your computer's Django server is running on 192.168.0.101:8000")
            return False
    
    def register_device(self):
        """Register the phone as a device."""
        if not self.auth_token:
            print("❌ Not authenticated")
            return False
        
        print("📱 Registering phone as device...")
        headers = {"Authorization": f"Token {self.auth_token}"}
        
        device_data = {
            "name": self.device_name,
            "device_type": "other",  # Using 'other' since 'smartphone' is not allowed
            "description": f"Smartphone sensor client - {platform.system()} - Multi-sensor device",
            "location": "Mobile Device",
            "sampling_rate": 1.0,
            "is_active": True,
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/api/ingest/devices/",
                json=device_data,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 201:
                device = response.json()
                self.device_id = device['id']
                self.device_api_key = device['api_key']  # Store the device API key
                print(f"✅ Device registered: {device['name']} (ID: {self.device_id})")
                print(f"🔑 Device API Key: {self.device_api_key[:8]}...")
                print(f"🎯 Your phone will now appear in the dashboard!")
                return True
            else:
                print(f"❌ Device registration failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Registration error: {e}")
            return False
    
    def send_sensor_data(self, metric_name, value, metadata=None):
        """Send sensor data to the platform."""
        if not self.device_id or not self.device_api_key:
            return False
        
        headers = {"Authorization": f"Device-Key {self.device_api_key}"}
        
        sensor_data = {
            "device_id": self.device_id,
            "metric_name": metric_name,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        try:
            response = requests.post(
                f"{self.api_base_url}/api/ingest/readings/",
                json=sensor_data,
                headers=headers,
                timeout=5
            )
            
            if response.status_code == 201:
                return True
            else:
                print(f"❌ Failed to send {metric_name}: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Data sending error: {e}")
            return False
    
    def simulate_phone_sensors(self):
        """Simulate various phone sensors with realistic data."""
        print("\n📱 Starting phone sensor simulation...")
        print("📊 Sending data every 3 seconds...")
        print("🛑 Press Ctrl+C to stop\n")
        
        step_counter = 0
        battery_base = random.uniform(60, 90)
        
        while True:
            try:
                current_time = datetime.now().strftime('%H:%M:%S')
                
                # Simulate accelerometer (movement detection)
                # Normal phone lying flat: x≈0, y≈0, z≈9.8 (gravity)
                # Accelerometer data (simulating phone movement)
                # Occasionally simulate a phone drop/shake for anomaly testing
                if random.random() < 0.05:  # 5% chance of anomaly
                    accel_x = random.uniform(-5.0, 5.0)  # High movement - ANOMALY!
                    accel_y = random.uniform(-5.0, 5.0)  # High movement - ANOMALY!
                    accel_z = random.uniform(5.0, 15.0)  # Unusual gravity reading
                    print("🚨 SIMULATING PHONE DROP/SHAKE ANOMALY!")
                else:
                    accel_x = random.uniform(-1.0, 1.0)
                    accel_y = random.uniform(-1.0, 1.0)
                    accel_z = random.uniform(9.0, 10.0)  # Gravity + small variations
                
                success_count = 0
                
                # Send accelerometer data
                if self.send_sensor_data("accelerometer_x", accel_x):
                    success_count += 1
                if self.send_sensor_data("accelerometer_y", accel_y):
                    success_count += 1
                if self.send_sensor_data("accelerometer_z", accel_z):
                    success_count += 1
                
                # Simulate battery level (slowly decreasing)
                battery_base -= random.uniform(0, 0.1)
                # Occasionally simulate low battery for anomaly testing
                if random.random() < 0.02:  # 2% chance of low battery anomaly
                    battery_level = random.uniform(5, 12)  # LOW BATTERY ANOMALY!
                    print("🔋 SIMULATING LOW BATTERY ANOMALY!")
                else:
                    battery_level = max(15, battery_base + random.uniform(-2, 2))
                if self.send_sensor_data("battery_level", battery_level):
                    success_count += 1
                
                # Phone temperature (Celsius)
                # Occasionally simulate overheating for anomaly testing
                if random.random() < 0.03:  # 3% chance of overheating anomaly
                    phone_temp = random.uniform(50, 60)  # OVERHEATING ANOMALY!
                    print("🔥 SIMULATING PHONE OVERHEATING ANOMALY!")
                else:
                    phone_temp = random.uniform(25, 40)
                
                if self.send_sensor_data("phone_temperature", phone_temp):
                    success_count += 1
                
                # Simulate network signal strength
                signal_strength = random.uniform(-80, -40)  # dBm
                if self.send_sensor_data("signal_strength", signal_strength):
                    success_count += 1
                
                # Simulate step count
                step_counter += random.randint(0, 5)
                if self.send_sensor_data("step_count", step_counter):
                    success_count += 1
                
                # Simulate memory usage
                memory_usage = random.uniform(40, 85)  # Percentage
                if self.send_sensor_data("memory_usage", memory_usage):
                    success_count += 1
                
                # Status update
                if success_count > 0:
                    print(f"📡 {current_time} - Sent {success_count}/8 metrics | "
                          f"Accel: ({accel_x:.1f}, {accel_y:.1f}, {accel_z:.1f}) | "
                          f"Battery: {battery_level:.1f}% | Temp: {phone_temp:.1f}°C")
                else:
                    print(f"❌ {current_time} - Failed to send data")
                
                time.sleep(3)  # Send data every 3 seconds
                
            except KeyboardInterrupt:
                print("\n🛑 Stopping sensor simulation...")
                print("👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error in sensor loop: {e}")
                print("🔄 Retrying in 5 seconds...")
                time.sleep(5)

def main():
    print("📱 IoT Anomaly Detection - Phone Sensor Client")
    print("=" * 55)
    print("🔗 Server: http://192.168.0.101:8000")
    print("📱 Device: Phone Sensor")
    print("=" * 55)
    
    device_name = input("\n📝 Enter device name (default: MyPhone): ").strip()
    if not device_name:
        device_name = "MyPhone"
    
    print(f"\n🚀 Initializing {device_name}...")
    
    # Initialize client
    client = PhoneSensorClient(device_name=device_name)
    
    # Test connection and authenticate
    if not client.authenticate():
        print("\n💡 Troubleshooting tips:")
        print("   1. Make sure Django server is running: python manage.py runserver 0.0.0.0:8000")
        print("   2. Check if your phone and computer are on the same WiFi network")
        print("   3. Verify the IP address 192.168.0.101 is correct")
        return
    
    # Register device
    if not client.register_device():
        print("❌ Failed to register device")
        return
    
    print(f"\n🎉 Setup complete! Your phone '{device_name}' is now connected!")
    print("🌐 Check the dashboard at: http://192.168.0.101:3000")
    print("📊 Your phone should appear in the Devices section")
    
    # Start sending sensor data
    client.simulate_phone_sensors()

if __name__ == "__main__":
    main()
