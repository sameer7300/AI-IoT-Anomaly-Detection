"""
Management command to test anomaly detection and create sample anomalies.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from apps.ingest.models import Device, SensorReading
from apps.anomalies.models import Anomaly, Alert
from apps.anomalies.simple_detector import detector
from datetime import timedelta

class Command(BaseCommand):
    help = 'Test anomaly detection and create sample anomalies'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-samples',
            action='store_true',
            help='Create sample anomalies for testing',
        )

    def handle(self, *args, **options):
        try:
            # Get admin user and phone device
            admin_user = User.objects.get(username='admin')
            phone_device = Device.objects.filter(
                owner=admin_user,
                name__icontains='phone'
            ).first()
            
            if not phone_device:
                self.stdout.write(
                    self.style.ERROR('No phone device found. Make sure your phone is registered.')
                )
                return
            
            self.stdout.write(f"Found device: {phone_device.name} (ID: {phone_device.id})")
            
            # Check recent readings
            recent_readings = SensorReading.objects.filter(
                device=phone_device,
                timestamp__gte=timezone.now() - timedelta(minutes=10)
            ).order_by('-timestamp')[:10]
            
            self.stdout.write(f"Recent readings: {recent_readings.count()}")
            
            for reading in recent_readings:
                self.stdout.write(f"  {reading.metric_name}: {reading.value} at {reading.timestamp}")
            
            # Check existing anomalies
            existing_anomalies = Anomaly.objects.filter(device=phone_device).order_by('-detected_at')[:5]
            self.stdout.write(f"Existing anomalies: {existing_anomalies.count()}")
            
            for anomaly in existing_anomalies:
                self.stdout.write(f"  {anomaly.metric_name}: {anomaly.severity} - {anomaly.description}")
            
            # Create sample anomalies if requested
            if options['create_samples']:
                self.create_sample_anomalies(phone_device)
            
            # Test detector on recent readings
            if recent_readings.exists():
                self.stdout.write("\nTesting detector on recent readings:")
                for reading in recent_readings[:3]:
                    anomalies = detector.detect_anomalies(reading)
                    if anomalies:
                        self.stdout.write(
                            self.style.SUCCESS(f"Detected {len(anomalies)} anomalies for {reading.metric_name}")
                        )
                    else:
                        self.stdout.write(f"No anomalies detected for {reading.metric_name} = {reading.value}")
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Admin user not found.')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error: {e}')
            )
    
    def create_sample_anomalies(self, device):
        """Create sample anomalies for testing."""
        self.stdout.write("Creating sample anomalies...")
        
        # Import required models
        from apps.ingest.models import DataWindow
        from apps.anomalies.models import AnomalyDetectionModel
        
        # Create or get a model
        model, _ = AnomalyDetectionModel.objects.get_or_create(
            name="Test Detector",
            model_type="statistical",
            device_type=device.device_type,
            metric_name="accelerometer_x",
            defaults={
                'file_path': '/dev/null',
                'status': 'active',
                'created_by': device.owner,
                'version': '1.0',
                'threshold': 3.0
            }
        )
        
        # Create a data window
        window_start = timezone.now() - timedelta(minutes=1)
        window_end = timezone.now()
        
        data_window = DataWindow.objects.create(
            device=device,
            metric_name='accelerometer_x',
            start_time=window_start,
            end_time=window_end,
            window_size=1,
            mean_value=5.5,
            std_value=0.0,
            min_value=5.5,
            max_value=5.5,
            features={'reading_value': 5.5},
            is_processed=True
        )
        
        # Create a sample reading with high accelerometer value
        high_accel_reading = SensorReading.objects.create(
            device=device,
            metric_name='accelerometer_x',
            value=5.5,  # High value that should trigger anomaly
            timestamp=timezone.now()
        )
        
        # Create anomaly manually
        anomaly1 = Anomaly.objects.create(
            device=device,
            data_window=data_window,
            model=model,
            metric_name='accelerometer_x',
            anomaly_score=0.9,
            threshold=3.0,
            severity='high',
            start_time=window_start,
            end_time=window_end,
            description='Sample phone drop anomaly for testing',
            status='new',
            raw_data={'reading_value': 5.5, 'threshold': 3.0}
        )
        
        # Create overheating anomaly
        temp_reading = SensorReading.objects.create(
            device=device,
            metric_name='phone_temperature',
            value=55.0,  # High temperature
            timestamp=timezone.now()
        )
        
        # Create another data window for temperature
        temp_window = DataWindow.objects.create(
            device=device,
            metric_name='phone_temperature',
            start_time=window_start,
            end_time=window_end,
            window_size=1,
            mean_value=55.0,
            std_value=0.0,
            min_value=55.0,
            max_value=55.0,
            features={'reading_value': 55.0},
            is_processed=True
        )
        
        # Create temperature model
        temp_model, _ = AnomalyDetectionModel.objects.get_or_create(
            name="Test Temp Detector",
            model_type="statistical",
            device_type=device.device_type,
            metric_name="phone_temperature",
            defaults={
                'file_path': '/dev/null',
                'status': 'active',
                'created_by': device.owner,
                'version': '1.0',
                'threshold': 45.0
            }
        )
        
        anomaly2 = Anomaly.objects.create(
            device=device,
            data_window=temp_window,
            model=temp_model,
            metric_name='phone_temperature',
            anomaly_score=0.85,
            threshold=45.0,
            severity='high',
            start_time=window_start,
            end_time=window_end,
            description='Sample phone overheating anomaly for testing',
            status='new',
            raw_data={'reading_value': 55.0, 'threshold': 45.0}
        )
        
        # Create alerts for these anomalies
        alert1 = Alert.objects.create(
            anomaly=anomaly1,
            alert_type='anomaly_detected',
            severity='high',
            subject='Phone Drop Detected',
            message='Your phone experienced a sudden movement that may indicate a drop.',
            recipient_email='admin@example.com',
            status='sent',
            sent_at=timezone.now()
        )
        
        alert2 = Alert.objects.create(
            anomaly=anomaly2,
            alert_type='anomaly_detected',
            severity='high',
            subject='Phone Overheating Alert',
            message='Your phone temperature is critically high.',
            recipient_email='admin@example.com',
            status='sent',
            sent_at=timezone.now()
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'Created 2 sample anomalies and 2 alerts')
        )
