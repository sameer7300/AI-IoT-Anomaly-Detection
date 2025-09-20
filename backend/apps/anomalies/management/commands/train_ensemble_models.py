"""
Management command to train ensemble models for v1.1
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
import logging

from apps.ingest.models import Device
from apps.anomalies.ensemble_detector import ensemble_detector

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Train ensemble models for anomaly detection (v1.1 feature)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--device-id',
            type=str,
            help='Train models for specific device ID',
        )
        parser.add_argument(
            '--hours',
            type=int,
            default=48,
            help='Hours of historical data to use for training (default: 48)',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force retrain even if models exist',
        )

    def handle(self, *args, **options):
        device_id = options.get('device_id')
        hours = options.get('hours', 48)
        force = options.get('force', False)

        self.stdout.write(
            self.style.SUCCESS(f'Starting ensemble model training (using {hours} hours of data)')
        )

        if device_id:
            # Train for specific device
            try:
                device = Device.objects.get(id=device_id)
                self.train_device_models(device, hours, force)
            except Device.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Device with ID {device_id} not found')
                )
                return
        else:
            # Train for all active devices
            devices = Device.objects.filter(is_active=True)
            
            if not devices.exists():
                self.stdout.write(
                    self.style.WARNING('No active devices found')
                )
                return

            self.stdout.write(f'Found {devices.count()} active devices')
            
            for device in devices:
                self.train_device_models(device, hours, force)

        self.stdout.write(
            self.style.SUCCESS('Ensemble model training completed!')
        )

    def train_device_models(self, device, hours, force):
        """Train ensemble models for a specific device."""
        
        self.stdout.write(f'\n--- Training models for device: {device.name} ---')
        
        # Check if device has enough data
        since = timezone.now() - timedelta(hours=hours)
        reading_count = device.readings.filter(timestamp__gte=since).count()
        
        if reading_count < 100:
            self.stdout.write(
                self.style.WARNING(
                    f'Device {device.name} has insufficient data ({reading_count} readings). '
                    f'Need at least 100 readings for training.'
                )
            )
            return

        self.stdout.write(f'Device has {reading_count} readings for training')

        try:
            # Train ensemble models
            result = ensemble_detector.train_models(device, hours=hours)
            
            if result['status'] == 'success':
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Successfully trained ensemble models for {device.name}\n'
                        f'  - Training samples: {result["training_samples"]}\n'
                        f'  - Device ID: {result["device_id"]}'
                    )
                )
            elif result['status'] == 'insufficient_data':
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ Insufficient data for {device.name} '
                        f'({result["count"]} readings)'
                    )
                )
            elif result['status'] == 'insufficient_processed_data':
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ Insufficient processed data for {device.name} '
                        f'({result["count"]} processed samples)'
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(f'✗ Training failed for {device.name}: {result}')
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Error training models for {device.name}: {str(e)}')
            )
            logger.error(f'Training error for device {device.name}: {str(e)}', exc_info=True)
