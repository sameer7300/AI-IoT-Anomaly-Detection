import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  Switch,
  FormControlLabel,
  TextField,
  Button,
  Divider,
  Alert,
} from '@mui/material';
import {
  Notifications as NotificationsIcon,
  Security as SecurityIcon,
  Tune as TuneIcon,
  Storage as StorageIcon,
} from '@mui/icons-material';

const Settings = () => {
  const [settings, setSettings] = React.useState({
    notifications: {
      emailAlerts: true,
      pushNotifications: true,
      anomalyThreshold: 0.7,
      alertCooldown: 15,
    },
    security: {
      twoFactorAuth: false,
      sessionTimeout: 30,
      apiRateLimit: 1000,
    },
    system: {
      dataRetention: 90,
      autoBackup: true,
      maxConcurrentConnections: 100,
      logLevel: 'INFO',
    },
  });

  const handleSettingChange = (category, setting, value) => {
    setSettings(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [setting]: value,
      },
    }));
  };

  const handleSave = () => {
    // Here you would typically save settings to the backend
    console.log('Saving settings:', settings);
    // For now, just show a success message
    alert('Settings saved successfully!');
  };

  const SettingsSection = ({ title, icon, children }) => (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
          {icon}
          <Typography variant="h6" sx={{ ml: 1 }}>
            {title}
          </Typography>
        </Box>
        {children}
      </CardContent>
    </Card>
  );

  return (
    <Box sx={{ flexGrow: 1 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1">
          Settings
        </Typography>
        <Button variant="contained" onClick={handleSave}>
          Save Changes
        </Button>
      </Box>

      <Grid container spacing={3}>
        <Grid item xs={12} lg={8}>
          {/* Notification Settings */}
          <SettingsSection
            title="Notifications"
            icon={<NotificationsIcon color="primary" />}
          >
            <Grid container spacing={3}>
              <Grid item xs={12} sm={6}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.notifications.emailAlerts}
                      onChange={(e) => handleSettingChange('notifications', 'emailAlerts', e.target.checked)}
                    />
                  }
                  label="Email Alerts"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.notifications.pushNotifications}
                      onChange={(e) => handleSettingChange('notifications', 'pushNotifications', e.target.checked)}
                    />
                  }
                  label="Push Notifications"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Anomaly Threshold"
                  type="number"
                  value={settings.notifications.anomalyThreshold}
                  onChange={(e) => handleSettingChange('notifications', 'anomalyThreshold', parseFloat(e.target.value))}
                  inputProps={{ min: 0, max: 1, step: 0.1 }}
                  helperText="Minimum score to trigger alerts (0-1)"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Alert Cooldown (minutes)"
                  type="number"
                  value={settings.notifications.alertCooldown}
                  onChange={(e) => handleSettingChange('notifications', 'alertCooldown', parseInt(e.target.value))}
                  inputProps={{ min: 1, max: 1440 }}
                  helperText="Minimum time between alerts for same device"
                />
              </Grid>
            </Grid>
          </SettingsSection>

          {/* Security Settings */}
          <SettingsSection
            title="Security"
            icon={<SecurityIcon color="primary" />}
          >
            <Grid container spacing={3}>
              <Grid item xs={12} sm={6}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.security.twoFactorAuth}
                      onChange={(e) => handleSettingChange('security', 'twoFactorAuth', e.target.checked)}
                    />
                  }
                  label="Two-Factor Authentication"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Session Timeout (minutes)"
                  type="number"
                  value={settings.security.sessionTimeout}
                  onChange={(e) => handleSettingChange('security', 'sessionTimeout', parseInt(e.target.value))}
                  inputProps={{ min: 5, max: 1440 }}
                />
              </Grid>
              
              <Grid item xs={12}>
                <TextField
                  fullWidth
                  label="API Rate Limit (requests/hour)"
                  type="number"
                  value={settings.security.apiRateLimit}
                  onChange={(e) => handleSettingChange('security', 'apiRateLimit', parseInt(e.target.value))}
                  inputProps={{ min: 100, max: 10000 }}
                />
              </Grid>
            </Grid>
          </SettingsSection>

          {/* System Settings */}
          <SettingsSection
            title="System"
            icon={<TuneIcon color="primary" />}
          >
            <Grid container spacing={3}>
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Data Retention (days)"
                  type="number"
                  value={settings.system.dataRetention}
                  onChange={(e) => handleSettingChange('system', 'dataRetention', parseInt(e.target.value))}
                  inputProps={{ min: 7, max: 365 }}
                  helperText="How long to keep sensor data"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.system.autoBackup}
                      onChange={(e) => handleSettingChange('system', 'autoBackup', e.target.checked)}
                    />
                  }
                  label="Automatic Backup"
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  label="Max Concurrent Connections"
                  type="number"
                  value={settings.system.maxConcurrentConnections}
                  onChange={(e) => handleSettingChange('system', 'maxConcurrentConnections', parseInt(e.target.value))}
                  inputProps={{ min: 10, max: 1000 }}
                />
              </Grid>
              
              <Grid item xs={12} sm={6}>
                <TextField
                  fullWidth
                  select
                  label="Log Level"
                  value={settings.system.logLevel}
                  onChange={(e) => handleSettingChange('system', 'logLevel', e.target.value)}
                  SelectProps={{ native: true }}
                >
                  <option value="DEBUG">DEBUG</option>
                  <option value="INFO">INFO</option>
                  <option value="WARNING">WARNING</option>
                  <option value="ERROR">ERROR</option>
                </TextField>
              </Grid>
            </Grid>
          </SettingsSection>
        </Grid>

        <Grid item xs={12} lg={4}>
          {/* System Information */}
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <StorageIcon color="primary" />
                <Typography variant="h6" sx={{ ml: 1 }}>
                  System Information
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Version
                </Typography>
                <Typography variant="body1">
                  v1.0.0
                </Typography>
              </Box>
              
              <Divider sx={{ my: 2 }} />
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Database Status
                </Typography>
                <Typography variant="body1" color="success.main">
                  Connected
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  WebSocket Status
                </Typography>
                <Typography variant="body1" color="success.main">
                  Active
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  ML Service Status
                </Typography>
                <Typography variant="body1" color="success.main">
                  Running
                </Typography>
              </Box>
              
              <Divider sx={{ my: 2 }} />
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Storage Used
                </Typography>
                <Typography variant="body1">
                  2.3 GB / 10 GB
                </Typography>
              </Box>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Active Connections
                </Typography>
                <Typography variant="body1">
                  12 / 100
                </Typography>
              </Box>
            </CardContent>
          </Card>

          {/* Alerts */}
          <Box sx={{ mt: 3 }}>
            <Alert severity="info" sx={{ mb: 2 }}>
              Changes to security settings will require you to log in again.
            </Alert>
            
            <Alert severity="warning">
              Reducing data retention will permanently delete older records.
            </Alert>
          </Box>
        </Grid>
      </Grid>
    </Box>
  );
};

export default Settings;
