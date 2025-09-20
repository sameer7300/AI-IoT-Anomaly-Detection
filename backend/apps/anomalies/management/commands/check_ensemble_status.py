"""
Management command to check ensemble detector status
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from apps.ingest.models import Device
from apps.anomalies.ensemble_detector import ensemble_detector


class Command(BaseCommand):
    help = 'Check ensemble detector status for all devices'

    def add_arguments(self, parser):
        parser.add_argument(
            '--device-id',
            type=str,
            help='Check status for specific device ID',
        )

    def handle(self, *args, **options):
        device_id = options.get('device_id')

        self.stdout.write(
            self.style.SUCCESS('🔍 Checking Ensemble Detector Status')
        )
        self.stdout.write('=' * 50)

        if device_id:
            # Check specific device
            try:
                device = Device.objects.get(id=device_id)
                devices = [device]
                self.stdout.write(f'Checking device: {device.name}')
            except Device.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Device with ID {device_id} not found')
                )
                return
        else:
            # Check all active devices
            devices = Device.objects.filter(is_active=True)
            self.stdout.write(f'Found {devices.count()} active devices')

        if not devices.exists():
            self.stdout.write(
                self.style.WARNING('No active devices found')
            )
            return

        total_devices = len(devices)
        trained_devices = 0
        
        for device in devices:
            self.stdout.write(f'\n--- Device: {device.name} ---')
            
            # Check recent readings
            recent_readings = device.readings.filter(
                timestamp__gte=timezone.now() - timedelta(hours=24)
            ).count()
            
            total_readings = device.readings.count()
            
            self.stdout.write(f'📊 Readings: {total_readings} total, {recent_readings} in last 24h')
            
            # Check ensemble model status
            try:
                device_models = ensemble_detector._get_device_models(str(device.id))
                is_trained = device_models.get('trained', False)
                
                if is_trained:
                    self.stdout.write(
                        self.style.SUCCESS('✅ Ensemble models: TRAINED')
                    )
                    trained_devices += 1
                else:
                    self.stdout.write(
                        self.style.WARNING('⚠️  Ensemble models: NOT TRAINED')
                    )
                
                # Show model details if available
                if 'autoencoder' in device_models:
                    self.stdout.write('🤖 Available models:')
                    for model_name in ['autoencoder', 'lstm', 'isolation_forest']:
                        if model_name in device_models:
                            self.stdout.write(f'   - {model_name.title()}')
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Error checking models: {e}')
                )

        # Summary
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write('📈 SUMMARY')
        self.stdout.write('=' * 50)
        
        self.stdout.write(f'Total Devices: {total_devices}')
        self.stdout.write(f'Trained Devices: {trained_devices}')
        self.stdout.write(f'Untrained Devices: {total_devices - trained_devices}')
        
        if trained_devices == total_devices:
            self.stdout.write(
                self.style.SUCCESS('🎉 All devices have trained ensemble models!')
            )
        elif trained_devices == 0:
            self.stdout.write(
                self.style.ERROR('❌ No devices have trained models')
            )
            self.stdout.write('💡 Run: python manage.py train_ensemble_models')
        else:
            self.stdout.write(
                self.style.WARNING(f'⚠️  {total_devices - trained_devices} devices need training')
            )
            self.stdout.write('💡 Run: python manage.py train_ensemble_models')
        
        # Training percentage
        training_percentage = (trained_devices / total_devices * 100) if total_devices > 0 else 0
        self.stdout.write(f'Training Coverage: {training_percentage:.1f}%')
        
        if training_percentage >= 100:
            self.stdout.write(
                self.style.SUCCESS('🚀 v1.1 Ensemble AI is fully operational!')
            )
        else:
            self.stdout.write(
                self.style.WARNING('🔧 v1.1 Ensemble AI needs training to be fully operational')
            )
