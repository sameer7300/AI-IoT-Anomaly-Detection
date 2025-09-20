import React from 'react';
import {
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Chip,
  Box,
  Typography,
  IconButton,
  Tooltip,
  Avatar,
} from '@mui/material';
import {
  Warning as WarningIcon,
  Error as ErrorIcon,
  Info as InfoIcon,
  CheckCircle as CheckCircleIcon,
  MoreVert as MoreVertIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';

const AnomalyList = ({ 
  anomalies = [], 
  compact = false, 
  onAnomalyClick, 
  showActions = false 
}) => {
  const getSeverityIcon = (severity) => {
    switch (severity?.toLowerCase()) {
      case 'critical':
        return <ErrorIcon sx={{ color: '#9c27b0' }} />;
      case 'high':
        return <ErrorIcon sx={{ color: '#f44336' }} />;
      case 'medium':
        return <WarningIcon sx={{ color: '#ff9800' }} />;
      case 'low':
        return <InfoIcon sx={{ color: '#4caf50' }} />;
      default:
        return <WarningIcon sx={{ color: '#ff9800' }} />;
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity?.toLowerCase()) {
      case 'critical':
        return 'secondary';
      case 'high':
        return 'error';
      case 'medium':
        return 'warning';
      case 'low':
        return 'success';
      default:
        return 'warning';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'resolved':
        return <CheckCircleIcon sx={{ color: '#4caf50', fontSize: 16 }} />;
      case 'acknowledged':
        return <InfoIcon sx={{ color: '#2196f3', fontSize: 16 }} />;
      case 'false_positive':
        return <CheckCircleIcon sx={{ color: '#9e9e9e', fontSize: 16 }} />;
      default:
        return null;
    }
  };

  const formatTimestamp = (timestamp) => {
    try {
      const date = new Date(timestamp);
      return compact 
        ? format(date, 'HH:mm')
        : format(date, 'MMM dd, HH:mm:ss');
    } catch (error) {
      return 'Invalid date';
    }
  };

  if (!anomalies || anomalies.length === 0) {
    return (
      <Box sx={{ textAlign: 'center', py: 4 }}>
        <WarningIcon sx={{ fontSize: 48, color: 'text.disabled', mb: 1 }} />
        <Typography variant="body2" color="text.secondary">
          No recent anomalies detected
        </Typography>
        <Typography variant="caption" color="text.secondary">
          Your system is running smoothly! 🎉
        </Typography>
      </Box>
    );
  }

  return (
    <List sx={{ width: '100%', p: 0 }}>
      {anomalies.filter(anomaly => anomaly != null).map((anomaly, index) => (
        <ListItem
          key={anomaly.id || index}
          sx={{
            px: compact ? 1 : 2,
            py: compact ? 0.5 : 1,
            cursor: onAnomalyClick ? 'pointer' : 'default',
            '&:hover': onAnomalyClick ? {
              backgroundColor: 'action.hover',
            } : {},
            borderBottom: index < anomalies.length - 1 ? '1px solid' : 'none',
            borderBottomColor: 'divider',
          }}
          onClick={() => onAnomalyClick && onAnomalyClick(anomaly)}
        >
          <ListItemIcon sx={{ minWidth: compact ? 32 : 56 }}>
            {compact ? (
              <Avatar sx={{ width: 24, height: 24, bgcolor: 'transparent' }}>
                {getSeverityIcon(anomaly?.severity)}
              </Avatar>
            ) : (
              getSeverityIcon(anomaly?.severity)
            )}
          </ListItemIcon>

          <ListItemText
            primary={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                <Typography
                  variant={compact ? 'body2' : 'subtitle2'}
                  component="span"
                  sx={{ fontWeight: anomaly.status === 'new' ? 600 : 400 }}
                >
                  {anomaly.device_name || 'Unknown Device'}
                </Typography>
                
                <Chip
                  label={anomaly?.severity?.toUpperCase() || 'UNKNOWN'}
                  size="small"
                  color={getSeverityColor(anomaly?.severity)}
                  variant="outlined"
                  sx={{ height: compact ? 16 : 20, fontSize: compact ? '0.6rem' : '0.75rem' }}
                />
                
                {getStatusIcon(anomaly?.status)}
              </Box>
            }
            secondary={
              <Box>
                <Typography
                  variant={compact ? 'caption' : 'body2'}
                  color="text.secondary"
                  component="div"
                >
                  {anomaly?.metric_name && (
                    <span>
                      {anomaly.metric_name}
                      {anomaly?.anomaly_score && (
                        <span> • Score: {anomaly.anomaly_score.toFixed(3)}</span>
                      )}
                    </span>
                  )}
                </Typography>
                
                <Typography
                  variant="caption"
                  color="text.secondary"
                  component="div"
                  sx={{ mt: 0.5 }}
                >
                  {formatTimestamp(anomaly?.detected_at)}
                  {!compact && anomaly?.description && (
                    <span> • {anomaly.description}</span>
                  )}
                </Typography>
              </Box>
            }
          />

          {showActions && (
            <IconButton
              edge="end"
              size="small"
              onClick={(e) => {
                e.stopPropagation();
                // Handle actions menu
              }}
            >
              <MoreVertIcon />
            </IconButton>
          )}
        </ListItem>
      ))}
    </List>
  );
};

export default AnomalyList;
