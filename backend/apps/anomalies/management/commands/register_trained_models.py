"""
Management command to register already trained models in the database.
"""

import os
import pickle
import torch
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.anomalies.models import AnomalyDetectionModel


class Command(BaseCommand):
    help = 'Register already trained models in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--models-dir',
            type=str,
            default='ml_service/models/saved',
            help='Directory containing trained models'
        )

    def handle(self, *args, **options):
        models_dir = options['models_dir']
        
        if not os.path.exists(models_dir):
            self.stdout.write(
                self.style.ERROR(f'Models directory does not exist: {models_dir}')
            )
            return

        # Get or create a system user for model registration
        system_user, created = User.objects.get_or_create(
            username='system',
            defaults={
                'email': 'system@anomaly-detection.local',
                'first_name': 'System',
                'last_name': 'User'
            }
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS('Created system user for model registration')
            )

        # Find all .pth model files
        model_files = [f for f in os.listdir(models_dir) if f.endswith('.pth')]
        
        self.stdout.write(f'Found {len(model_files)} model files')

        for model_file in model_files:
            try:
                # Parse model name
                model_name = model_file.replace('.pth', '')
                parts = model_name.split('_')
                
                if len(parts) >= 3:
                    device_type = parts[0]
                    metric_name = parts[1]
                    model_type = parts[2]
                else:
                    self.stdout.write(
                        self.style.WARNING(f'Skipping {model_file} - invalid name format')
                    )
                    continue

                # Check if model already exists
                existing_model = AnomalyDetectionModel.objects.filter(
                    device_type=device_type,
                    metric_name=metric_name,
                    model_type=model_type
                ).first()

                if existing_model:
                    self.stdout.write(
                        self.style.WARNING(f'Model already exists: {model_name}')
                    )
                    continue

                # Load metadata if available
                metadata_file = os.path.join(models_dir, f'{model_name}_metadata.pkl')
                metadata = {}
                if os.path.exists(metadata_file):
                    try:
                        with open(metadata_file, 'rb') as f:
                            metadata = pickle.load(f)
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(f'Could not load metadata for {model_name}: {e}')
                        )

                # Create model record
                model_path = os.path.join(models_dir, model_file)
                
                db_model = AnomalyDetectionModel.objects.create(
                    name=f"{device_type.title()} {metric_name.title()} {model_type.title()}",
                    model_type=model_type,
                    device_type=device_type,
                    metric_name=metric_name,
                    version='1.0.0',
                    status='active',
                    file_path=model_path,
                    window_size=metadata.get('window_size', 50),
                    threshold=0.7,
                    hyperparameters=metadata.get('config', {}),
                    training_accuracy=metadata.get('evaluation', {}).get('accuracy', 0.0),
                    precision=metadata.get('evaluation', {}).get('precision', 0.0),
                    recall=metadata.get('evaluation', {}).get('recall', 0.0),
                    f1_score=metadata.get('evaluation', {}).get('f1_score', 0.0),
                    created_by=system_user
                )

                self.stdout.write(
                    self.style.SUCCESS(f'Registered model: {db_model.name} (ID: {db_model.id})')
                )

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error registering {model_file}: {e}')
                )

        self.stdout.write(
            self.style.SUCCESS('Model registration completed!')
        )
