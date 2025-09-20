# 📱 Connect Your Phone to IoT Anomaly Detection Platform

## 🚀 Quick Setup Guide

### **Step 1: Find Your Computer's IP Address**

**Windows:**
```bash
ipconfig
```
Look for "IPv4 Address" (e.g., 192.168.1.100)

**Mac/Linux:**
```bash
ifconfig
```
Look for "inet" address

### **Step 2: Update Django Settings**

Add your IP address to Django's `ALLOWED_HOSTS`:

```python
# In backend/django_project/settings.py
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '192.168.1.100']  # Add your IP
```

### **Step 3: Start Django Server**

```bash
cd backend
python manage.py runserver 0.0.0.0:8000
```

---

## 📱 **Option A: Phone as Sensor Device (Recommended)**

### **Method 1: Python Script (Android with Termux)**

1. **Install Termux** on Android from F-Droid or Google Play
2. **Setup Python in Termux:**
   ```bash
   pkg update
   pkg install python
   pip install requests
   ```

3. **Copy the script** to your phone and run:
   ```bash
   python phone_sensor.py
   ```

4. **Enter your computer's IP** when prompted

### **Method 2: React Native App**

1. **Install React Native CLI:**
   ```bash
   npm install -g react-native-cli
   ```

2. **Create new project:**
   ```bash
   react-native init IoTSensorApp
   cd IoTSensorApp
   ```

3. **Install sensor dependencies:**
   ```bash
   npm install react-native-sensors
   react-native link react-native-sensors
   ```

4. **Replace App.js** with the provided code
5. **Update the IP address** in the code
6. **Run the app:**
   ```bash
   react-native run-android
   ```

---

## 🌐 **Option B: Web Dashboard Access**

### **Access from Phone Browser**

1. **Open browser** on your phone
2. **Navigate to:** `http://YOUR_COMPUTER_IP:3000`
   - Example: `http://192.168.1.100:3000`
3. **Login** with: `admin` / `admin123`

### **Make it Mobile-Friendly**

The React app is already responsive, but you can add PWA features:

1. **Add to Home Screen** capability
2. **Offline support**
3. **Push notifications**

---

## 📊 **Option C: Phone Sensor Data Types**

Your phone can send various sensor data:

### **Motion Sensors:**
- Accelerometer (movement, orientation)
- Gyroscope (rotation)
- Magnetometer (compass)

### **Environment Sensors:**
- Ambient light
- Proximity
- Pressure (if available)

### **System Metrics:**
- Battery level
- CPU usage
- Memory usage
- Network signal strength
- GPS location

### **Custom Metrics:**
- Step count
- Heart rate (if available)
- Screen time
- App usage patterns

---

## 🔧 **Troubleshooting**

### **Connection Issues:**

1. **Check firewall** - Allow port 8000 and 3000
2. **Same network** - Phone and computer on same WiFi
3. **IP address** - Make sure it's correct
4. **Django settings** - IP in ALLOWED_HOSTS

### **CORS Issues:**

Add to Django settings:
```python
CORS_ALLOWED_ORIGINS = [
    "http://192.168.1.100:3000",  # Your IP
    "http://localhost:3000",
]
```

### **Authentication:**

- Use the admin credentials: `admin` / `admin123`
- Or create a new user account

---

## 🎯 **What You'll See**

Once connected, your phone will:

1. **Appear as a device** in the dashboard
2. **Send real-time data** every few seconds
3. **Trigger anomaly detection** if unusual patterns detected
4. **Show up in charts** and analytics

### **Anomaly Examples:**

- **Sudden movement** (drop detection)
- **Battery drain** (unusual usage)
- **Temperature spike** (overheating)
- **Signal loss** (connectivity issues)

---

## 🚀 **Advanced Features**

### **Custom Sensors:**

Add your own sensor types by modifying the Python script:

```python
# Custom sensor example
def read_custom_sensor():
    # Your sensor reading logic
    return sensor_value

# Send custom data
client.send_sensor_data("custom_metric", read_custom_sensor())
```

### **Real-time Alerts:**

Set up alert rules in the dashboard to get notified when:
- Phone battery is low
- Unusual movement detected
- Temperature too high
- etc.

---

## 📱 **Next Steps**

1. **Choose your method** (Python script, React Native, or web access)
2. **Follow the setup steps** for your chosen method
3. **Start sending data** and monitor in the dashboard
4. **Set up alert rules** for your phone metrics
5. **Explore the analytics** and anomaly detection features

Happy monitoring! 🎉
