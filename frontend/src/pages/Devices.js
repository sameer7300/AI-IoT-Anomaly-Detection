import React, { useState } from 'react';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Grid,
  TextField,
  InputAdornment,
  Fab,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
} from '@mui/material';
import {
  Add as AddIcon,
  Search as SearchIcon,
  FilterList as FilterIcon,
} from '@mui/icons-material';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useForm, Controller } from 'react-hook-form';
import axios from 'axios';
import toast from 'react-hot-toast';

import { useWebSocket } from '../contexts/WebSocketContext';
import DeviceStatusGrid from '../components/Devices/DeviceStatusGrid';

const Devices = () => {
  const { deviceStatuses } = useWebSocket();
  const queryClient = useQueryClient();
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [selectedDevice, setSelectedDevice] = useState(null);
  const [addDeviceOpen, setAddDeviceOpen] = useState(false);

  const { control, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: {
      name: '',
      device_type: 'temperature',
      description: '',
      location: '',
      sampling_rate: 1.0,
      expected_range_min: null,
      expected_range_max: null,
    },
  });

  // Fetch devices
  const { data: devicesData, isLoading, error } = useQuery(
    ['devices', searchTerm, filterType],
    async () => {
      const params = new URLSearchParams();
      if (searchTerm) params.append('search', searchTerm);
      if (filterType !== 'all') params.append('device_type', filterType);
      
      const response = await axios.get(`/api/ingest/devices/?${params}`);
      return response.data;
    },
    {
      refetchInterval: 30000, // Refetch every 30 seconds
      onError: (error) => {
        toast.error('Failed to fetch devices');
        console.error('Devices fetch error:', error);
      },
    }
  );

  // Add device mutation
  const addDeviceMutation = useMutation(
    async (deviceData) => {
      const response = await axios.post('/api/ingest/devices/', deviceData);
      return response.data;
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('devices');
        toast.success('Device added successfully');
        setAddDeviceOpen(false);
        reset();
      },
      onError: (error) => {
        const message = error.response?.data?.detail || 'Failed to add device';
        toast.error(message);
      },
    }
  );

  // Delete device mutation
  const deleteDeviceMutation = useMutation(
    async (deviceId) => {
      await axios.delete(`/api/ingest/devices/${deviceId}/`);
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('devices');
        toast.success('Device deleted successfully');
      },
      onError: (error) => {
        const message = error.response?.data?.detail || 'Failed to delete device';
        toast.error(message);
      },
    }
  );

  const handleAddDevice = (data) => {
    addDeviceMutation.mutate(data);
  };

  const handleDeleteDevice = (deviceId) => {
    if (window.confirm('Are you sure you want to delete this device?')) {
      deleteDeviceMutation.mutate(deviceId);
    }
  };

  const deviceTypes = [
    'temperature',
    'vibration',
    'pressure',
    'humidity',
    'accelerometer',
    'gyroscope',
    'other',
  ];

  const filteredDevices = devicesData?.results || [];

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1">
          Devices
        </Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => setAddDeviceOpen(true)}
        >
          Add Device
        </Button>
      </Box>

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                placeholder="Search devices..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <SearchIcon />
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth>
                <InputLabel>Device Type</InputLabel>
                <Select
                  value={filterType}
                  label="Device Type"
                  onChange={(e) => setFilterType(e.target.value)}
                >
                  <MenuItem value="all">All Types</MenuItem>
                  {deviceTypes.map((type) => (
                    <MenuItem key={type} value={type}>
                      {type.charAt(0).toUpperCase() + type.slice(1)}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={3}>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Chip
                  label={`${filteredDevices.length} devices`}
                  color="primary"
                  variant="outlined"
                />
                <Chip
                  label={`${filteredDevices.filter(d => d.is_active).length} active`}
                  color="success"
                  variant="outlined"
                />
              </Box>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Device Grid */}
      {isLoading ? (
        <Box sx={{ textAlign: 'center', py: 4 }}>
          <Typography>Loading devices...</Typography>
        </Box>
      ) : error ? (
        <Box sx={{ textAlign: 'center', py: 4 }}>
          <Typography color="error">Failed to load devices</Typography>
        </Box>
      ) : (
        <DeviceStatusGrid
          devices={filteredDevices}
          deviceStatuses={deviceStatuses}
          onDeviceSelect={setSelectedDevice}
          selectedDevice={selectedDevice}
        />
      )}

      {/* Add Device Dialog */}
      <Dialog
        open={addDeviceOpen}
        onClose={() => setAddDeviceOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <form onSubmit={handleSubmit(handleAddDevice)}>
          <DialogTitle>Add New Device</DialogTitle>
          <DialogContent>
            <Grid container spacing={2} sx={{ mt: 1 }}>
              <Grid item xs={12}>
                <Controller
                  name="name"
                  control={control}
                  rules={{ required: 'Device name is required' }}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Device Name"
                      error={!!errors.name}
                      helperText={errors.name?.message}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="device_type"
                  control={control}
                  render={({ field }) => (
                    <FormControl fullWidth>
                      <InputLabel>Device Type</InputLabel>
                      <Select {...field} label="Device Type">
                        {deviceTypes.map((type) => (
                          <MenuItem key={type} value={type}>
                            {type.charAt(0).toUpperCase() + type.slice(1)}
                          </MenuItem>
                        ))}
                      </Select>
                    </FormControl>
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="sampling_rate"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Sampling Rate (Hz)"
                      type="number"
                      inputProps={{ step: 0.1, min: 0.1 }}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12}>
                <Controller
                  name="location"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Location"
                      placeholder="e.g., Building A, Room 101"
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12}>
                <Controller
                  name="description"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Description"
                      multiline
                      rows={3}
                      placeholder="Optional description of the device"
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="expected_range_min"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Expected Min Value"
                      type="number"
                      placeholder="Optional"
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="expected_range_max"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Expected Max Value"
                      type="number"
                      placeholder="Optional"
                    />
                  )}
                />
              </Grid>
            </Grid>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setAddDeviceOpen(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={addDeviceMutation.isLoading}
            >
              {addDeviceMutation.isLoading ? 'Adding...' : 'Add Device'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>
    </Box>
  );
};

export default Devices;
