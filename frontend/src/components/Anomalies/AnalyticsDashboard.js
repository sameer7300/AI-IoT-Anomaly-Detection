import React, { useMemo } from 'react';
import {
  Grid,
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  LinearProgress,
  Divider,
} from '@mui/material';
import {
  Psychology as PsychologyIcon,
  Assessment as AssessmentIcon,
  TrendingUp as TrendingUpIcon,
  FilterList as FilterListIcon,
  Speed as SpeedIcon,
} from '@mui/icons-material';

const AnalyticsDashboard = ({ anomalies = [] }) => {
  // Calculate v1.1 analytics from anomaly data
  const analytics = useMemo(() => {
    if (!anomalies || anomalies.length === 0) {
      return {
        totalAnomalies: 0,
        ensembleDetected: 0,
        averageConfidence: 0,
        alertFiltering: 0,
        modelBreakdown: {
          statistical: 0,
          autoencoder: 0,
          lstm: 0,
          ensemble: 0,
          isolation_forest: 0
        },
        confidenceDistribution: {
          high: 0,
          medium: 0,
          low: 0
        },
        severityDistribution: {
          critical: 0,
          high: 0,
          medium: 0,
          low: 0
        }
      };
    }

    const totalAnomalies = anomalies.length;
    const ensembleDetected = anomalies.filter(a => a.model_type === 'ensemble').length;
    
    // Calculate average confidence
    const confidenceSum = anomalies.reduce((sum, a) => sum + (a.confidence || 0), 0);
    const averageConfidence = totalAnomalies > 0 ? confidenceSum / totalAnomalies : 0;
    
    // Alert filtering effectiveness (simulated based on confidence)
    const highConfidenceAlerts = anomalies.filter(a => (a.confidence || 0) >= 0.8).length;
    const alertFiltering = totalAnomalies > 0 ? (highConfidenceAlerts / totalAnomalies) * 100 : 0;
    
    // Model breakdown
    const modelBreakdown = {
      statistical: 0,
      autoencoder: 0,
      lstm: 0,
      ensemble: 0,
      isolation_forest: 0
    };
    
    anomalies.forEach(anomaly => {
      const modelType = anomaly.model_type || 'statistical';
      if (modelBreakdown.hasOwnProperty(modelType)) {
        modelBreakdown[modelType]++;
      }
    });
    
    // Confidence distribution
    const confidenceDistribution = {
      high: anomalies.filter(a => (a.confidence || 0) >= 0.8).length,
      medium: anomalies.filter(a => (a.confidence || 0) >= 0.6 && (a.confidence || 0) < 0.8).length,
      low: anomalies.filter(a => (a.confidence || 0) < 0.6).length
    };
    
    // Severity distribution
    const severityDistribution = {
      critical: anomalies.filter(a => a.severity === 'critical').length,
      high: anomalies.filter(a => a.severity === 'high').length,
      medium: anomalies.filter(a => a.severity === 'medium').length,
      low: anomalies.filter(a => a.severity === 'low').length
    };
    
    return {
      totalAnomalies,
      ensembleDetected,
      averageConfidence,
      alertFiltering,
      modelBreakdown,
      confidenceDistribution,
      severityDistribution
    };
  }, [anomalies]);

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'error';
  };

  const getSeverityColor = (severity) => {
    switch (severity?.toLowerCase()) {
      case 'critical': return '#9c27b0';
      case 'high': return '#f44336';
      case 'medium': return '#ff9800';
      case 'low': return '#4caf50';
      default: return '#757575';
    }
  };

  return (
    <Grid container spacing={3}>
      {/* Key Metrics Cards */}
      <Grid item xs={12}>
        <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
          <AssessmentIcon sx={{ color: 'primary.main' }} />
          v1.1 Enhanced Analytics Dashboard
        </Typography>
      </Grid>

      {/* Metrics Row */}
      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <TrendingUpIcon sx={{ color: 'info.main' }} />
              <Typography variant="subtitle2">Total Anomalies</Typography>
            </Box>
            <Typography variant="h4" color="primary">
              {analytics.totalAnomalies}
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <PsychologyIcon sx={{ color: 'secondary.main' }} />
              <Typography variant="subtitle2">AI Detected</Typography>
            </Box>
            <Typography variant="h4" color="secondary">
              {analytics.ensembleDetected}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {analytics.totalAnomalies > 0 ? 
                `${((analytics.ensembleDetected / analytics.totalAnomalies) * 100).toFixed(1)}%` : 
                '0%'
              } by Ensemble
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <SpeedIcon sx={{ color: 'success.main' }} />
              <Typography variant="subtitle2">Avg Confidence</Typography>
            </Box>
            <Typography variant="h4" color="success.main">
              {(analytics.averageConfidence * 100).toFixed(1)}%
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} sm={6} md={3}>
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <FilterListIcon sx={{ color: 'warning.main' }} />
              <Typography variant="subtitle2">Alert Filtering</Typography>
            </Box>
            <Typography variant="h4" color="warning.main">
              {analytics.alertFiltering.toFixed(1)}%
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Noise Reduction
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      {/* Ensemble Model Performance */}
      <Grid item xs={12} md={6}>
        <Card>
          <CardContent>
            <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
              <PsychologyIcon sx={{ color: 'secondary.main' }} />
              Ensemble Model Performance
            </Typography>
            
            {Object.entries(analytics.modelBreakdown).map(([model, count]) => {
              const percentage = analytics.totalAnomalies > 0 ? (count / analytics.totalAnomalies) * 100 : 0;
              const colors = {
                ensemble: 'secondary',
                autoencoder: 'primary',
                lstm: 'info',
                statistical: 'success',
                isolation_forest: 'warning'
              };
              
              return (
                <Box key={model} sx={{ mb: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                    <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                      {model.replace('_', ' ')}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {count} ({percentage.toFixed(1)}%)
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={percentage}
                    color={colors[model] || 'primary'}
                    sx={{ height: 6, borderRadius: 3 }}
                  />
                </Box>
              );
            })}
          </CardContent>
        </Card>
      </Grid>

      {/* Confidence Distribution */}
      <Grid item xs={12} md={6}>
        <Card>
          <CardContent>
            <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
              <SpeedIcon sx={{ color: 'success.main' }} />
              Confidence Distribution
            </Typography>
            
            {Object.entries(analytics.confidenceDistribution).map(([level, count]) => {
              const percentage = analytics.totalAnomalies > 0 ? (count / analytics.totalAnomalies) * 100 : 0;
              const colors = {
                high: 'success',
                medium: 'warning',
                low: 'error'
              };
              
              return (
                <Box key={level} sx={{ mb: 2 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                        {level} Confidence
                      </Typography>
                      <Chip 
                        size="small" 
                        label={`${level === 'high' ? '≥80%' : level === 'medium' ? '60-79%' : '<60%'}`}
                        color={colors[level]}
                        variant="outlined"
                      />
                    </Box>
                    <Typography variant="body2" color="text.secondary">
                      {count} ({percentage.toFixed(1)}%)
                    </Typography>
                  </Box>
                  <LinearProgress
                    variant="determinate"
                    value={percentage}
                    color={colors[level]}
                    sx={{ height: 6, borderRadius: 3 }}
                  />
                </Box>
              );
            })}
          </CardContent>
        </Card>
      </Grid>

      {/* Severity Distribution */}
      <Grid item xs={12}>
        <Card>
          <CardContent>
            <Typography variant="h6" sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
              <AssessmentIcon sx={{ color: 'warning.main' }} />
              Severity Distribution
            </Typography>
            
            <Grid container spacing={2}>
              {Object.entries(analytics.severityDistribution).map(([severity, count]) => {
                const percentage = analytics.totalAnomalies > 0 ? (count / analytics.totalAnomalies) * 100 : 0;
                
                return (
                  <Grid item xs={12} sm={6} md={3} key={severity}>
                    <Box sx={{ textAlign: 'center', p: 2, border: 1, borderColor: 'divider', borderRadius: 2 }}>
                      <Typography variant="h4" sx={{ color: getSeverityColor(severity), mb: 1 }}>
                        {count}
                      </Typography>
                      <Typography variant="subtitle2" sx={{ textTransform: 'capitalize', mb: 0.5 }}>
                        {severity}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {percentage.toFixed(1)}%
                      </Typography>
                    </Box>
                  </Grid>
                );
              })}
            </Grid>
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );
};

export default AnalyticsDashboard;