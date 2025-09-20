"""
Management command to create alert rules for phone sensors.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.anomalies.models import AlertRule
from apps.ingest.models import Device

class Command(BaseCommand):
    help = 'Create alert rules for phone sensor anomalies'

    def handle(self, *args, **options):
        try:
            # Get admin user
            admin_user = User.objects.get(username='admin')
            
            # Get phone device
            phone_device = Device.objects.filter(
                owner=admin_user,
                name__icontains='phone'
            ).first()
            
            if not phone_device:
                self.stdout.write(
                    self.style.ERROR('No phone device found. Make sure your phone is registered.')
                )
                return
            
            # Create alert rules for phone sensors
            alert_rules = [
                {
                    'name': 'High Severity Anomalies',
                    'description': 'Alert when high severity anomalies are detected on any device',
                    'condition_type': 'severity_gte',
                    'condition_value': 'high',
                    'channels': ['email', 'websocket'],
                    'is_active': True,
                    'cooldown_minutes': 30,
                },
                {
                    'name': 'Medium Severity Anomalies',
                    'description': 'Alert when medium or high severity anomalies are detected',
                    'condition_type': 'severity_gte',
                    'condition_value': 'medium',
                    'channels': ['websocket'],
                    'is_active': True,
                    'cooldown_minutes': 60,
                },
                {
                    'name': 'Phone Device Anomalies',
                    'description': 'Alert for any anomalies on phone-type devices',
                    'condition_type': 'device_type',
                    'condition_value': 'other',  # Phone is registered as 'other' type
                    'channels': ['email', 'websocket'],
                    'is_active': True,
                    'cooldown_minutes': 15,
                },
                {
                    'name': 'Battery Level Anomalies',
                    'description': 'Alert for battery-related anomalies',
                    'condition_type': 'metric_name',
                    'condition_value': 'battery_level',
                    'channels': ['websocket'],
                    'is_active': True,
                    'cooldown_minutes': 45,
                },
                {
                    'name': 'Temperature Anomalies',
                    'description': 'Alert for temperature-related anomalies',
                    'condition_type': 'metric_name',
                    'condition_value': 'phone_temperature',
                    'channels': ['email', 'websocket'],
                    'is_active': True,
                    'cooldown_minutes': 20,
                },
            ]
            
            created_count = 0
            for rule_data in alert_rules:
                # Add the admin user as creator and recipient
                rule_data['created_by'] = admin_user
                
                rule, created = AlertRule.objects.get_or_create(
                    name=rule_data['name'],
                    condition_type=rule_data['condition_type'],
                    defaults=rule_data
                )
                
                # Add admin as recipient
                if created:
                    rule.recipients.add(admin_user)
                
                if created:
                    created_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'Created alert rule: {rule.name}')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(f'Alert rule already exists: {rule.name}')
                    )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully created {created_count} new alert rules for phone sensors'
                )
            )
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Admin user not found. Please create a superuser first.')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating alert rules: {e}')
            )
