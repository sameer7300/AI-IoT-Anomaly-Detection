"""
WebSocket consumers for real-time anomaly alerts.
"""

import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Anomaly, Alert

logger = logging.getLogger('anomaly_detection')

User = get_user_model()


class AnomalyConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time anomaly alerts.
    
    Clients can subscribe to receive real-time notifications about:
    - New anomalies detected
    - Anomaly status updates
    - Alert notifications
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        # For development, accept all connections
        # In production, you'd want proper WebSocket authentication
        self.user = self.scope.get('user')
        
        # Accept connection even without authentication for development
        await self.accept()
        
        # If user is not authenticated, we'll handle it gracefully
        if not self.user or not self.user.is_authenticated:
            # For development, create a mock user or handle gracefully
            self.user_group_name = "anonymous_user"
        else:
            # Make sure user.id is available and is a number
            user_id = getattr(self.user, 'id', 'anonymous')
            if hasattr(user_id, '__call__'):  # If it's a lazy object
                try:
                    user_id = user_id() if callable(user_id) else str(user_id)
                except:
                    user_id = 'anonymous'
            self.user_group_name = f"anomalies_user_{user_id}"
        
        # Join user-specific group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        try:
            username = self.user.username if self.user and self.user.is_authenticated else "anonymous"
        except:
            username = "anonymous"
        
        logger.info(f"User {username} connected to anomaly stream")
        
        # Send connection confirmation
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': 'Connected to anomaly stream',
            'user': username
        }))
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'user_group_name'):
            # Leave user-specific group
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
            
            username = self.user.username if self.user and self.user.is_authenticated else "anonymous"
            logger.info(f"User {username} disconnected from anomaly stream")
    
    async def receive(self, text_data):
        """Handle messages from WebSocket client."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'subscribe_device':
                await self.handle_device_subscription(data)
            elif message_type == 'unsubscribe_device':
                await self.handle_device_unsubscription(data)
            elif message_type == 'get_recent_anomalies':
                await self.handle_recent_anomalies_request(data)
            elif message_type == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': data.get('timestamp')
                }))
            else:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': f'Unknown message type: {message_type}'
                }))
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format'
            }))
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {str(e)}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Internal server error'
            }))
    
    async def handle_device_subscription(self, data):
        """Handle device-specific subscription."""
        device_id = data.get('device_id')
        
        if not device_id:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'device_id is required'
            }))
            return
        
        # Verify user owns the device
        device_exists = await self.check_device_ownership(device_id)
        
        if not device_exists:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Device not found or access denied'
            }))
            return
        
        # Join device-specific group
        device_group_name = f"anomalies_device_{device_id}"
        await self.channel_layer.group_add(
            device_group_name,
            self.channel_name
        )
        
        await self.send(text_data=json.dumps({
            'type': 'subscription_confirmed',
            'device_id': device_id,
            'message': f'Subscribed to device {device_id}'
        }))
        
        logger.info(f"User {self.user.username} subscribed to device {device_id}")
    
    async def handle_device_unsubscription(self, data):
        """Handle device-specific unsubscription."""
        device_id = data.get('device_id')
        
        if not device_id:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'device_id is required'
            }))
            return
        
        # Leave device-specific group
        device_group_name = f"anomalies_device_{device_id}"
        await self.channel_layer.group_discard(
            device_group_name,
            self.channel_name
        )
        
        await self.send(text_data=json.dumps({
            'type': 'unsubscription_confirmed',
            'device_id': device_id,
            'message': f'Unsubscribed from device {device_id}'
        }))
        
        logger.info(f"User {self.user.username} unsubscribed from device {device_id}")
    
    async def handle_recent_anomalies_request(self, data):
        """Handle request for recent anomalies."""
        limit = data.get('limit', 10)
        device_id = data.get('device_id')
        
        recent_anomalies = await self.get_recent_anomalies(limit, device_id)
        
        await self.send(text_data=json.dumps({
            'type': 'recent_anomalies',
            'anomalies': recent_anomalies,
            'count': len(recent_anomalies)
        }))
    
    # Group message handlers
    async def anomaly_detected(self, event):
        """Handle new anomaly detection event."""
        await self.send(text_data=json.dumps({
            'type': 'anomaly_detected',
            'anomaly': event['anomaly'],
            'alert': event.get('alert'),
            'timestamp': timezone.now().isoformat()
        }))
    
    async def anomaly_updated(self, event):
        """Handle anomaly status update event."""
        await self.send(text_data=json.dumps({
            'type': 'anomaly_updated',
            'anomaly': event['anomaly'],
            'timestamp': event['timestamp']
        }))
    
    async def alert_sent(self, event):
        """Handle alert notification event."""
        await self.send(text_data=json.dumps({
            'type': 'alert_sent',
            'alert': event['alert'],
            'timestamp': event['timestamp']
        }))
    
    async def system_status(self, event):
        """Handle system status updates."""
        await self.send(text_data=json.dumps({
            'type': 'system_status',
            'status': event['status'],
            'message': event['message'],
            'timestamp': event['timestamp']
        }))
    
    # Database operations
    @database_sync_to_async
    def check_device_ownership(self, device_id):
        """Check if user owns the specified device."""
        from apps.ingest.models import Device
        try:
            # Handle anonymous users
            if not self.user or not self.user.is_authenticated:
                return False
            
            # Get the actual user object if it's a lazy object
            user = self.user
            if hasattr(user, '_wrapped'):
                user = user._wrapped
            
            Device.objects.get(id=device_id, owner=user)
            return True
        except (Device.DoesNotExist, AttributeError):
            return False
    
    @database_sync_to_async
    def get_recent_anomalies(self, limit=10, device_id=None):
        """Get recent anomalies for the user."""
        from .serializers import AnomalySerializer
        
        # Handle anonymous users
        if not self.user or not self.user.is_authenticated:
            return []
        
        # Get the actual user object if it's a lazy object
        user = self.user
        if hasattr(user, '_wrapped'):
            user = user._wrapped
        
        try:
            queryset = Anomaly.objects.filter(device__owner=user)
        except AttributeError:
            return []
        
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        
        recent_anomalies = queryset.order_by('-detected_at')[:limit]
        
        # Serialize anomalies
        serializer = AnomalySerializer(recent_anomalies, many=True)
        return serializer.data


class DeviceStatusConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time device status updates.
    
    Provides live updates about:
    - Device connectivity status
    - Latest sensor readings
    - Device health metrics
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.user = self.scope.get('user')
        
        # Accept connection for development
        await self.accept()
        
        # Join user-specific device status group
        if self.user and self.user.is_authenticated:
            user_id = getattr(self.user, 'id', 'anonymous')
            if hasattr(user_id, '__call__'):  # If it's a lazy object
                try:
                    user_id = user_id() if callable(user_id) else str(user_id)
                except:
                    user_id = 'anonymous'
            self.group_name = f"device_status_user_{user_id}"
            username = self.user.username
        else:
            self.group_name = "device_status_anonymous"
            username = "anonymous"
        
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        logger.info(f"User {username} connected to device status stream")
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )
            
            username = self.user.username if self.user and self.user.is_authenticated else "anonymous"
            logger.info(f"User {username} disconnected from device status stream")
    
    async def receive(self, text_data):
        """Handle messages from WebSocket client."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'get_device_status':
                await self.handle_device_status_request(data)
            elif message_type == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': data.get('timestamp')
                }))
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format'
            }))
    
    async def handle_device_status_request(self, data):
        """Handle device status request."""
        device_statuses = await self.get_device_statuses()
        
        await self.send(text_data=json.dumps({
            'type': 'device_status',
            'devices': device_statuses
        }))
    
    # Group message handlers
    async def device_status_update(self, event):
        """Handle device status update event."""
        await self.send(text_data=json.dumps({
            'type': 'device_status_update',
            'device': event['device'],
            'timestamp': event['timestamp']
        }))
    
    async def new_reading(self, event):
        """Handle new sensor reading event."""
        await self.send(text_data=json.dumps({
            'type': 'new_reading',
            'reading': event['reading'],
            'timestamp': event['timestamp']
        }))
    
    @database_sync_to_async
    def get_device_statuses(self):
        """Get status of all user devices."""
        from apps.ingest.models import Device
        from apps.ingest.serializers import DeviceStatusSerializer
        
        devices = Device.objects.filter(owner=self.user)
        serializer = DeviceStatusSerializer(devices, many=True)
        return serializer.data


