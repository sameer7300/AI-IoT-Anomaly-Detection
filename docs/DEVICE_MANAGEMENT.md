# 📱 Device Management Guide

## 🚀 **How to Add Devices to the IoT Anomaly Detection Platform**

There are **4 ways** to add devices to the platform:

---

## 🖥️ **Method 1: Web Interface (Easiest)**

### **Step 1: Access Device Management**
1. Open the frontend: http://localhost:3000
2. Navigate to **"Devices"** page
3. Click **"Add Device"** button

### **Step 2: Fill Device Information**
- **Device Name**: e.g., "Factory Temperature Sensor 1"
- **Device Type**: Choose from:
  - `temperature` - Temperature sensors
  - `vibration` - Vibration sensors  
  - `pressure` - Pressure sensors
  - `humidity` - Humidity sensors
  - `accelerometer` - Accelerometer sensors
  - `gyroscope` - Gyroscope sensors
  - `other` - Other sensor types
- **Description**: Optional description
- **Location**: Physical location (e.g., "Factory Floor A")
- **Sampling Rate**: Expected data frequency (Hz)
- **Range**: Expected min/max values (optional)

### **Step 3: Save & Get API Key**
- Click **"Add Device"**
- **⚠️ IMPORTANT**: Copy the generated **API Key** - you'll need it to send data!

---

## 🔧 **Method 2: Management Command**

### **Create the Command File**
Create: `backend/apps/ingest/management/commands/add_device.py`

```python
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.ingest.models import Device

class Command(BaseCommand):
    help = 'Add a new IoT device to the system'

    def add_arguments(self, parser):
        parser.add_argument('name', type=str, help='Device name')
        parser.add_argument('device_type', type=str, help='Device type')
        parser.add_argument('--owner', type=str, help='Owner username (default: admin)')
        parser.add_argument('--description', type=str, help='Device description')
        parser.add_argument('--location', type=str, help='Device location')

    def handle(self, *args, **options):
        # Get owner
        owner_username = options.get('owner', 'admin')
        try:
            owner = User.objects.get(username=owner_username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User "{owner_username}" not found'))
            return

        # Create device
        device = Device.objects.create(
            name=options['name'],
            device_type=options['device_type'],
            owner=owner,
            description=options.get('description', ''),
            location=options.get('location', ''),
        )

        self.stdout.write(self.style.SUCCESS(f'✅ Device created!'))
        self.stdout.write(f'Device ID: {device.id}')
        self.stdout.write(f'API Key: {device.api_key}')
```

### **Usage**
```bash
cd backend

# Basic device
python manage.py add_device "Temperature Sensor 1" temperature

# With details
python manage.py add_device "Vibration Monitor" vibration \
  --description "Factory machine vibration sensor" \
  --location "Production Line A" \
  --owner admin
```

---

## 🌐 **Method 3: REST API**

### **Create Device via API**
```bash
# Get authentication token first
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "your_password"}'

# Create device
curl -X POST http://localhost:8000/api/ingest/devices/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "name": "Temperature Sensor 1",
    "device_type": "temperature",
    "description": "Factory temperature monitoring",
    "location": "Factory Floor A",
    "sampling_rate": 1.0,
    "expected_range_min": 0,
    "expected_range_max": 100
  }'
```

### **Response Example**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "name": "Temperature Sensor 1",
  "device_type": "temperature",
  "description": "Factory temperature monitoring",
  "location": "Factory Floor A",
  "api_key": "dev_1234567890abcdef",
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "sampling_rate": 1.0,
  "expected_range_min": 0.0,
  "expected_range_max": 100.0
}
```

---

## 🐍 **Method 4: Django Shell**

### **Interactive Device Creation**
```bash
cd backend
python manage.py shell
```

```python
from django.contrib.auth.models import User
from apps.ingest.models import Device

# Get user
user = User.objects.get(username='admin')

# Create device
device = Device.objects.create(
    name='Temperature Sensor 1',
    device_type='temperature',
    description='Factory temperature monitoring',
    location='Factory Floor A',
    owner=user,
    sampling_rate=1.0,
    expected_range_min=0,
    expected_range_max=100
)

print(f"Device created: {device.id}")
print(f"API Key: {device.api_key}")
```

---

## 📊 **Sending Sensor Data**

Once you have a device and API key, you can send sensor data:

### **Single Reading**
```bash
curl -X POST http://localhost:8000/api/ingest/sensor-readings/ \
  -H "Content-Type: application/json" \
  -H "Authorization: DeviceAPIKey YOUR_DEVICE_API_KEY" \
  -d '{
    "metric_name": "temperature",
    "value": 23.5,
    "unit": "°C",
    "timestamp": "2024-01-15T10:30:00Z"
  }'
```

### **Bulk Readings**
```bash
curl -X POST http://localhost:8000/api/ingest/sensor-readings/bulk_create/ \
  -H "Content-Type: application/json" \
  -H "Authorization: DeviceAPIKey YOUR_DEVICE_API_KEY" \
  -d '{
    "readings": [
      {
        "metric_name": "temperature",
        "value": 23.5,
        "unit": "°C",
        "timestamp": "2024-01-15T10:30:00Z"
      },
      {
        "metric_name": "temperature", 
        "value": 24.1,
        "unit": "°C",
        "timestamp": "2024-01-15T10:31:00Z"
      }
    ]
  }'
