import React from 'react';
import {
  Grid,
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  IconButton,
  Tooltip,
  LinearProgress,
} from '@mui/material';
import {
  DeviceHub as DeviceIcon,
  Thermostat as TemperatureIcon,
  Vibration as VibrationIcon,
  Speed as PressureIcon,
  Opacity as HumidityIcon,
  Sensors as SensorsIcon,
  MoreVert as MoreVertIcon,
  Circle as CircleIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';

const DeviceStatusGrid = ({ 
  devices = [], 
  deviceStatuses = {}, 
  onDeviceSelect, 
  selectedDevice 
}) => {
  const getDeviceIcon = (deviceType) => {
    switch (deviceType) {
      case 'temperature':
        return <TemperatureIcon />;
      case 'vibration':
        return <VibrationIcon />;
      case 'pressure':
        return <PressureIcon />;
      case 'humidity':
        return <HumidityIcon />;
      case 'accelerometer':
      case 'gyroscope':
        return <SensorsIcon />;
      default:
        return <DeviceIcon />;
    }
  };

  const getConnectionStatus = (device) => {
    if (!device.last_seen) {
      return { status: 'never', color: 'error', text: 'Never connected' };
    }

    const lastSeen = new Date(device.last_seen);
    const now = new Date();
    const diffMinutes = (now - lastSeen) / (1000 * 60);

    if (diffMinutes < 5) {
      return { status: 'online', color: 'success', text: 'Online' };
    } else if (diffMinutes < 30) {
      return { status: 'recent', color: 'warning', text: 'Recently active' };
    } else {
      return { status: 'offline', color: 'error', text: 'Offline' };
    }
  };

  const formatLastSeen = (timestamp) => {
    if (!timestamp) return 'Never';
    try {
      return format(new Date(timestamp), 'MMM dd, HH:mm');
    } catch (error) {
      return 'Invalid date';
    }
  };

  const getAnomalyCount = (deviceId) => {
    const status = deviceStatuses[deviceId];
    return status?.anomaly_count || 0;
  };

  const getRecentReadings = (deviceId) => {
    const status = deviceStatuses[deviceId];
    return status?.recent_readings || 0;
  };

  if (!devices || devices.length === 0) {
    return (
      <Box sx={{ textAlign: 'center', py: 4 }}>
        <Typography variant="body2" color="text.secondary">
          No devices found
        </Typography>
      </Box>
    );
  }

  return (
    <Grid container spacing={2}>
      {devices.map((device) => {
        const connectionStatus = getConnectionStatus(device);
        const isSelected = selectedDevice?.id === device.id;
        const anomalyCount = getAnomalyCount(device.id);
        const recentReadings = getRecentReadings(device.id);

        return (
          <Grid item xs={12} sm={6} md={4} lg={3} key={device.id}>
            <Card
              sx={{
                cursor: 'pointer',
                transition: 'all 0.2s',
                border: isSelected ? 2 : 1,
                borderColor: isSelected ? 'primary.main' : 'divider',
                '&:hover': {
                  boxShadow: 3,
                  transform: 'translateY(-2px)',
                },
                opacity: device.is_active ? 1 : 0.7,
              }}
              onClick={() => onDeviceSelect && onDeviceSelect(device)}
            >
              <CardContent sx={{ pb: 2 }}>
                {/* Header */}
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <Box
                    sx={{
                      p: 1,
                      borderRadius: 1,
                      backgroundColor: 'primary.light',
                      color: 'primary.contrastText',
                      mr: 2,
                    }}
                  >
                    {getDeviceIcon(device.device_type)}
                  </Box>
                  
                  <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                    <Typography
                      variant="subtitle2"
                      noWrap
                      sx={{ fontWeight: 600 }}
                    >
                      {device.name}
                    </Typography>
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      sx={{ textTransform: 'capitalize' }}
                    >
                      {device.device_type}
                    </Typography>
                  </Box>

                  <IconButton size="small" sx={{ ml: 1 }}>
                    <MoreVertIcon fontSize="small" />
                  </IconButton>
                </Box>

                {/* Status */}
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <CircleIcon
                    sx={{
                      fontSize: 12,
                      color: `${connectionStatus.color}.main`,
                      mr: 1,
                    }}
                  />
                  <Typography variant="body2" sx={{ flexGrow: 1 }}>
                    {connectionStatus.text}
                  </Typography>
                  
                  {!device.is_active && (
                    <Chip
                      label="Inactive"
                      size="small"
                      color="default"
                      variant="outlined"
                    />
                  )}
                </Box>

                {/* Metrics */}
                <Box sx={{ mb: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="caption" color="text.secondary">
                      Recent Readings
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {recentReadings}
                    </Typography>
                  </Box>
                  
                  <LinearProgress
                    variant="determinate"
                    value={Math.min((recentReadings / 100) * 100, 100)}
                    sx={{ height: 4, borderRadius: 2 }}
                  />
                </Box>

                {/* Anomaly Count */}
                {anomalyCount > 0 && (
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <Typography variant="caption" color="text.secondary" sx={{ mr: 1 }}>
                      Anomalies:
                    </Typography>
                    <Chip
                      label={anomalyCount}
                      size="small"
                      color={anomalyCount > 5 ? 'error' : 'warning'}
                      variant="outlined"
                    />
                  </Box>
                )}

                {/* Last Seen */}
                <Typography variant="caption" color="text.secondary">
                  Last seen: {formatLastSeen(device.last_seen)}
                </Typography>

                {/* Location */}
                {device.location && (
                  <Typography
                    variant="caption"
                    color="text.secondary"
                    sx={{ display: 'block', mt: 0.5 }}
                  >
                    📍 {device.location}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>
        );
      })}
    </Grid>
  );
};

export default DeviceStatusGrid;