# Utility functions for sending WebSocket messages
async def send_anomaly_to_user(user_id, anomaly_data):
    """Send anomaly notification to specific user."""
    from channels.layers import get_channel_layer
    from django.utils import timezone
    
    channel_layer = get_channel_layer()
    
    await channel_layer.group_send(
        f"anomalies_user_{user_id}",
        {
            'type': 'anomaly_detected',
            'anomaly': anomaly_data,
            'timestamp': timezone.now().isoformat()
        }
    )


async def send_anomaly_to_device_subscribers(device_id, anomaly_data):
    """Send anomaly notification to device subscribers."""
    from channels.layers import get_channel_layer
    from django.utils import timezone
    
    channel_layer = get_channel_layer()
    
    await channel_layer.group_send(
        f"anomalies_device_{device_id}",
        {
            'type': 'anomaly_detected',
            'anomaly': anomaly_data,
            'timestamp': timezone.now().isoformat()
        }
    )


async def send_device_status_update(user_id, device_data):
    """Send device status update to user."""
    from channels.layers import get_channel_layer
    from django.utils import timezone
    
    channel_layer = get_channel_layer()
    
    await channel_layer.group_send(
        f"device_status_user_{user_id}",
        {
            'type': 'device_status_update',
            'device': device_data,
            'timestamp': timezone.now().isoformat()
        }
    )
