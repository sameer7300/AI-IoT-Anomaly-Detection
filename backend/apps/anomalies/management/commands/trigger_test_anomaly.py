"""
Management command to trigger a test anomaly and alert.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from apps.ingest.models import Device, SensorReading
from apps.anomalies.simple_detector import detector

class Command(BaseCommand):
    help = 'Trigger a test anomaly and alert'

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
                    self.style.ERROR('No phone device found.')
                )
                return
            
            # Create a high accelerometer reading that should trigger anomaly
            test_reading = SensorReading.objects.create(
                device=phone_device,
                metric_name='accelerometer_x',
                value=6.5,  # High value that should trigger anomaly
                timestamp=timezone.now()
            )
            
            self.stdout.write(f"Created test reading: {test_reading.metric_name} = {test_reading.value}")
            
            # Run anomaly detection
            anomalies = detector.detect_anomalies(test_reading)
            
            if anomalies:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Triggered {len(anomalies)} anomalies!')
                )
                for anomaly in anomalies:
                    self.stdout.write(f"  - {anomaly.severity}: {anomaly.description}")
            else:
                self.stdout.write(
                    self.style.WARNING('No anomalies detected. Value might not be high enough.')
                )
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Admin user not found.')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error: {e}')
            )
