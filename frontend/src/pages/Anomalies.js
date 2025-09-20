import React, { useState } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  TextField,
  InputAdornment,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  IconButton,
  Menu,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from '@mui/material';
import {
  Search as SearchIcon,
  FilterList as FilterIcon,
  MoreVert as MoreVertIcon,
  CheckCircle as CheckCircleIcon,
  Cancel as CancelIcon,
  Visibility as VisibilityIcon,
} from '@mui/icons-material';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import axios from 'axios';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

import { useWebSocket } from '../contexts/WebSocketContext';

const Anomalies = () => {
  const { anomalies: realtimeAnomalies } = useWebSocket();
  const queryClient = useQueryClient();
  const [searchTerm, setSearchTerm] = useState('');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [actionAnchor, setActionAnchor] = useState(null);
  const [actionAnomaly, setActionAnomaly] = useState(null);

  // Fetch anomalies
  const { data: anomaliesData, isLoading, error } = useQuery(
    ['anomalies', searchTerm, severityFilter, statusFilter, page, rowsPerPage],
    async () => {
      const params = new URLSearchParams();
      if (searchTerm) params.append('search', searchTerm);
      if (severityFilter !== 'all') params.append('severity', severityFilter);
      if (statusFilter !== 'all') params.append('status', statusFilter);
      params.append('page', page + 1);
      params.append('page_size', rowsPerPage);
      
      const response = await axios.get(`/api/anomalies/anomalies/?${params}`);
      return response.data;
    },
    {
      keepPreviousData: true,
      onError: (error) => {
        toast.error('Failed to fetch anomalies');
        console.error('Anomalies fetch error:', error);
      },
    }
  );

  // Update anomaly status mutation
  const updateAnomalyMutation = useMutation(
    async ({ anomalyId, status, notes }) => {
      const response = await axios.patch(`/api/anomalies/anomalies/${anomalyId}/`, {
        status,
        notes,
      });
      return response.data;
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries('anomalies');
        toast.success('Anomaly updated successfully');
        setActionAnchor(null);
        setActionAnomaly(null);
      },
      onError: (error) => {
        const message = error.response?.data?.detail || 'Failed to update anomaly';
        toast.error(message);
      },
    }
  );

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical':
        return 'secondary';
      case 'high':
        return 'error';
      case 'medium':
        return 'warning';
      case 'low':
        return 'success';
      default:
        return 'default';
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'new':
        return 'error';
      case 'acknowledged':
        return 'info';
      case 'investigating':
        return 'warning';
      case 'resolved':
        return 'success';
      case 'false_positive':
        return 'default';
      default:
        return 'default';
    }
  };

  const handleActionClick = (event, anomaly) => {
    event.stopPropagation();
    setActionAnchor(event.currentTarget);
    setActionAnomaly(anomaly);
  };

  const handleActionClose = () => {
    setActionAnchor(null);
    setActionAnomaly(null);
  };

  const handleStatusUpdate = (status) => {
    if (actionAnomaly) {
      updateAnomalyMutation.mutate({
        anomalyId: actionAnomaly.id,
        status,
        notes: `Status updated to ${status}`,
      });
    }
  };

  const handleViewDetails = (anomaly) => {
    setSelectedAnomaly(anomaly);
    setDetailsOpen(true);
  };

  const formatTimestamp = (timestamp) => {
    try {
      return format(new Date(timestamp), 'MMM dd, yyyy HH:mm:ss');
    } catch (error) {
      return 'Invalid date';
    }
  };

  const anomalies = anomaliesData?.results || [];
  const totalCount = anomaliesData?.count || 0;

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1">
          Anomalies
        </Typography>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Chip
            label={`${realtimeAnomalies.filter(a => a.status === 'new').length} new`}
            color="error"
            variant="outlined"
          />
          <Chip
            label={`${totalCount} total`}
            color="primary"
            variant="outlined"
          />
        </Box>
      </Box>

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                placeholder="Search anomalies..."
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
                <InputLabel>Severity</InputLabel>
                <Select
                  value={severityFilter}
                  label="Severity"
                  onChange={(e) => setSeverityFilter(e.target.value)}
                >
                  <MenuItem value="all">All Severities</MenuItem>
                  <MenuItem value="critical">Critical</MenuItem>
                  <MenuItem value="high">High</MenuItem>
                  <MenuItem value="medium">Medium</MenuItem>
                  <MenuItem value="low">Low</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth>
                <InputLabel>Status</InputLabel>
                <Select
                  value={statusFilter}
                  label="Status"
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <MenuItem value="all">All Statuses</MenuItem>
                  <MenuItem value="new">New</MenuItem>
                  <MenuItem value="acknowledged">Acknowledged</MenuItem>
                  <MenuItem value="investigating">Investigating</MenuItem>
                  <MenuItem value="resolved">Resolved</MenuItem>
                  <MenuItem value="false_positive">False Positive</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={2}>
              <Button
                fullWidth
                variant="outlined"
                startIcon={<FilterIcon />}
                onClick={() => {
                  setSearchTerm('');
                  setSeverityFilter('all');
                  setStatusFilter('all');
                }}
              >
                Clear
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Anomalies Table */}
      <Card>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Device</TableCell>
                <TableCell>Metric</TableCell>
                <TableCell>Severity</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Score</TableCell>
                <TableCell>Detected At</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {isLoading ? (
                <TableRow>
                  <TableCell colSpan={7} align="center">
                    Loading anomalies...
                  </TableCell>
                </TableRow>
              ) : anomalies.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} align="center">
                    No anomalies found
                  </TableCell>
                </TableRow>
              ) : (
                anomalies.map((anomaly) => (
                  <TableRow
                    key={anomaly.id}
                    hover
                    sx={{ cursor: 'pointer' }}
                    onClick={() => handleViewDetails(anomaly)}
                  >
                    <TableCell>
                      <Typography variant="body2" fontWeight={500}>
                        {anomaly.device_name}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {anomaly.device_type}
                      </Typography>
                    </TableCell>
                    <TableCell>{anomaly.metric_name}</TableCell>
                    <TableCell>
                      <Chip
                        label={anomaly.severity.toUpperCase()}
                        color={getSeverityColor(anomaly.severity)}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={anomaly.status.replace('_', ' ').toUpperCase()}
                        color={getStatusColor(anomaly.status)}
                        size="small"
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      {anomaly.anomaly_score?.toFixed(3) || 'N/A'}
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {formatTimestamp(anomaly.detected_at)}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <IconButton
                        size="small"
                        onClick={(e) => handleActionClick(e, anomaly)}
                      >
                        <MoreVertIcon />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
        
        <TablePagination
          component="div"
          count={totalCount}
          page={page}
          onPageChange={(event, newPage) => setPage(newPage)}
          rowsPerPage={rowsPerPage}
          onRowsPerPageChange={(event) => {
            setRowsPerPage(parseInt(event.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </Card>

      {/* Action Menu */}
      <Menu
        anchorEl={actionAnchor}
        open={Boolean(actionAnchor)}
        onClose={handleActionClose}
      >
        <MenuItem onClick={() => handleStatusUpdate('acknowledged')}>
          <CheckCircleIcon sx={{ mr: 1 }} />
          Acknowledge
        </MenuItem>
        <MenuItem onClick={() => handleStatusUpdate('investigating')}>
          <VisibilityIcon sx={{ mr: 1 }} />
          Investigate
        </MenuItem>
        <MenuItem onClick={() => handleStatusUpdate('resolved')}>
          <CheckCircleIcon sx={{ mr: 1 }} />
          Resolve
        </MenuItem>
        <MenuItem onClick={() => handleStatusUpdate('false_positive')}>
          <CancelIcon sx={{ mr: 1 }} />
          Mark False Positive
        </MenuItem>
      </Menu>

      {/* Anomaly Details Dialog */}
      <Dialog
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          Anomaly Details
        </DialogTitle>
        <DialogContent>
          {selectedAnomaly && (
            <Grid container spacing={2}>
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Device
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {selectedAnomaly.device_name} ({selectedAnomaly.device_type})
                </Typography>
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Metric
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {selectedAnomaly.metric_name}
                </Typography>
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Severity
                </Typography>
                <Chip
                  label={selectedAnomaly.severity.toUpperCase()}
                  color={getSeverityColor(selectedAnomaly.severity)}
                  size="small"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Status
                </Typography>
                <Chip
                  label={selectedAnomaly.status.replace('_', ' ').toUpperCase()}
                  color={getStatusColor(selectedAnomaly.status)}
                  size="small"
                  variant="outlined"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Anomaly Score
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {selectedAnomaly.anomaly_score?.toFixed(3) || 'N/A'}
                </Typography>
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle2" gutterBottom>
                  Threshold
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {selectedAnomaly.threshold?.toFixed(3) || 'N/A'}
                </Typography>
              </Grid>
              
              <Grid item xs={12}>
                <Typography variant="subtitle2" gutterBottom>
                  Time Range
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {formatTimestamp(selectedAnomaly.start_time)} - {formatTimestamp(selectedAnomaly.end_time)}
                </Typography>
              </Grid>
              
              {selectedAnomaly.description && (
                <Grid item xs={12}>
                  <Typography variant="subtitle2" gutterBottom>
                    Description
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {selectedAnomaly.description}
                  </Typography>
                </Grid>
              )}
              
              {selectedAnomaly.notes && (
                <Grid item xs={12}>
                  <Typography variant="subtitle2" gutterBottom>
                    Notes
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {selectedAnomaly.notes}
                  </Typography>
                </Grid>
              )}
            </Grid>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDetailsOpen(false)}>
            Close
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Anomalies;
