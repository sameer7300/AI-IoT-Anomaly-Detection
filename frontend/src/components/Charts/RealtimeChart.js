import React, { useState, useEffect, useRef } from 'react';
import Plot from 'react-plotly.js';
import { Box, Typography, CircularProgress } from '@mui/material';
import { useWebSocket } from '../../contexts/WebSocketContext';

const RealtimeChart = ({ deviceId, data, height = 400, showAnomalies = true }) => {
  const { subscribeToDevice, unsubscribeFromDevice } = useWebSocket();
  const [chartData, setChartData] = useState([]);
  const [anomalyData, setAnomalyData] = useState([]);
  const maxDataPoints = 100;
  const chartRef = useRef(null);

  // Subscribe to device updates when deviceId changes
  useEffect(() => {
    if (deviceId) {
      subscribeToDevice(deviceId);
      return () => unsubscribeFromDevice(deviceId);
    }
  }, [deviceId, subscribeToDevice, unsubscribeFromDevice]);

  // Update chart data when new data arrives
  useEffect(() => {
    if (data && data.readings) {
      const newChartData = data.readings.slice(-maxDataPoints).map(reading => ({
        x: new Date(reading.timestamp),
        y: reading.value,
        metric: reading.metric_name,
      }));
      
      setChartData(newChartData);

      // Extract anomaly points
      if (showAnomalies && data.lastAnomaly) {
        const anomalyPoints = data.readings
          .filter(reading => reading.is_anomaly)
          .slice(-maxDataPoints)
          .map(reading => ({
            x: new Date(reading.timestamp),
            y: reading.value,
            severity: reading.severity || 'medium',
          }));
        
        setAnomalyData(anomalyPoints);
      }
    }
  }, [data, showAnomalies]);

  // Generate sample data if no device is selected
  const generateSampleData = () => {
    const now = new Date();
    const sampleData = [];
    
    for (let i = 0; i < 50; i++) {
      const timestamp = new Date(now.getTime() - (50 - i) * 1000);
      const baseValue = 20 + 5 * Math.sin(i * 0.1);
      const noise = (Math.random() - 0.5) * 2;
      const value = baseValue + noise;
      
      sampleData.push({
        x: timestamp,
        y: value,
        metric: 'temperature',
      });
    }
    
    return sampleData;
  };

  const displayData = chartData.length > 0 ? chartData : generateSampleData();

  // Prepare plot data
  const traces = [
    {
      x: displayData.map(d => d.x),
      y: displayData.map(d => d.y),
      type: 'scatter',
      mode: 'lines+markers',
      name: displayData[0]?.metric || 'Sensor Data',
      line: {
        color: '#1976d2',
        width: 2,
      },
      marker: {
        size: 4,
        color: '#1976d2',
      },
      hovertemplate: '<b>%{fullData.name}</b><br>' +
                     'Time: %{x}<br>' +
                     'Value: %{y:.2f}<br>' +
                     '<extra></extra>',
    },
  ];

  // Add anomaly trace if enabled and data exists
  if (showAnomalies && anomalyData.length > 0) {
    const getSeverityColor = (severity) => {
      switch (severity) {
        case 'critical': return '#9c27b0';
        case 'high': return '#f44336';
        case 'medium': return '#ff9800';
        case 'low': return '#4caf50';
        default: return '#ff9800';
      }
    };

    traces.push({
      x: anomalyData.map(d => d.x),
      y: anomalyData.map(d => d.y),
      type: 'scatter',
      mode: 'markers',
      name: 'Anomalies',
      marker: {
        size: 10,
        color: anomalyData.map(d => getSeverityColor(d.severity)),
        symbol: 'triangle-up',
        line: {
          width: 2,
          color: 'white',
        },
      },
      hovertemplate: '<b>Anomaly</b><br>' +
                     'Time: %{x}<br>' +
                     'Value: %{y:.2f}<br>' +
                     'Severity: %{customdata}<br>' +
                     '<extra></extra>',
      customdata: anomalyData.map(d => d.severity),
    });
  }

  const layout = {
    title: {
      text: deviceId ? `Real-time Data - Device ${deviceId}` : 'Sample Sensor Data',
      font: { size: 16 },
    },
    xaxis: {
      title: 'Time',
      type: 'date',
      tickformat: '%H:%M:%S',
      showgrid: true,
      gridcolor: '#f0f0f0',
    },
    yaxis: {
      title: 'Value',
      showgrid: true,
      gridcolor: '#f0f0f0',
    },
    margin: {
      l: 60,
      r: 30,
      t: 50,
      b: 60,
    },
    plot_bgcolor: 'white',
    paper_bgcolor: 'white',
    showlegend: true,
    legend: {
      x: 0,
      y: 1,
      bgcolor: 'rgba(255,255,255,0.8)',
    },
    hovermode: 'closest',
    responsive: true,
  };

  const config = {
    displayModeBar: true,
    modeBarButtonsToRemove: [
      'pan2d',
      'lasso2d',
      'select2d',
      'autoScale2d',
      'hoverClosestCartesian',
      'hoverCompareCartesian',
      'toggleSpikelines',
    ],
    displaylogo: false,
    responsive: true,
  };

  if (!displayData || displayData.length === 0) {
    return (
      <Box
        sx={{
          height,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexDirection: 'column',
          backgroundColor: '#fafafa',
          border: '1px dashed #ccc',
          borderRadius: 1,
        }}
      >
        <CircularProgress sx={{ mb: 2 }} />
        <Typography variant="body2" color="text.secondary">
          {deviceId ? 'Waiting for data...' : 'Select a device to view real-time data'}
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ width: '100%', height }}>
      <Plot
        ref={chartRef}
        data={traces}
        layout={layout}
        config={config}
        style={{ width: '100%', height: '100%' }}
        useResizeHandler={true}
      />
    </Box>
  );
};

export default RealtimeChart;
