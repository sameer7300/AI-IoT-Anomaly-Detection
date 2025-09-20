#!/usr/bin/env python
"""
Quick test to verify device.readings relationship works
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')
django.setup()

from apps.ingest.models import Device, SensorReading
from django.contrib.auth.models import User

def test_device_readings_relationship():
    """Test that device.readings works correctly."""
    
    print("🧪 Testing Device.readings relationship...")
    
    # Get or create a test user
    user, created = User.objects.get_or_create(
        username='test_user',
        defaults={'email': 'test@example.com'}
    )
    
    # Get or create a test device
    device, created = Device.objects.get_or_create(
        name='Test Device',
        defaults={
            'device_type': 'accelerometer',
            'owner': user,
            'api_key': 'test-api-key-123'
        }
    )
    
    print(f"Device: {device.name}")
    
    # Test the readings relationship
    try:
        total_readings = device.readings.count()
        print(f"✅ device.readings.count() works: {total_readings} readings")
        
        # Test filtering
        from django.utils import timezone
        from datetime import timedelta
        
        recent_readings = device.readings.filter(
            timestamp__gte=timezone.now() - timedelta(hours=24)
        ).count()
        print(f"✅ device.readings.filter() works: {recent_readings} recent readings")
        
        return True
        
    except AttributeError as e:
        print(f"❌ AttributeError: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    """Run the test."""
    print("🚀 Testing Device Model Relationships")
    print("=" * 40)
    
    success = test_device_readings_relationship()
    
    if success:
        print("\n✅ All tests passed!")
        print("The ensemble_status API should now work correctly.")
    else:
        print("\n❌ Tests failed!")
        print("There may be an issue with the Device model relationship.")
    
    return success

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
