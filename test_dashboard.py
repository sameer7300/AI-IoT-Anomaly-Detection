#!/usr/bin/env python3
"""
Quick test script to send data and verify dashboard updates
"""

import requests
import time
import json
from datetime import datetime

# Your device credentials
API_KEY = "XUfIy0uh_e6-GHvPCo94hnU0L83ygsKsM-o6-XNRX4IUKMBIQwnpJikFsV9xBEhU"
DEVICE_ID = "9341ba95-c7aa-4887-9fe3-efbf3472472d"
BASE_URL = "http://localhost:8000"

def send_test_data():
    """Send test sensor readings to verify dashboard updates."""
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Device-Key {API_KEY}"
    }
    
    # Test data points
    test_readings = [
        {"metric_name": "temperature", "value": 22.5, "unit": "°C"},
        {"metric_name": "temperature", "value": 45.0, "unit": "°C"},  # Anomaly
        {"metric_name": "humidity", "value": 55.0, "unit": "%"},
        {"metric_name": "pressure", "value": 1013.2, "unit": "hPa"},
        {"metric_name": "acceleration_x", "value": 0.2, "unit": "g"},
        {"metric_name": "acceleration_x", "value": 5.5, "unit": "g"},  # Anomaly
        {"metric_name": "vibration", "value": 1.2, "unit": "m/s²"},
        {"metric_name": "vibration", "value": 8.5, "unit": "m/s²"},   # Anomaly
    ]
    
    print(f"🚀 Starting dashboard test with {len(test_readings)} readings...")
    print(f"📡 Using device: {DEVICE_ID}")
    print(f"🔑 API Key: {API_KEY[:20]}...")
    print()
    
    success_count = 0
    error_count = 0
    
    for i, reading in enumerate(test_readings, 1):
        # Add device_id and timestamp
        data = {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now().isoformat(),
            **reading
        }
        
        try:
            response = requests.post(
                f"{BASE_URL}/api/ingest/readings/",
                headers=headers,
                json=data
            )
            
            if response.status_code == 201:
                success_count += 1
                anomaly_flag = "🚨 ANOMALY" if reading["value"] > 40 or reading["value"] > 5 else "✅ Normal"
                print(f"[{i:2d}/8] {anomaly_flag} - {reading['metric_name']}: {reading['value']}{reading['unit']}")
            else:
                error_count += 1
                print(f"[{i:2d}/8] ❌ Error {response.status_code}: {response.text}")
                
        except Exception as e:
            error_count += 1
            print(f"[{i:2d}/8] ❌ Exception: {e}")
        
        # Small delay between readings
        time.sleep(1)
    
    print()
    print("📊 Test Summary:")
    print(f"   ✅ Successful: {success_count}")
    print(f"   ❌ Errors: {error_count}")
    print(f"   📈 Success Rate: {(success_count/(success_count+error_count)*100):.1f}%")
    print()
    print("🎯 Check your dashboard at: http://localhost:3000")
    print("   - Real-time Data Flow should show 8 data points")
    print("   - Device Activity should show your device")
    print("   - Anomalies should be detected for high values")
    print("   - Severity Analysis should show different levels")

if __name__ == "__main__":
    send_test_data()
