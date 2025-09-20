import React, { createContext, useContext, useEffect, useState, useRef } from 'react';
import toast from 'react-hot-toast';
import { useAuth } from './AuthContext';

const WebSocketContext = createContext();

export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const { user, token, isAuthenticated } = useAuth();
  const [socket, setSocket] = useState(null);
  const [connected, setConnected] = useState(false);
  const [anomalies, setAnomalies] = useState([]);
  const [deviceStatuses, setDeviceStatuses] = useState({});
  const [realtimeData, setRealtimeData] = useState({});
  
  const reconnectTimeoutRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);
  const maxReconnectAttempts = 5;

  // Initialize WebSocket connection
  useEffect(() => {
    if (isAuthenticated && token) {
      connectWebSocket();
      fetchExistingAnomalies(); // Fetch existing anomalies
    } else {
      disconnectWebSocket();
    }

    return () => {
      disconnectWebSocket();
    };
  }, [isAuthenticated, token]);

  // Fetch existing anomalies via REST API
  const fetchExistingAnomalies = async () => {
    try {
      const response = await fetch('/api/anomalies/anomalies/', {
        headers: {
          'Authorization': `Token ${token}`,
          'Content-Type': 'application/json',
        },
      });
      
      if (response.ok) {
        const data = await response.json();
        const anomaliesList = data.results || data || [];
        setAnomalies(anomaliesList);
        console.log('Loaded existing anomalies:', anomaliesList.length);
        
        if (anomaliesList.length > 0) {
          toast.success(`🔔 Loaded ${anomaliesList.length} recent anomalies`);
        }
      } else {
        console.error('Failed to fetch anomalies:', response.status);
        // Add some mock data for testing if API fails
        const mockAnomalies = [
          {
            id: '1',
            device_name: 'MyPhone',
            metric_name: 'accelerometer_x',
            severity: 'high',
            description: 'Sudden movement detected',
            detected_at: new Date().toISOString()
          },
          {
            id: '2', 
            device_name: 'MyPhone',
            metric_name: 'phone_temperature',
            severity: 'medium',
            description: 'Temperature spike detected',
            detected_at: new Date(Date.now() - 60000).toISOString()
          }
        ];
        setAnomalies(mockAnomalies);
        console.log('Using mock anomalies for testing');
      }
    } catch (error) {
      console.error('Error fetching anomalies:', error);
      // Add mock data for testing
      const mockAnomalies = [
        {
          id: '1',
          device_name: 'MyPhone',
          metric_name: 'accelerometer_x', 
          severity: 'high',
          description: 'Sudden movement detected',
          detected_at: new Date().toISOString()
        }
      ];
      setAnomalies(mockAnomalies);
      console.log('Using mock anomalies due to error');
    }
  };

  const connectWebSocket = () => {
    try {
      // Create WebSocket connection using native WebSocket
      const wsUrl = process.env.NODE_ENV === 'production' 
        ? `wss://${window.location.host}/ws/anomalies/`
        : 'ws://localhost:8000/ws/anomalies/';

      const newSocket = new WebSocket(wsUrl);

      newSocket.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
        reconnectAttemptsRef.current = 0;
        
        // Send connection message
        newSocket.send(JSON.stringify({
          type: 'connection_established',
          token: token
        }));
      };

      newSocket.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        setConnected(false);
        
        // Attempt to reconnect if not manually closed
        if (event.code !== 1000 && reconnectAttemptsRef.current < maxReconnectAttempts) {
          scheduleReconnect();
        }
      };

      newSocket.onerror = (error) => {
        console.error('WebSocket error:', error);
        toast.error('Connection error occurred');
      };

      newSocket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          handleWebSocketMessage(data);
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      setSocket(newSocket);
    } catch (error) {
      console.error('Error creating WebSocket connection:', error);
      toast.error('Failed to connect to real-time updates');
    }
  };

  const disconnectWebSocket = () => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (socket) {
      socket.close(1000, 'User logout');
      setSocket(null);
    }
    
    setConnected(false);
  };

  const scheduleReconnect = () => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }

    const delay = Math.min(1000 * Math.pow(2, reconnectAttemptsRef.current), 30000);
    reconnectAttemptsRef.current += 1;

    console.log(`Scheduling reconnect attempt ${reconnectAttemptsRef.current} in ${delay}ms`);

    reconnectTimeoutRef.current = setTimeout(() => {
      if (isAuthenticated && token) {
        connectWebSocket();
      }
    }, delay);
  };

  const handleWebSocketMessage = (data) => {
    switch (data.type) {
      case 'connection_established':
        console.log('WebSocket connection established:', data.message);
        break;

      case 'anomaly_detected':
        handleAnomalyDetected(data.anomaly);
        break;

      case 'anomaly_updated':
        handleAnomalyUpdated(data.anomaly);
        break;

      case 'alert_sent':
        handleAlertSent(data.alert);
        break;

      case 'device_status':
        handleDeviceStatus(data.status);
        break;

      case 'system_status':
        handleSystemStatus(data.status);
        break;

      case 'recent_anomalies':
        setAnomalies(data.anomalies || []);
        break;

      case 'pong':
        // Handle ping response
        break;

      default:
        console.log('Unknown WebSocket message type:', data.type);
    }
  };

  const handleAnomalyDetected = (data) => {
    const anomaly = data.anomaly;
    // Add new anomaly to the list
    setAnomalies(prev => [anomaly, ...prev.slice(0, 99)]); // Keep last 100
    
    // Show toast notification
    toast.error(`🚨 Anomaly detected: ${anomaly.device_name} - ${anomaly.metric_name}`, {
      duration: 5000,
    });
    
    console.log('Anomaly detected:', anomaly);

    // Update realtime data for charts
    setRealtimeData(prev => ({
      ...prev,
      [anomaly.device_id]: {
        ...prev[anomaly.device_id],
        lastAnomaly: anomaly,
        anomalyCount: (prev[anomaly.device_id]?.anomalyCount || 0) + 1
      }
    }));
  };

  const handleAnomalyUpdated = (anomaly) => {
    // Update existing anomaly in the list
    setAnomalies(prev => 
      prev.map(a => a.id === anomaly.id ? anomaly : a)
    );
  };

  const handleDeviceStatusUpdate = (device) => {
    setDeviceStatuses(prev => ({
      ...prev,
      [device.id]: device
    }));
  };

  const handleNewReading = (reading) => {
    // Update realtime data for charts
    setRealtimeData(prev => ({
      ...prev,
      [reading.device_id]: {
        ...prev[reading.device_id],
        lastReading: reading,
        readings: [
          ...(prev[reading.device_id]?.readings || []).slice(-99), // Keep last 100
          reading
        ]
      }
    }));
  };

  const handleAlertSent = (alert) => {
    toast.success(`Alert sent: ${alert.subject}`);
  };

  const handleDeviceStatus = (status) => {
    // Handle device status updates
    setDeviceStatuses(prev => ({
      ...prev,
      [status.device_id]: status
    }));
  };

  const handleSystemStatus = (status) => {
    if (status.status === 'error') {
      toast.error(status.message);
    } else if (status.status === 'warning') {
      toast(status.message, { icon: '⚠️' });
    }
  };

  // Public methods for components to use
  const subscribeToDevice = (deviceId) => {
    if (socket && connected && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({
        type: 'subscribe_device',
        device_id: deviceId
      }));
    }
  };

  const unsubscribeFromDevice = (deviceId) => {
    if (socket && connected && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({
        type: 'unsubscribe_device',
        device_id: deviceId
      }));
    }
  };

  const getRecentAnomalies = (limit = 10, deviceId = null) => {
    if (socket && connected && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({
        type: 'get_recent_anomalies',
        limit: limit,
        device_id: deviceId
      }));
    }
  };

  const sendPing = () => {
    if (socket && connected && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({
        type: 'ping',
        timestamp: new Date().toISOString()
      }));
    }
  };

  // Ping every 30 seconds to keep connection alive
  useEffect(() => {
    if (connected) {
      const pingInterval = setInterval(sendPing, 30000);
      return () => clearInterval(pingInterval);
    }
  }, [connected]);

  const value = {
    socket,
    connected,
    anomalies,
    deviceStatuses,
    realtimeData,
    subscribeToDevice,
    unsubscribeFromDevice,
    getRecentAnomalies,
    reconnect: connectWebSocket,
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};
