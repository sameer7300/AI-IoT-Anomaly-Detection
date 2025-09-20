import React, { useState } from 'react';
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
  LinearProgress,
  Collapse,
  Divider,
} from '@mui/material';
import {
  Warning as WarningIcon,
  Error as ErrorIcon,
  Info as InfoIcon,
  CheckCircle as CheckCircleIcon,
  MoreVert as MoreVertIcon,
  Psychology as PsychologyIcon,
  TrendingUp as TrendingUpIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';

const AnomalyList = ({ 
  anomalies = [], 
  compact = false, 
  onAnomalyClick, 
  showActions = false 
}) => {
  const [expandedAnomalies, setExpandedAnomalies] = useState(new Set());

  const toggleExpanded = (anomalyId) => {
    const newExpanded = new Set(expandedAnomalies);
    if (newExpanded.has(anomalyId)) {
      newExpanded.delete(anomalyId);
    } else {
      newExpanded.add(anomalyId);
    }
    setExpandedAnomalies(newExpanded);
  };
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

  // v1.1 Helper Functions
  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.9) return '#4caf50'; // Green
    if (confidence >= 0.7) return '#ff9800'; // Orange
    return '#f44336'; // Red
  };

  const getConfidenceLabel = (confidence) => {
    if (confidence >= 0.9) return 'High';
    if (confidence >= 0.7) return 'Medium';
    return 'Low';
  };

  const isEnsembleAnomaly = (anomaly) => {
    return anomaly?.model_type === 'ensemble' || 
           anomaly?.individual_scores;
  };

  const getModelBreakdown = (anomaly) => {
    const individualScores = anomaly?.individual_scores;
    if (!individualScores || Object.keys(individualScores).length === 0) return null;

    return Object.entries(individualScores).map(([model, score]) => ({
      name: model.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
      score: parseFloat(score),
      color: score > 0.7 ? '#f44336' : score > 0.5 ? '#ff9800' : '#4caf50'
    }));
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
        <React.Fragment key={anomaly.id || index}>
          <ListItem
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

                {/* v1.1: Confidence Score */}
                {anomaly?.confidence && (
                  <Tooltip title={`Confidence: ${(anomaly.confidence * 100).toFixed(1)}%`}>
                    <Chip
                      icon={<PsychologyIcon sx={{ fontSize: '0.8rem' }} />}
                      label={getConfidenceLabel(anomaly.confidence)}
                      size="small"
                      sx={{
                        height: compact ? 16 : 20,
                        fontSize: compact ? '0.6rem' : '0.75rem',
                        bgcolor: getConfidenceColor(anomaly.confidence) + '20',
                        color: getConfidenceColor(anomaly.confidence),
                        border: `1px solid ${getConfidenceColor(anomaly.confidence)}40`
                      }}
                    />
                  </Tooltip>
                )}

                {/* v1.1: Ensemble Model Indicator */}
                {isEnsembleAnomaly(anomaly) && (
                  <Tooltip title="Detected by Ensemble AI Models">
                    <Chip
                      icon={<TrendingUpIcon sx={{ fontSize: '0.8rem' }} />}
                      label="AI"
                      size="small"
                      sx={{
                        height: compact ? 16 : 20,
                        fontSize: compact ? '0.6rem' : '0.75rem',
                        bgcolor: '#2196f3' + '20',
                        color: '#2196f3',
                        border: '1px solid #2196f3' + '40'
                      }}
                    />
                  </Tooltip>
                )}
                
                {getStatusIcon(anomaly?.status)}
              </Box>
            }
            secondary={
              <React.Fragment>
                <Typography
                  variant={compact ? 'caption' : 'body2'}
                  color="text.secondary"
                  component="span"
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
                <br />
                <Typography
                  variant="caption"
                  color="text.secondary"
                  component="span"
                  sx={{ mt: 0.5 }}
                >
                  {formatTimestamp(anomaly?.detected_at)}
                  {!compact && anomaly?.description && (
                    <span> • {anomaly.description}</span>
                  )}
                </Typography>
              </React.Fragment>
            }
          />

          {/* v1.1: Expand/Collapse for Ensemble Details */}
          {!compact && isEnsembleAnomaly(anomaly) && (
            <IconButton
              edge="end"
              size="small"
              onClick={(e) => {
                e.stopPropagation();
                toggleExpanded(anomaly.id);
              }}
            >
              {expandedAnomalies.has(anomaly.id) ? <ExpandLessIcon /> : <ExpandMoreIcon />}
            </IconButton>
          )}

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

        {/* v1.1: Expandable Ensemble Model Breakdown */}
        {!compact && isEnsembleAnomaly(anomaly) && (
          <Collapse in={expandedAnomalies.has(anomaly.id)} timeout="auto" unmountOnExit>
            <Box sx={{ px: 3, pb: 2, bgcolor: 'background.default' }}>
              <Divider sx={{ mb: 2 }} />
              
              <Typography variant="subtitle2" sx={{ mb: 1, display: 'flex', alignItems: 'center', gap: 1 }}>
                <PsychologyIcon sx={{ fontSize: '1rem' }} />
                Ensemble Model Analysis
              </Typography>

              {/* Confidence Progress Bar */}
              {anomaly?.confidence && (
                <Box sx={{ mb: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                    <Typography variant="caption" color="text.secondary">
                      Overall Confidence
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {(anomaly.confidence * 100).toFixed(1)}%
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={anomaly.confidence * 100}
                    sx={{
                      height: 6,
                      borderRadius: 3,
                      bgcolor: 'grey.200',
                      '& .MuiLinearProgress-bar': {
                        bgcolor: getConfidenceColor(anomaly.confidence),
                        borderRadius: 3,
                      }
                    }}
                  />
                </Box>
              )}

              {/* Model Breakdown */}
              {getModelBreakdown(anomaly) && (
                <Box>
                  <Typography variant="caption" color="text.secondary" sx={{ mb: 1, display: 'block' }}>
                    Individual Model Scores
                  </Typography>
                  {getModelBreakdown(anomaly).map((model, idx) => (
                    <Box key={idx} sx={{ mb: 1 }}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                        <Typography variant="caption" sx={{ fontWeight: 500 }}>
                          {model.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {(model.score * 100).toFixed(1)}%
                        </Typography>
                      </Box>
                      <LinearProgress
                        variant="determinate"
                        value={model.score * 100}
                        sx={{
                          height: 4,
                          borderRadius: 2,
                          bgcolor: 'grey.200',
                          '& .MuiLinearProgress-bar': {
                            bgcolor: model.color,
                            borderRadius: 2,
                          }
                        }}
                      />
                    </Box>
                  ))}
                </Box>
              )}

              {/* Additional Metadata */}
              {anomaly?.metadata?.weights_used && (
                <Box sx={{ mt: 2, p: 1, bgcolor: 'grey.50', borderRadius: 1 }}>
                  <Typography variant="caption" color="text.secondary">
                    <strong>Detection Method:</strong> Ensemble AI with dynamic weighting
                  </Typography>
                </Box>
              )}
            </Box>
          </Collapse>
        )}
        </React.Fragment>
      ))}
    </List>
  );
};

export default AnomalyList;
