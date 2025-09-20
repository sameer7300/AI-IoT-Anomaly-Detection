import React from 'react';
import {
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Badge,
  Box,
  Button,
  Chip,
  Menu,
  MenuItem,
  Avatar,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Notifications as NotificationsIcon,
  AccountCircle,
  Wifi,
  WifiOff,
} from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import { useWebSocket } from '../../contexts/WebSocketContext';

const Navbar = ({ onSidebarToggle }) => {
  const { user, logout } = useAuth();
  const { connected, anomalies } = useWebSocket();
  const [anchorEl, setAnchorEl] = React.useState(null);
  const [notificationAnchor, setNotificationAnchor] = React.useState(null);

  // Get unread anomalies count (show all recent anomalies as notifications)
  const unreadAnomalies = anomalies.length;
  
  // Debug logging
  React.useEffect(() => {
    console.log('Navbar - Anomalies updated:', anomalies.length, anomalies);
  }, [anomalies]);

  const handleProfileMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setAnchorEl(null);
  };

  const handleNotificationMenuOpen = (event) => {
    setNotificationAnchor(event.currentTarget);
  };

  const handleNotificationMenuClose = () => {
    setNotificationAnchor(null);
  };

  const handleLogout = () => {
    logout();
    handleProfileMenuClose();
  };

  return (
    <AppBar
      position="sticky"
      sx={{
        zIndex: (theme) => theme.zIndex.drawer + 1,
        backgroundColor: 'white',
        color: 'text.primary',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
      }}
    >
      <Toolbar>
        {/* Menu button */}
        <IconButton
          edge="start"
          color="inherit"
          aria-label="menu"
          onClick={onSidebarToggle}
          sx={{ mr: 2 }}
        >
          <MenuIcon />
        </IconButton>

        {/* Title */}
        <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
          IoT Anomaly Detection
        </Typography>

        {/* Connection status */}
        <Box sx={{ display: 'flex', alignItems: 'center', mr: 2 }}>
          <Chip
            icon={connected ? <Wifi /> : <WifiOff />}
            label={connected ? 'Connected' : 'Disconnected'}
            color={connected ? 'success' : 'error'}
            variant="outlined"
            size="small"
          />
        </Box>

        {/* Notifications */}
        <IconButton
          color="inherit"
          onClick={handleNotificationMenuOpen}
          sx={{ mr: 1 }}
        >
          <Badge 
            badgeContent={unreadAnomalies > 0 ? unreadAnomalies : null} 
            color="error"
            max={99}
          >
            <NotificationsIcon />
          </Badge>
        </IconButton>

        {/* Profile menu */}
        <IconButton
          edge="end"
          color="inherit"
          onClick={handleProfileMenuOpen}
        >
          <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main' }}>
            {user?.username?.charAt(0).toUpperCase() || 'U'}
          </Avatar>
        </IconButton>

        {/* Profile dropdown */}
        <Menu
          anchorEl={anchorEl}
          open={Boolean(anchorEl)}
          onClose={handleProfileMenuClose}
          anchorOrigin={{
            vertical: 'bottom',
            horizontal: 'right',
          }}
          transformOrigin={{
            vertical: 'top',
            horizontal: 'right',
          }}
        >
          <MenuItem disabled>
            <Box>
              <Typography variant="subtitle2">{user?.username}</Typography>
              <Typography variant="caption" color="text.secondary">
                {user?.email}
              </Typography>
            </Box>
          </MenuItem>
          <MenuItem onClick={handleProfileMenuClose}>Profile</MenuItem>
          <MenuItem onClick={handleProfileMenuClose}>Settings</MenuItem>
          <MenuItem onClick={handleLogout}>Logout</MenuItem>
        </Menu>

        {/* Notifications dropdown */}
        <Menu
          anchorEl={notificationAnchor}
          open={Boolean(notificationAnchor)}
          onClose={handleNotificationMenuClose}
          anchorOrigin={{
            vertical: 'bottom',
            horizontal: 'right',
          }}
          transformOrigin={{
            vertical: 'top',
            horizontal: 'right',
          }}
          PaperProps={{
            sx: { width: 320, maxHeight: 400 }
          }}
        >
          <MenuItem disabled sx={{ py: 1 }}>
            <Typography variant="h6" sx={{ fontWeight: 'bold' }}>
              Notifications ({anomalies.length})
            </Typography>
          </MenuItem>
          {anomalies.length === 0 ? (
            <MenuItem disabled>
              <Typography variant="body2" color="text.secondary">
                No recent anomalies
              </Typography>
            </MenuItem>
          ) : (
            anomalies.filter(anomaly => anomaly != null).slice(0, 5).map((anomaly, index) => (
              <MenuItem
                key={anomaly.id || index}
                onClick={handleNotificationMenuClose}
                sx={{ 
                  whiteSpace: 'normal', 
                  py: 1.5,
                  borderBottom: index < Math.min(anomalies.length, 5) - 1 ? '1px solid #eee' : 'none'
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'flex-start', width: '100%' }}>
                  <Box sx={{ 
                    width: 8, 
                    height: 8, 
                    borderRadius: '50%', 
                    bgcolor: (anomaly?.severity === 'high') ? 'error.main' : 
                             (anomaly?.severity === 'medium') ? 'warning.main' : 'info.main',
                    mt: 0.5,
                    mr: 1,
                    flexShrink: 0
                  }} />
                  <Box sx={{ flex: 1 }}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 'medium' }}>
                      🚨 {anomaly.device_name || 'Device'} Alert
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {anomaly?.severity?.toUpperCase() || 'UNKNOWN'} anomaly in {anomaly?.metric_name || 'sensor'}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {anomaly.detected_at ? new Date(anomaly.detected_at).toLocaleString() : 'Just now'}
                    </Typography>
                  </Box>
                </Box>
              </MenuItem>
            ))
          )}
          {anomalies.length > 5 && (
            <MenuItem onClick={handleNotificationMenuClose}>
              <Typography variant="body2" color="primary">
                View all anomalies
              </Typography>
            </MenuItem>
          )}
        </Menu>
      </Toolbar>
    </AppBar>
  );
};

export default Navbar;
