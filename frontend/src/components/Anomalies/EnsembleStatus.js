import React, { useState, useEffect } from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  LinearProgress,
  IconButton,
  Tooltip,
  Alert,
  Button,
  CircularProgress,
} from '@mui/material';
import {
  Psychology as PsychologyIcon,
  Refresh as RefreshIcon,
  PlayArrow as PlayArrowIcon,
  CheckCircle as CheckCircleIcon,
  Warning as WarningIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';

const EnsembleStatus = ({ onTrainModels }) => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [training, setTraining] = useState(false);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch('/api/anomalies/anomalies/ensemble_status/', {
        headers: {
          'Authorization': `Token ${token}`,
          'Content-Type': 'application/json',
        },
      });
      
      if (response.ok) {
        const data = await response.json();
        setStatus(data);
      } else {
        console.error('Failed to fetch ensemble status');
      }
    } catch (error) {
      console.error('Error fetching ensemble status:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleTrainModels = async () => {
    setTraining(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch('/api/anomalies/anomalies/train_ensemble_models/', {
        method: 'POST',
        headers: {
          'Authorization': `Token ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ hours: 48 }),
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('Training started:', data);
        
        // Refresh status after a delay
        setTimeout(() => {
          fetchStatus();
        }, 2000);
        
        if (onTrainModels) {
          onTrainModels(data);
        }
      } else {
        console.error('Failed to start training');
      }
    } catch (error) {
      console.error('Error starting training:', error);
    } finally {
      setTraining(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  const getStatusColor = (trained) => {
    return trained ? '#4caf50' : '#ff9800';
  };

  const getStatusIcon = (trained) => {
    if (trained) {
      return <CheckCircleIcon sx={{ color: '#4caf50', fontSize: '1rem' }} />;
    }
    return <WarningIcon sx={{ color: '#ff9800', fontSize: '1rem' }} />;
  };

  const getOverallStatus = () => {
    if (!status || !status.devices) return { label: 'Unknown', color: '#9e9e9e' };
    
    const trainedCount = status.trained_devices || 0;
    const totalCount = status.total_devices || 0;
    
    if (trainedCount === 0) {
      return { label: 'Not Trained', color: '#f44336' };
    } else if (trainedCount === totalCount) {
      return { label: 'Fully Trained', color: '#4caf50' };
    } else {
      return { label: 'Partially Trained', color: '#ff9800' };
    }
  };

  if (loading && !status) {
    return (
      <Card>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', py: 2 }}>
            <CircularProgress size={24} sx={{ mr: 2 }} />
            <Typography variant="body2">Loading ensemble status...</Typography>
          </Box>
        </CardContent>
      </Card>
    );
  }

  const overallStatus = getOverallStatus();

  return (
    <Card>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <PsychologyIcon sx={{ color: '#2196f3' }} />
            <Typography variant="h6">
              Ensemble AI Models
            </Typography>
          </Box>
          
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Chip
              label={overallStatus.label}
              size="small"
              sx={{
                bgcolor: overallStatus.color + '20',
                color: overallStatus.color,
                border: `1px solid ${overallStatus.color}40`
              }}
            />
            
            <Tooltip title="Refresh Status">
              <IconButton size="small" onClick={fetchStatus} disabled={loading}>
                <RefreshIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>

        {status && (
          <>
            {/* Overall Progress */}
            <Box sx={{ mb: 2 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                <Typography variant="body2" color="text.secondary">
                  Training Progress
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {status.trained_devices || 0} / {status.total_devices || 0} devices
                </Typography>
              </Box>
              <LinearProgress
                variant="determinate"
                value={status.total_devices > 0 ? (status.trained_devices / status.total_devices) * 100 : 0}
                sx={{
                  height: 6,
                  borderRadius: 3,
                  bgcolor: 'grey.200',
                  '& .MuiLinearProgress-bar': {
                    bgcolor: overallStatus.color,
                    borderRadius: 3,
                  }
                }}
              />
            </Box>

            {/* Device Status List */}
            {status.devices && status.devices.length > 0 && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" sx={{ mb: 1 }}>
                  Device Status
                </Typography>
                {status.devices.slice(0, 5).map((device, index) => (
                  <Box key={index} sx={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    py: 0.5,
                    px: 1,
                    bgcolor: index % 2 === 0 ? 'transparent' : 'grey.50',
                    borderRadius: 1
                  }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      {getStatusIcon(device.models_trained)}
                      <Typography variant="body2">
                        {device.device_name}
                      </Typography>
                    </Box>
                    
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="caption" color="text.secondary">
                        {device.recent_readings} readings (24h)
                      </Typography>
                      <Chip
                        label={device.models_trained ? 'Trained' : 'Pending'}
                        size="small"
                        variant="outlined"
                        color={device.models_trained ? 'success' : 'warning'}
                        sx={{ height: 20, fontSize: '0.7rem' }}
                      />
                    </Box>
                  </Box>
                ))}
                
                {status.devices.length > 5 && (
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                    ... and {status.devices.length - 5} more devices
                  </Typography>
                )}
              </Box>
            )}

            {/* Training Actions */}
            <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
              <Button
                variant="contained"
                size="small"
                startIcon={training ? <CircularProgress size={16} /> : <PlayArrowIcon />}
                onClick={handleTrainModels}
                disabled={training}
                sx={{ bgcolor: '#2196f3' }}
              >
                {training ? 'Training...' : 'Train Models'}
              </Button>
              
              <Button
                variant="outlined"
                size="small"
                onClick={fetchStatus}
                disabled={loading}
              >
                Refresh
              </Button>
            </Box>

            {/* Status Alerts */}
            {status.trained_devices === 0 && (
              <Alert severity="warning" sx={{ mt: 2 }}>
                No models are trained yet. Train ensemble models to enable advanced anomaly detection.
              </Alert>
            )}
            
            {status.trained_devices > 0 && status.trained_devices < status.total_devices && (
              <Alert severity="info" sx={{ mt: 2 }}>
                {status.total_devices - status.trained_devices} devices need model training for optimal performance.
              </Alert>
            )}
            
            {status.trained_devices === status.total_devices && status.total_devices > 0 && (
              <Alert severity="success" sx={{ mt: 2 }}>
                All devices have trained ensemble models! Advanced AI anomaly detection is active.
              </Alert>
            )}
          </>
        )}

        {!status && !loading && (
          <Alert severity="error">
            Failed to load ensemble status. Please check your connection and try again.
          </Alert>
        )}
      </CardContent>
    </Card>
  );
};

export default EnsembleStatus;
