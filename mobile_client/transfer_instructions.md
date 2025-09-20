# 📱 Transfer Script to Your Phone

## Method 1: Email/Cloud
1. Email `phone_sensor_custom.py` to yourself
2. Download on your phone
3. Save in Downloads folder

## Method 2: USB Transfer
1. Connect phone to computer via USB
2. Copy `phone_sensor_custom.py` to phone storage
3. Remember the location

## Method 3: Create on Phone Directly
If you have Termux installed, you can create the file directly:

1. Open Termux
2. Run: `nano phone_sensor.py`
3. Copy-paste the code from phone_sensor_custom.py
4. Save with Ctrl+X, Y, Enter

## Method 4: Simple HTTP Server
From your computer, run:
```bash
cd mobile_client
python -m http.server 8080
```

Then on your phone, go to: `http://192.168.0.101:8080`
Download the `phone_sensor_custom.py` file.
