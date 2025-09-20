import React, { useState, useEffect } from 'react';
import {
  Grid,
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  IconButton,
  Button,
  LinearProgress,
} from '@mui/material';
import {
  DeviceHub as DevicesIcon,
  Warning as AnomaliesIcon,
  Notifications as AlertsIcon,
  TrendingUp as TrendingUpIcon,
  Refresh as RefreshIcon,
  Timeline as TimelineIcon,
} from '@mui/icons-material';
import { useQuery } from 'react-query';
import axios from 'axios';
import toast from 'react-hot-toast';

import { useWebSocket } from '../contexts/WebSocketContext';
import RealtimeChart from '../components/Charts/RealtimeChart';
import AnomalyList from '../components/Anomalies/AnomalyList';
import DeviceStatusGrid from '../components/Devices/DeviceStatusGrid';

const Dashboard = () => {
  const { connected, anomalies, deviceStatuses, realtimeData } = useWebSocket();
  const [selectedDevice, setSelectedDevice] = useState(null);

  // Fetch dashboard statistics
  const {
    data: dashboardData,
    isLoading,
    error,
    refetch: refetchStats,
  } = useQuery(
    'dashboardStats',
    async () => {
      try {
        const [devicesRes, anomaliesRes, alertsRes] = await Promise.all([
          axios.get('/api/ingest/devices/'),
          axios.get('/api/anomalies/anomalies/statistics/').catch(() => ({ data: { total_anomalies: 0, recent_anomalies: 0, devices_with_anomalies: 0 } })),
          axios.get('/api/anomalies/alerts/').catch(() => ({ data: [] })),
        ]);

        return {
          devices: devicesRes.data,
          anomalies: anomaliesRes.data,
          alerts: alertsRes.data,
        };
      } catch (error) {
        console.error('Dashboard fetch error:', error);
        // Return default data if main devices call fails
        return {
          devices: [],
          anomalies: { total_anomalies: 0, recent_anomalies: 0, devices_with_anomalies: 0 },
          alerts: [],
        };
      }
    },
    {
      refetchInterval: 30000, // Refetch every 30 seconds
      onError: (error) => {
        console.error('Dashboard query error:', error);
      },
    }
  );

  // Get recent anomalies when WebSocket is connected
  const { getRecentAnomalies } = useWebSocket();
  useEffect(() => {
    if (connected) {
      // Add a small delay to ensure WebSocket is fully ready
      const timer = setTimeout(() => {
        getRecentAnomalies(10);
      }, 500);
      
      return () => clearTimeout(timer);
    }
  }, [connected, getRecentAnomalies]);

  const handleRefresh = () => {
    refetchStats();
    if (connected) {
      getRecentAnomalies(10);
    }
    toast.success('Dashboard refreshed');
  };

  const getStatusColor = (severity) => {
    switch (severity) {
      case 'critical':
        return 'error';
      case 'high':
        return 'error';
      case 'medium':
        return 'warning';
      case 'low':
        return 'info';
      default:
        return 'default';
    }
  };

  const StatCard = ({ title, value, icon, color = 'primary', subtitle, loading = false }) => (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
          <Box
            sx={{
              p: 1,
              borderRadius: 1,
              backgroundColor: `${color}.light`,
              color: `${color}.contrastText`,
              mr: 2,
            }}
          >
            {icon}
          </Box>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            {title}
          </Typography>
        </Box>
        
        {loading ? (
          <LinearProgress />
        ) : (
          <>
            <Typography variant="h4" component="div" sx={{ mb: 1 }}>
              {value}
            </Typography>
            {subtitle && (
              <Typography variant="body2" color="text.secondary">
                {subtitle}
              </Typography>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1">
          Dashboard
        </Typography>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Chip
            icon={<TimelineIcon />}
            label={connected ? 'Live Data' : 'Offline'}
            color={connected ? 'success' : 'error'}
            variant="outlined"
          />
          <Button
            variant="outlined"
            startIcon={<RefreshIcon />}
            onClick={handleRefresh}
            disabled={isLoading}
          >
            Refresh
          </Button>
        </Box>
      </Box>

      {/* Statistics Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Active Devices"
            value={dashboardData?.devices?.results?.filter(d => d.is_active).length || 0}
            icon={<DevicesIcon />}
            color="primary"
            subtitle={`${dashboardData?.devices?.count || 0} total devices`}
            loading={isLoading}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Total Anomalies"
            value={dashboardData?.anomalies?.total_anomalies || 0}
            icon={<AnomaliesIcon />}
            color="warning"
            subtitle={`${dashboardData?.anomalies?.recent_anomalies || 0} recent`}
            loading={isLoading}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Active Alerts"
            value={dashboardData?.alerts?.results?.filter(a => a.status === 'sent').length || 0}
            icon={<AlertsIcon />}
            color="error"
            subtitle={`${dashboardData?.alerts?.count || 0} total alerts`}
            loading={isLoading}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Anomaly Rate"
            value={`${((dashboardData?.anomalies?.anomaly_rate_24h || 0) * 100).toFixed(2)}%`}
            icon={<TrendingUpIcon />}
            color="info"
            subtitle="Last 24 hours"
            loading={isLoading}
          />
        </Grid>
      </Grid>

      {/* Main Content */}
      <Grid container spacing={3}>
        {/* Real-time Chart */}
        <Grid item xs={12} lg={8}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6">
                  Real-time Sensor Data
                </Typography>
                {selectedDevice && (
                  <Chip
                    label={selectedDevice.name}
                    onDelete={() => setSelectedDevice(null)}
                    color="primary"
                    variant="outlined"
                  />
                )}
              </Box>
              
              <RealtimeChart
                deviceId={selectedDevice?.id}
                data={selectedDevice ? realtimeData[selectedDevice.id] : null}
                height={400}
              />
            </CardContent>
          </Card>
        </Grid>

        {/* Recent Anomalies */}
        <Grid item xs={12} lg={4}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                <Typography variant="h6">
                  Recent Anomalies
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Chip 
                    label={`${anomalies.length} total`}
                    size="small"
                    color={anomalies.length > 0 ? "error" : "default"}
                    variant="outlined"
                  />
                  <IconButton 
                    size="small" 
                    onClick={() => window.location.reload()}
                    title="Refresh anomalies"
                  >
                    <RefreshIcon />
                  </IconButton>
                </Box>
              </Box>
              
              <AnomalyList
                anomalies={anomalies.slice(0, 10)}
                compact={true}
                onAnomalyClick={(anomaly) => {
                  // Navigate to anomaly details or show modal
                  console.log('Anomaly clicked:', anomaly);
                  toast.success(`Viewing anomaly: ${anomaly.device_name} - ${anomaly.metric_name}`);
                }}
              />
              
              {anomalies.length > 10 && (
                <Box sx={{ textAlign: 'center', mt: 2 }}>
                  <Button 
                    variant="text" 
                    size="small"
                    onClick={() => {
                      // Navigate to full anomalies page
                      console.log('View all anomalies');
                      toast.info('Full anomalies page coming soon!');
                    }}
                  >
                    View All {anomalies.length} Anomalies
                  </Button>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Device Status Grid */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2 }}>
                Device Status
              </Typography>
              
              <DeviceStatusGrid
                devices={dashboardData?.devices?.results || []}
                deviceStatuses={deviceStatuses}
                onDeviceSelect={setSelectedDevice}
                selectedDevice={selectedDevice}
              />
            </CardContent>
          </Card>
        </Grid>

        {/* Severity Breakdown */}
        {dashboardData?.anomalies?.severity_breakdown && (
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" sx={{ mb: 2 }}>
                  Anomaly Severity Breakdown
                </Typography>
                
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {Object.entries(dashboardData.anomalies.severity_breakdown).map(([severity, count]) => (
                    <Chip
                      key={severity}
                      label={`${severity.toUpperCase()}: ${count}`}
                      color={getStatusColor(severity)}
                      variant="outlined"
                    />
                  ))}
                </Box>
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* System Health */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2 }}>
                System Health
              </Typography>
              
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Typography variant="body2">WebSocket Connection</Typography>
                  <Chip
                    label={connected ? 'Connected' : 'Disconnected'}
                    color={connected ? 'success' : 'error'}
                    size="small"
                  />
                </Box>
                
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Typography variant="body2">Average Resolution Time</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {dashboardData?.anomalies?.avg_resolution_time 
                      ? `${dashboardData.anomalies.avg_resolution_time.toFixed(1)}h`
                      : 'N/A'
                    }
                  </Typography>
                </Box>
                
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Typography variant="body2">Active Models</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {/* This would come from models API */}
                    2 models
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Dashboard;
