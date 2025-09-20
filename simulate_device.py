#!/usr/bin/env python3
"""
IoT Device Simulator for Anomaly Detection Platform
Simulates various sensor types sending data to the platform
"""

import requests
import time
import random
import json
import argparse
from datetime import datetime, timedelta
import sys

class DeviceSimulator:
    def __init__(self, api_key, device_id, base_url="http://localhost:8000", device_type="temperature"):
        self.api_key = api_key
        self.device_id = device_id
        self.base_url = base_url
        self.device_type = device_type
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Device-Key {api_key}"
        })
        
    def generate_sensor_data(self):
        """Generate realistic sensor data based on device type."""
        timestamp = datetime.now().isoformat() + "Z"
        
        if self.device_type == "temperature":
            # Normal: 20-25°C, anomalies: <15°C or >35°C
            if random.random() < 0.05:  # 5% anomaly rate
                value = random.choice([
                    random.uniform(10, 14),  # Too cold
                    random.uniform(36, 45)   # Too hot
                ])
            else:
                value = random.uniform(20, 25)
            
            return {
                "device_id": self.device_id,
                "metric_name": "temperature",
                "value": round(value, 1),
                "unit": "°C",
                "timestamp": timestamp
            }
            
        elif self.device_type == "vibration":
            # Normal: 0-2, anomalies: >5
            if random.random() < 0.08:  # 8% anomaly rate
                value = random.uniform(5, 15)  # High vibration
            else:
                value = random.uniform(0, 2)
            
            return {
                "device_id": self.device_id,
                "metric_name": "vibration",
                "value": round(value, 2),
                "unit": "m/s²",
                "timestamp": timestamp
            }
            
        elif self.device_type == "pressure":
            # Normal: 1000-1020 hPa, anomalies: <980 or >1040
            if random.random() < 0.06:  # 6% anomaly rate
                value = random.choice([
                    random.uniform(950, 979),   # Low pressure
                    random.uniform(1041, 1080) # High pressure
                ])
            else:
                value = random.uniform(1000, 1020)
            
            return {
                "device_id": self.device_id,
                "metric_name": "pressure",
                "value": round(value, 1),
                "unit": "hPa",
                "timestamp": timestamp
            }
            
        elif self.device_type == "humidity":
            # Normal: 40-60%, anomalies: <20% or >80%
            if random.random() < 0.07:  # 7% anomaly rate
                value = random.choice([
                    random.uniform(10, 19),  # Too dry
                    random.uniform(81, 95)   # Too humid
                ])
            else:
                value = random.uniform(40, 60)
            
            return {
                "device_id": self.device_id,
                "metric_name": "humidity",
                "value": round(value, 1),
                "unit": "%",
                "timestamp": timestamp
            }
            
        elif self.device_type == "accelerometer":
            # Normal: -1 to 1 g, anomalies: >3g (impact/shock)
            if random.random() < 0.04:  # 4% anomaly rate
                value = random.uniform(3, 8)  # Impact detected
            else:
                value = random.uniform(-1, 1)
            
            return {
                "device_id": self.device_id,
                "metric_name": "acceleration",
                "value": round(value, 2),
                "unit": "g",
                "timestamp": timestamp
            }
            
        else:  # Default/other
            # Generic sensor with occasional spikes
            if random.random() < 0.05:
                value = random.uniform(80, 100)  # Anomaly
            else:
                value = random.uniform(0, 50)    # Normal
            
            return {
                "device_id": self.device_id,
                "metric_name": "sensor_value",
                "value": round(value, 2),
                "unit": "units",
                "timestamp": timestamp
            }
    
    def send_data(self, data):
        """Send sensor data to the platform."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/ingest/readings/",
                json=data
            )
            
            if response.status_code == 201:
                return True, f"✅ Sent: {data['value']}{data['unit']}"
            else:
                return False, f"❌ Error {response.status_code}: {response.text}"
                
        except requests.exceptions.ConnectionError:
            return False, "❌ Connection error: Is the server running?"
        except Exception as e:
            return False, f"❌ Unexpected error: {e}"
    
    def send_bulk_data(self, count=10):
        """Send multiple readings at once."""
        readings = []
        for i in range(count):
            data = self.generate_sensor_data()
            # Adjust timestamp to simulate historical data
            timestamp = datetime.now() - timedelta(seconds=i*5)
            data['timestamp'] = timestamp.isoformat() + "Z"
            readings.append(data)
        
        bulk_data = {"readings": readings}
        
        try:
            response = self.session.post(
                f"{self.base_url}/api/ingest/sensor-readings/bulk_create/",
                json=bulk_data
            )
            
            if response.status_code == 201:
                return True, f"✅ Sent {count} bulk readings"
            else:
                return False, f"❌ Bulk error {response.status_code}: {response.text}"
                
        except Exception as e:
            return False, f"❌ Bulk error: {e}"
    
    def run_simulation(self, interval=5, duration=None):
        """Run continuous simulation."""
        print(f"🚀 Starting {self.device_type} device simulation...")
        print(f"📡 Sending data every {interval} seconds")
        print(f"🔑 Using API key: {self.api_key[:8]}...")
        print("Press Ctrl+C to stop\n")
        
        start_time = time.time()
        sent_count = 0
        error_count = 0
        
        try:
            while True:
                # Check duration limit
                if duration and (time.time() - start_time) > duration:
                    break
                
                # Generate and send data
                data = self.generate_sensor_data()
                success, message = self.send_data(data)
                
                if success:
                    sent_count += 1
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
                else:
                    error_count += 1
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print(f"\n🛑 Simulation stopped by user")
        
        # Summary
        total_time = time.time() - start_time
        print(f"\n📊 Simulation Summary:")
        print(f"   Duration: {total_time:.1f} seconds")
        print(f"   Messages sent: {sent_count}")
        print(f"   Errors: {error_count}")
        print(f"   Success rate: {(sent_count/(sent_count+error_count)*100):.1f}%" if (sent_count+error_count) > 0 else "N/A")


def main():
    parser = argparse.ArgumentParser(description='IoT Device Simulator')
    parser.add_argument('api_key', help='Device API key')
    parser.add_argument('device_id', help='Device UUID')
    parser.add_argument('--type', choices=['temperature', 'vibration', 'pressure', 'humidity', 'accelerometer', 'other'], 
                       default='temperature', help='Device type (default: temperature)')
    parser.add_argument('--interval', type=int, default=5, help='Seconds between readings (default: 5)')
    parser.add_argument('--duration', type=int, help='Simulation duration in seconds (default: infinite)')
    parser.add_argument('--bulk', type=int, help='Send N bulk readings and exit')
    parser.add_argument('--url', default='http://localhost:8000', help='Server URL (default: http://localhost:8000)')
    
    args = parser.parse_args()
    
    # Create simulator
    simulator = DeviceSimulator(
        api_key=args.api_key,
        device_id=args.device_id,
        base_url=args.url,
        device_type=args.type
    )
    
    if args.bulk:
        # Send bulk data and exit
        print(f"📦 Sending {args.bulk} bulk readings...")
        success, message = simulator.send_bulk_data(args.bulk)
        print(message)
        sys.exit(0 if success else 1)
    else:
        # Run continuous simulation
        simulator.run_simulation(
            interval=args.interval,
            duration=args.duration
        )


if __name__ == "__main__":
    main()