```

---

## 🔍 **Device Management**

### **List All Devices**
```bash
curl -X GET http://localhost:8000/api/ingest/devices/ \
  -H "Authorization: Token YOUR_TOKEN"
```

### **Get Device Details**
```bash
curl -X GET http://localhost:8000/api/ingest/devices/DEVICE_ID/ \
  -H "Authorization: Token YOUR_TOKEN"
```

### **Update Device**
```bash
curl -X PATCH http://localhost:8000/api/ingest/devices/DEVICE_ID/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "name": "Updated Device Name",
    "location": "New Location"
  }'
```

### **Regenerate API Key**
```bash
curl -X POST http://localhost:8000/api/ingest/devices/DEVICE_ID/regenerate_api_key/ \
  -H "Authorization: Token YOUR_TOKEN"
```

### **Delete Device**
```bash
curl -X DELETE http://localhost:8000/api/ingest/devices/DEVICE_ID/ \
  -H "Authorization: Token YOUR_TOKEN"
```

---

## 📱 **Simulated Device Example**

### **Python Script to Simulate Device**
Create: `simulate_device.py`

```python
import requests
import time
import random
from datetime import datetime

# Device configuration
DEVICE_API_KEY = "your_device_api_key_here"
BASE_URL = "http://localhost:8000"

def send_sensor_data():
    """Send simulated sensor data."""
    
    # Generate random temperature data
    temperature = round(random.uniform(20.0, 30.0), 1)
    
    data = {
        "metric_name": "temperature",
        "value": temperature,
        "unit": "°C",
        "timestamp": datetime.now().isoformat() + "Z"
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"DeviceAPIKey {DEVICE_API_KEY}"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/ingest/sensor-readings/",
            json=data,
            headers=headers
        )
        
        if response.status_code == 201:
            print(f"✅ Sent: {temperature}°C")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Connection error: {e}")

# Send data every 5 seconds
if __name__ == "__main__":
    print("🚀 Starting device simulation...")
    print("Press Ctrl+C to stop")
    
    try:
        while True:
            send_sensor_data()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 Device simulation stopped")
```

### **Run Simulation**
```bash
pip install requests
python simulate_device.py
```

---

## 🎯 **Quick Start Example**

### **Complete Workflow**
```bash
# 1. Create user (if needed)
cd backend
python manage.py createsuperuser

# 2. Start servers
python manage.py runserver &
cd ../frontend && npm start &

# 3. Add device via web interface
# - Go to http://localhost:3000/devices
# - Click "Add Device"
# - Fill form and save
# - Copy API key

# 4. Send test data
curl -X POST http://localhost:8000/api/ingest/sensor-readings/ \
  -H "Content-Type: application/json" \
  -H "Authorization: DeviceAPIKey YOUR_API_KEY" \
  -d '{
    "metric_name": "temperature",
    "value": 25.0,
    "unit": "°C"
  }'

# 5. Check dashboard
# - Go to http://localhost:3000
# - See your device and data!
```

---

## 🔧 **Device Types & Use Cases**

| Device Type | Use Cases | Example Metrics |
|-------------|-----------|-----------------|
| `temperature` | HVAC, Industrial monitoring | temperature, heat_index |
| `vibration` | Machine health, Earthquake | vibration_x, vibration_y, vibration_z |
| `pressure` | Tire pressure, Hydraulics | pressure, psi |
| `humidity` | Agriculture, Weather | humidity, moisture |
| `accelerometer` | Motion detection, Impact | accel_x, accel_y, accel_z |
| `gyroscope` | Orientation, Rotation | gyro_x, gyro_y, gyro_z |
| `other` | Custom sensors | any_metric_name |

---

## 🚨 **Troubleshooting**

### **Common Issues**

#### **"Device not found" Error**
- Check device ID is correct
- Ensure device belongs to authenticated user

#### **"Invalid API Key" Error**
- Verify API key is correct
- Use `DeviceAPIKey` prefix in Authorization header
- Regenerate API key if needed

#### **"Permission denied" Error**
- Check user authentication token
- Ensure user owns the device

#### **Device not showing in dashboard**
- Check device `is_active` status
- Verify recent sensor data exists
- Check WebSocket connection

### **Debug Commands**
```bash
# Check device status
python manage.py shell
>>> from apps.ingest.models import Device
>>> Device.objects.all()

# Check recent readings
>>> from apps.ingest.models import SensorReading
>>> SensorReading.objects.order_by('-timestamp')[:5]

# Check API key
>>> device = Device.objects.get(name='Your Device Name')
>>> print(device.api_key)
```

---

## 🎉 **Success!**

You now have multiple ways to add devices to your IoT anomaly detection platform:

1. **🖥️ Web Interface** - User-friendly GUI
2. **🔧 Management Command** - Scriptable CLI
3. **🌐 REST API** - Programmatic integration  
4. **🐍 Django Shell** - Direct database access

Choose the method that best fits your workflow! 🚀
