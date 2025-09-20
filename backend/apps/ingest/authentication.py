"""
Custom authentication for device API keys.
"""

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth.models import AnonymousUser
from .models import Device


class DeviceUser:
    """
    A simple user-like object for device authentication.
    """
    def __init__(self, device):
        self.device = device
        self.is_authenticated = True
        self.is_anonymous = False
    
    def __str__(self):
        return f"Device: {self.device.name}"


class DeviceAPIKeyAuthentication(BaseAuthentication):
    """
    Custom authentication class for device API keys.
    
    Devices authenticate using their API key in the Authorization header:
    Authorization: Device-Key <api_key>
    """
    
    keyword = 'Device-Key'
    
    def authenticate(self, request):
        """
        Authenticate the request using device API key.
        """
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        
        if not auth_header:
            return None
        
        try:
            keyword, api_key = auth_header.split(' ', 1)
        except ValueError:
            return None
        
        if keyword != self.keyword:
            return None
        
        return self.authenticate_credentials(api_key)
    
    def authenticate_credentials(self, api_key):
        """
        Authenticate the API key and return the device user.
        """
        try:
            device = Device.objects.get(api_key=api_key, is_active=True)
        except Device.DoesNotExist:
            raise AuthenticationFailed('Invalid device API key')
        
        # Update last seen timestamp
        device.update_last_seen()
        
        return (DeviceUser(device), None)
    
    def authenticate_header(self, request):
        """
        Return a string to be used as the value of the `WWW-Authenticate`
        header in a `401 Unauthenticated` response.
        """
        return self.keyword
