"""
App configuration for models API.
"""

from django.apps import AppConfig


class ModelsApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.models_api'
    verbose_name = 'ML Models API'
