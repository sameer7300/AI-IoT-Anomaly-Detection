#!/usr/bin/env python
"""
Test script for v1.1 features
Tests ensemble models, intelligent alerting, and advanced scoring
"""

import os
import sys
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')
django.setup()

import logging
import numpy as np
from datetime import datetime, timedelta
from django.utils import timezone
from django.contrib.auth.models import User

from apps.ingest.models import Device, SensorReading
from apps.anomalies.ensemble_detector import ensemble_detector
from apps.anomalies.intelligent_alerts import intelligent_alert_manager
from apps.anomalies.models import Anomaly, Alert

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_test_data():
    """Create test device and sensor data."""
    
    print("🔧 Creating test data...")
    
    # Create test user
    user, created = User.objects.get_or_create(
        username='test_user',
        defaults={'email': 'test@example.com', 'first_name': 'Test', 'last_name': 'User'}
    )
    
    # Create test device
    device, created = Device.objects.get_or_create(
        name='TestPhone_v1.1',
        defaults={
            'device_type': 'phone',
            'location': 'Test Lab',
            'owner': user,
            'is_active': True
        }
    )
    
    print(f"✓ Device: {device.name} ({'created' if created else 'exists'})")
    
    # Generate normal sensor data
    base_time = timezone.now() - timedelta(hours=2)
    readings_created = 0
    
    for i in range(100):
        timestamp = base_time + timedelta(minutes=i)
        
        # Normal accelerometer data
        for axis in ['accelerometer_x', 'accelerometer_y', 'accelerometer_z']:
            value = np.random.normal(0, 0.5)  # Normal movement
            
            SensorReading.objects.get_or_create(
                device=device,
                metric_name=axis,
                value=value,
                timestamp=timestamp,
                defaults={'metadata': {'test_data': True}}
            )
            readings_created += 1
        
        # Normal temperature data
        temp_value = np.random.normal(25, 2)  # Normal phone temperature
        SensorReading.objects.get_or_create(
            device=device,
            metric_name='phone_temperature',
            value=temp_value,
            timestamp=timestamp,
            defaults={'metadata': {'test_data': True}}
        )
        readings_created += 1
        
        # Normal battery data
        battery_value = max(10, min(100, 80 - i * 0.1 + np.random.normal(0, 2)))
        SensorReading.objects.get_or_create(
            device=device,
            metric_name='battery_level',
            value=battery_value,
            timestamp=timestamp,
            defaults={'metadata': {'test_data': True}}
        )
        readings_created += 1
    
    print(f"✓ Created {readings_created} sensor readings")
    return device


def test_ensemble_training(device):
    """Test ensemble model training."""
    
    print("\n🤖 Testing Ensemble Model Training...")
    
    try:
        result = ensemble_detector.train_models(device, hours=2)
        
        if result['status'] == 'success':
            print(f"✓ Ensemble training successful!")
            print(f"  - Training samples: {result['training_samples']}")
            print(f"  - Device ID: {result['device_id']}")
            return True
        else:
            print(f"⚠ Training completed with status: {result['status']}")
            print(f"  - Details: {result}")
            return False
            
    except Exception as e:
        print(f"✗ Ensemble training failed: {e}")
        return False


def test_ensemble_detection(device):
    """Test ensemble anomaly detection."""
    
    print("\n🔍 Testing Ensemble Anomaly Detection...")
    
    # Create anomalous readings
    anomalous_readings = []
    
    # High accelerometer reading (phone dropped)
    anomalous_reading = SensorReading.objects.create(
        device=device,
        metric_name='accelerometer_x',
        value=8.0,  # Very high acceleration
        timestamp=timezone.now(),
        metadata={'test_anomaly': True}
    )
    anomalous_readings.append(anomalous_reading)
    
    # High temperature reading
    temp_reading = SensorReading.objects.create(
        device=device,
        metric_name='phone_temperature',
        value=55.0,  # Overheating
        timestamp=timezone.now(),
        metadata={'test_anomaly': True}
    )
    anomalous_readings.append(temp_reading)
    
    results = []
    
    for reading in anomalous_readings:
        try:
            result = ensemble_detector.detect_anomaly(reading)
            results.append({
                'reading': reading,
                'result': result
            })
            
            print(f"📊 Detection result for {reading.metric_name}:")
            print(f"  - Is Anomaly: {result.get('is_anomaly', False)}")
            print(f"  - Anomaly Score: {result.get('anomaly_score', 0):.3f}")
            print(f"  - Confidence: {result.get('confidence', 0):.3f}")
            print(f"  - Severity: {result.get('severity', 'unknown')}")
            
            if 'individual_scores' in result:
                print("  - Model Breakdown:")
                for model, score in result['individual_scores'].items():
                    print(f"    * {model}: {score:.3f}")
            
        except Exception as e:
            print(f"✗ Detection failed for {reading.metric_name}: {e}")
    
    return results


