"""
Management command to add devices via command line
"""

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
        parser.add_argument('--sampling-rate', type=float, default=1.0, help='Sampling rate in Hz')
        parser.add_argument('--min-range', type=float, help='Expected minimum value')
        parser.add_argument('--max-range', type=float, help='Expected maximum value')

    def handle(self, *args, **options):
        # Get or create owner
        owner_username = options.get('owner', 'admin')
        try:
            owner = User.objects.get(username=owner_username)
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User "{owner_username}" not found. Create user first.')
            )
            return

        # Validate device type
        valid_types = [choice[0] for choice in Device.DEVICE_TYPES]
        if options['device_type'] not in valid_types:
            self.stdout.write(
                self.style.ERROR(f'Invalid device type. Choose from: {", ".join(valid_types)}')
            )
            return

        # Create device
        device = Device.objects.create(
            name=options['name'],
            device_type=options['device_type'],
            owner=owner,
            description=options.get('description', ''),
            location=options.get('location', ''),
            sampling_rate=options.get('sampling_rate', 1.0),
            expected_range_min=options.get('min_range'),
            expected_range_max=options.get('max_range'),
        )

        self.stdout.write(
            self.style.SUCCESS(f'✅ Device created successfully!')
        )
        self.stdout.write(f'Device ID: {device.id}')
        self.stdout.write(f'Device Name: {device.name}')
        self.stdout.write(f'Device Type: {device.device_type}')
        self.stdout.write(f'API Key: {device.api_key}')
        self.stdout.write(f'Owner: {device.owner.username}')
        
        self.stdout.write(
            self.style.WARNING('\n⚠️  IMPORTANT: Save the API key - you\'ll need it to send sensor data!')
        )
