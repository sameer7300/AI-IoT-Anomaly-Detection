import React, { useState } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  Button,
  Chip,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from '@mui/material';
import {
  Add as AddIcon,
  Psychology as ModelIcon,
  TrendingUp as TrainingIcon,
  Assessment as MetricsIcon,
  PlayArrow as TestIcon,
} from '@mui/icons-material';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useForm, Controller } from 'react-hook-form';
import axios from 'axios';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

const Models = () => {
  const queryClient = useQueryClient();
  const [trainDialogOpen, setTrainDialogOpen] = useState(false);
  const [testDialogOpen, setTestDialogOpen] = useState(false);
  const [selectedModel, setSelectedModel] = useState(null);
  const [testData, setTestData] = useState('');
  const [testResult, setTestResult] = useState(null);

  const { control, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: {
      model_type: 'autoencoder',
      device_type: 'temperature',
      metric_name: 'temperature',
      config: {
        window_size: 50,
        epochs: 100,
        duration_hours: 168,
        sampling_rate: 1.0,
        anomaly_rate: 0.05,
      },
    },
  });

  // Fetch available models
  const { data: modelsData, isLoading } = useQuery(
    'ml-models',
    async () => {
      const response = await axios.get('/api/models/models/');
      return response.data;
    },
    {
      onError: (error) => {
        toast.error('Failed to fetch models');
        console.error('Models fetch error:', error);
      },
    }
  );

  // Fetch anomaly detection models from database
  const { data: dbModelsData } = useQuery(
    'anomaly-models',
    async () => {
      const response = await axios.get('/api/anomalies/models/');
      return response.data;
    },
    {
      onError: (error) => {
        console.error('DB models fetch error:', error);
      },
    }
  );

  // Train model mutation
  const trainModelMutation = useMutation(
    async (modelData) => {
      const response = await axios.post('/api/models/train/', modelData);
      return response.data;
    },
    {
      onSuccess: (data) => {
        queryClient.invalidateQueries(['ml-models', 'anomaly-models']);
        toast.success(`Model "${data.model_name}" trained successfully!`);
        setTrainDialogOpen(false);
        reset();
      },
      onError: (error) => {
        const message = error.response?.data?.error || 'Failed to train model';
        toast.error(message);
      },
    }
  );

  // Test model mutation
  const testModelMutation = useMutation(
    async ({ modelName, data }) => {
      const response = await axios.post('/api/models/predict/', {
        model_name: modelName,
        data: data,
      });
      return response.data;
    },
    {
      onSuccess: (data) => {
        setTestResult(data);
        toast.success('Model test completed');
      },
      onError: (error) => {
        const message = error.response?.data?.error || 'Failed to test model';
        toast.error(message);
      },
    }
  );

  const handleTrainModel = (data) => {
    trainModelMutation.mutate(data);
  };

  const handleTestModel = () => {
    if (!selectedModel || !testData) {
      toast.error('Please select a model and provide test data');
      return;
    }

    try {
      const dataArray = JSON.parse(testData);
      if (!Array.isArray(dataArray)) {
        throw new Error('Data must be an array');
      }
      
      testModelMutation.mutate({
        modelName: selectedModel.model_name,
        data: dataArray,
      });
    } catch (error) {
      toast.error('Invalid test data format. Please provide a JSON array of numbers.');
    }
  };

  const getModelTypeIcon = (modelType) => {
    return <ModelIcon />;
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'success';
      case 'training':
        return 'warning';
      case 'inactive':
        return 'default';
      case 'deprecated':
        return 'error';
      default:
        return 'default';
    }
  };

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return 'Never';
    try {
      return format(new Date(timestamp), 'MMM dd, yyyy HH:mm');
    } catch (error) {
      return 'Invalid date';
    }
  };

  const availableModels = modelsData?.models || [];
  const dbModels = dbModelsData?.results || [];

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1">
          ML Models
        </Typography>
        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="outlined"
            startIcon={<TestIcon />}
            onClick={() => setTestDialogOpen(true)}
            disabled={availableModels.length === 0}
          >
            Test Model
          </Button>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setTrainDialogOpen(true)}
          >
            Train New Model
          </Button>
        </Box>
      </Box>

      {/* Statistics */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6" color="primary">
                {availableModels.length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Available Models
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6" color="success.main">
                {dbModels.filter(m => m.status === 'active').length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Active Models
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6" color="warning.main">
                {dbModels.filter(m => m.status === 'training').length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Training
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography variant="h6" color="info.main">
                {availableModels.filter(m => m.model_class?.includes('Autoencoder')).length}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Autoencoders
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Available Models */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Available Models
          </Typography>
          
          {isLoading ? (
            <LinearProgress />
          ) : availableModels.length === 0 ? (
            <Typography variant="body2" color="text.secondary" align="center" sx={{ py: 4 }}>
              No trained models available. Train your first model to get started.
            </Typography>
          ) : (
            <Grid container spacing={2}>
              {availableModels.map((model, index) => (
                <Grid item xs={12} md={6} lg={4} key={index}>
                  <Card variant="outlined">
                    <CardContent>
                      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                        {getModelTypeIcon(model.model_class)}
                        <Typography variant="subtitle1" sx={{ ml: 1, flexGrow: 1 }}>
                          {model.model_name}
                        </Typography>
                        <Chip
                          label={model.loaded ? 'Loaded' : 'Available'}
                          color={model.loaded ? 'success' : 'default'}
                          size="small"
                        />
                      </Box>
                      
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Type: {model.model_class}
                      </Typography>
                      
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Window Size: {model.config?.input_dim || model.window_size || 'N/A'}
                      </Typography>
                      
                      {model.evaluation && (
                        <Box sx={{ mt: 2 }}>
                          <Typography variant="caption" color="text.secondary">
                            Threshold: {model.evaluation.threshold?.toFixed(3)}
                          </Typography>
                          {model.evaluation.precision && (
                            <Typography variant="caption" color="text.secondary" sx={{ ml: 2 }}>
                              Precision: {model.evaluation.precision.toFixed(3)}
                            </Typography>
                          )}
                        </Box>
                      )}
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          )}
        </CardContent>
      </Card>

      {/* Database Models */}
      {dbModels.length > 0 && (
        <Card>
          <CardContent>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Registered Models
            </Typography>
            
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Type</TableCell>
                    <TableCell>Device Type</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Performance</TableCell>
                    <TableCell>Last Used</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {dbModels.map((model) => (
                    <TableRow key={model.id}>
                      <TableCell>
                        <Typography variant="body2" fontWeight={500}>
                          {model.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          v{model.version}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                          {model.model_type}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                          {model.device_type}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {model.metric_name}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={model.status.toUpperCase()}
                          color={getStatusColor(model.status)}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        {model.f1_score ? (
                          <Typography variant="body2">
                            F1: {model.f1_score.toFixed(3)}
                          </Typography>
                        ) : (
                          <Typography variant="body2" color="text.secondary">
                            N/A
                          </Typography>
                        )}
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {formatTimestamp(model.last_used)}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>
      )}

      {/* Train Model Dialog */}
      <Dialog
        open={trainDialogOpen}
        onClose={() => setTrainDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <form onSubmit={handleSubmit(handleTrainModel)}>
          <DialogTitle>Train New Model</DialogTitle>
          <DialogContent>
            <Grid container spacing={2} sx={{ mt: 1 }}>
              <Grid item xs={12} sm={6}>
                <Controller
                  name="model_type"
                  control={control}
                  render={({ field }) => (
                    <FormControl fullWidth>
                      <InputLabel>Model Type</InputLabel>
                      <Select {...field} label="Model Type">
                        <MenuItem value="autoencoder">Autoencoder</MenuItem>
                        <MenuItem value="lstm">LSTM</MenuItem>
                      </Select>
                    </FormControl>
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
                        <MenuItem value="temperature">Temperature</MenuItem>
                        <MenuItem value="vibration">Vibration</MenuItem>
                        <MenuItem value="pressure">Pressure</MenuItem>
                        <MenuItem value="humidity">Humidity</MenuItem>
                        <MenuItem value="accelerometer">Accelerometer</MenuItem>
                      </Select>
                    </FormControl>
                  )}
                />
              </Grid>
              
              <Grid item xs={12}>
                <Controller
                  name="metric_name"
                  control={control}
                  rules={{ required: 'Metric name is required' }}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Metric Name"
                      error={!!errors.metric_name}
                      helperText={errors.metric_name?.message}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="config.window_size"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Window Size"
                      type="number"
                      inputProps={{ min: 10, max: 200 }}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="config.epochs"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Training Epochs"
                      type="number"
                      inputProps={{ min: 10, max: 500 }}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="config.duration_hours"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Training Data Duration (hours)"
                      type="number"
                      inputProps={{ min: 24, max: 720 }}
                    />
                  )}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Controller
                  name="config.anomaly_rate"
                  control={control}
                  render={({ field }) => (
                    <TextField
                      {...field}
                      fullWidth
                      label="Anomaly Rate"
                      type="number"
                      inputProps={{ min: 0.01, max: 0.5, step: 0.01 }}
                    />
                  )}
                />
              </Grid>
            </Grid>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setTrainDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={trainModelMutation.isLoading}
            >
              {trainModelMutation.isLoading ? 'Training...' : 'Start Training'}
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      {/* Test Model Dialog */}
      <Dialog
        open={testDialogOpen}
        onClose={() => setTestDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Test Model</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Select Model</InputLabel>
                <Select
                  value={selectedModel?.model_name || ''}
                  label="Select Model"
                  onChange={(e) => {
                    const model = availableModels.find(m => m.model_name === e.target.value);
                    setSelectedModel(model);
                  }}
                >
                  {availableModels.map((model, index) => (
                    <MenuItem key={index} value={model.model_name}>
                      {model.model_name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Test Data (JSON Array)"
                multiline
                rows={4}
                value={testData}
                onChange={(e) => setTestData(e.target.value)}
                placeholder='[1.2, 1.5, 1.8, 2.1, 2.4, ...]'
                helperText="Provide a JSON array of numeric values"
              />
            </Grid>
            
            {testResult && (
              <Grid item xs={12}>
                <Card variant="outlined">
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Test Result
                    </Typography>
                    <Grid container spacing={2}>
                      <Grid item xs={12} sm={6}>
                        <Typography variant="body2">
                          <strong>Is Anomaly:</strong> {testResult.is_anomaly ? 'Yes' : 'No'}
                        </Typography>
                      </Grid>
                      <Grid item xs={12} sm={6}>
                        <Typography variant="body2">
                          <strong>Confidence:</strong> {testResult.confidence?.toFixed(3) || 'N/A'}
                        </Typography>
                      </Grid>
                      {testResult.anomaly_score && (
                        <Grid item xs={12} sm={6}>
                          <Typography variant="body2">
                            <strong>Anomaly Score:</strong> {testResult.anomaly_score.toFixed(3)}
                          </Typography>
                        </Grid>
                      )}
                      <Grid item xs={12} sm={6}>
                        <Typography variant="body2">
                          <strong>Threshold:</strong> {testResult.threshold?.toFixed(3) || 'N/A'}
                        </Typography>
                      </Grid>
                    </Grid>
                  </CardContent>
                </Card>
              </Grid>
            )}
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTestDialogOpen(false)}>
            Close
          </Button>
          <Button
            variant="contained"
            onClick={handleTestModel}
            disabled={testModelMutation.isLoading || !selectedModel || !testData}
          >
            {testModelMutation.isLoading ? 'Testing...' : 'Test Model'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Models;