def test_intelligent_alerting(device):
    """Test intelligent alerting system."""
    
    print("\n🚨 Testing Intelligent Alerting...")
    
    # Create test anomaly
    anomaly = Anomaly.objects.create(
        device=device,
        metric_name='accelerometer_x',
        anomaly_score=0.85,
        threshold=0.6,
        detected_at=timezone.now(),
        description="Test anomaly for intelligent alerting",
        severity='high',
        status='new',
        metadata={
            'confidence': 0.9,
            'individual_scores': {
                'statistical': 0.8,
                'autoencoder': 0.9,
                'lstm': 0.7,
                'isolation_forest': 0.85
            },
            'test_anomaly': True
        }
    )
    
    try:
        # Test intelligent alert processing
        alert = intelligent_alert_manager.process_anomaly(anomaly)
        
        if alert:
            print(f"✓ Intelligent alert created: {alert.id}")
            print(f"  - Subject: {alert.subject}")
            print(f"  - Priority: {alert.priority}")
            print(f"  - Status: {alert.status}")
            print(f"  - Confidence: {alert.metadata.get('confidence', 'N/A')}")
            return True
        else:
            print("⚠ Anomaly was filtered - no alert created")
            return False
            
    except Exception as e:
        print(f"✗ Intelligent alerting failed: {e}")
        return False


def test_alert_statistics():
    """Test alert statistics."""
    
    print("\n📈 Testing Alert Statistics...")
    
    try:
        stats = intelligent_alert_manager.get_alert_statistics()
        
        print("Alert Statistics:")
        print(f"  - Total Anomalies: {stats['total_anomalies']}")
        print(f"  - Total Alerts: {stats['total_alerts']}")
        print(f"  - Overall Alert Rate: {stats['overall_alert_rate']}%")
        print(f"  - Recent 24h Anomalies: {stats['recent_24h_anomalies']}")
        print(f"  - Recent 24h Alerts: {stats['recent_24h_alerts']}")
        print(f"  - Recent Alert Rate: {stats['recent_alert_rate']}%")
        print(f"  - Filtering Effectiveness: {stats['filtering_effectiveness']}%")
        
        return True
        
    except Exception as e:
        print(f"✗ Statistics failed: {e}")
        return False


def cleanup_test_data():
    """Clean up test data."""
    
    print("\n🧹 Cleaning up test data...")
    
    try:
        # Delete test readings
        deleted_readings = SensorReading.objects.filter(
            metadata__test_data=True
        ).delete()
        
        deleted_anomaly_readings = SensorReading.objects.filter(
            metadata__test_anomaly=True
        ).delete()
        
        # Delete test anomalies
        deleted_anomalies = Anomaly.objects.filter(
            metadata__test_anomaly=True
        ).delete()
        
        print(f"✓ Cleaned up test data")
        print(f"  - Readings: {deleted_readings[0] if deleted_readings[0] else 0}")
        print(f"  - Anomaly readings: {deleted_anomaly_readings[0] if deleted_anomaly_readings[0] else 0}")
        print(f"  - Anomalies: {deleted_anomalies[0] if deleted_anomalies[0] else 0}")
        
    except Exception as e:
        print(f"⚠ Cleanup warning: {e}")


def main():
    """Main test function."""
    
    print("🚀 Starting v1.1 Feature Tests")
    print("=" * 50)
    
    # Create test data
    device = create_test_data()
    
    # Test results
    results = {
        'ensemble_training': False,
        'ensemble_detection': False,
        'intelligent_alerting': False,
        'alert_statistics': False
    }
    
    try:
        # Test ensemble training
        results['ensemble_training'] = test_ensemble_training(device)
        
        # Test ensemble detection
        detection_results = test_ensemble_detection(device)
        results['ensemble_detection'] = len(detection_results) > 0
        
        # Test intelligent alerting
        results['intelligent_alerting'] = test_intelligent_alerting(device)
        
        # Test statistics
        results['alert_statistics'] = test_alert_statistics()
        
    finally:
        # Cleanup
        cleanup_test_data()
    
    # Summary
    print("\n" + "=" * 50)
    print("🎯 v1.1 Test Results Summary")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✓ PASS" if passed_test else "✗ FAIL"
        print(f"{test_name.replace('_', ' ').title()}: {status}")
        if passed_test:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All v1.1 features working correctly!")
        return True
    else:
        print("⚠ Some tests failed - check implementation")
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
