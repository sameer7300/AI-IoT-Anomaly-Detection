# 🛠️ Development Setup Guide

## 🚀 **Quick Start (Without Celery/Redis)**

For development and testing, you can run the v1.1 system without setting up Celery and Redis. The system will automatically fall back to synchronous processing.

### **1. Basic Django Setup**
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Start Django server
python manage.py runserver 0.0.0.0:8000
```

### **2. Start Frontend**
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

### **3. Test v1.1 Features**
```bash
cd backend

# Test API endpoints
python test_v1_1_api.py

# Check ensemble status
python manage.py check_ensemble_status

# Create test data
python test_v1_1.py
```

---

## ⚡ **Full Production Setup (With Celery/Redis)**

For production or full async processing, set up Celery and Redis:

### **1. Install Redis**

#### **Windows (using Chocolatey):**
```bash
choco install redis-64
redis-server
```

#### **Windows (using WSL):**
```bash
wsl --install
wsl
sudo apt update
sudo apt install redis-server
redis-server
```

#### **macOS:**
```bash
brew install redis
brew services start redis
```

#### **Linux:**
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis
sudo systemctl enable redis
```

### **2. Start Celery Worker**
```bash
cd backend

# Start Celery worker
celery -A django_project worker --loglevel=info

# Optional: Start Celery beat (for scheduled tasks)
celery -A django_project beat --loglevel=info
```

### **3. Verify Setup**
```bash
# Test Redis connection
redis-cli ping
# Should return: PONG

# Test Celery
python -c "from celery import Celery; app = Celery('test'); print('Celery OK')"
```

---

## 🔧 **Configuration Options**

### **Environment Variables**
Create a `.env` file in the backend directory:

```bash
# Development (no Celery)
DEBUG=True
CELERY_TASK_ALWAYS_EAGER=True

# Production (with Celery)
DEBUG=False
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### **Django Settings**
The system automatically detects if Celery is available:

```python
# In settings.py
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', 'False').lower() == 'true'

# If True, tasks run synchronously (good for development)
# If False, tasks run asynchronously (good for production)
```

---

## 🧪 **Testing Different Modes**

### **Test Synchronous Mode (No Celery)**
```bash
# Stop Redis if running
# Stop Celery worker if running

# Test training API
curl -X POST http://localhost:8000/api/anomalies/anomalies/train_ensemble_models/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{"hours": 24}'

# Should return: "mode": "sync"
```

### **Test Asynchronous Mode (With Celery)**
```bash
# Start Redis
redis-server

# Start Celery worker
celery -A django_project worker --loglevel=info

# Test training API (same command as above)
# Should return: "mode": "async"
```

---

## 🐛 **Troubleshooting**

### **Issue: "No connection could be made"**
**Cause:** Redis is not running or not accessible

**Solutions:**
1. **For Development:** Let it fall back to sync mode (no action needed)
2. **For Production:** Start Redis server
   ```bash
   # Windows
   redis-server
   
   # Linux/macOS
   sudo systemctl start redis
   # or
   brew services start redis
   ```

### **Issue: "Celery worker not receiving tasks"**
**Cause:** Worker not started or wrong broker URL

**Solutions:**
```bash
# Check Redis is running
redis-cli ping

# Start worker with verbose logging
celery -A django_project worker --loglevel=debug

# Check broker URL in settings
python manage.py shell
>>> from django.conf import settings
>>> print(settings.CELERY_BROKER_URL)
```

### **Issue: "Training takes too long"**
**Cause:** Synchronous training blocks the web request

**Solutions:**
1. **Use async mode** (recommended for production)
2. **Reduce training data** with `hours` parameter
3. **Use management command** for large training jobs:
   ```bash
   python manage.py train_ensemble_models --device-id <uuid>
   ```

---

## 📊 **Performance Comparison**

### **Synchronous Mode (Development):**
- ✅ **Easy setup** - No additional services
- ✅ **Simple debugging** - Direct error messages
- ❌ **Blocks web requests** - UI freezes during training
- ❌ **Limited scalability** - One task at a time

### **Asynchronous Mode (Production):**
- ✅ **Non-blocking** - UI remains responsive
- ✅ **Scalable** - Multiple workers, parallel processing
- ✅ **Robust** - Task retry, failure handling
- ❌ **Complex setup** - Requires Redis and Celery

---

## 🎯 **Recommended Workflows**

### **For Development:**
1. Start with **synchronous mode** (no Celery setup needed)
2. Use management commands for heavy operations
3. Test API endpoints with small datasets
4. Focus on feature development and UI

### **For Testing:**
1. Use **synchronous mode** for unit tests
2. Use **asynchronous mode** for integration tests
3. Test both modes to ensure compatibility
4. Verify error handling in both scenarios

### **For Production:**
1. Always use **asynchronous mode**
2. Set up Redis clustering for high availability
3. Use multiple Celery workers
4. Monitor task queues and worker health
5. Set up proper logging and alerting

---

## 🔍 **Monitoring & Debugging**

### **Check System Status:**
```bash
# Django health
python manage.py check

# Ensemble status
python manage.py check_ensemble_status

# API endpoints
python test_v1_1_api.py

# Celery workers (if using async)
celery -A django_project inspect active
```

### **Logs to Monitor:**
- **Django logs:** `logs/django.log`
- **Celery logs:** Console output from worker
- **Redis logs:** Usually in `/var/log/redis/`
- **Browser console:** Frontend errors and API calls

---

## 🎉 **Success Indicators**

### **✅ Development Setup Working:**
- Django server starts without errors
- Frontend loads at http://localhost:3000
- API endpoints return 200 status
- Training works in sync mode
- Ensemble status displays correctly

### **✅ Production Setup Working:**
- All development indicators ✅
- Redis responds to `ping`
- Celery worker shows "ready" status
- Training works in async mode
- Task monitoring shows active workers

---

**🚀 You're now ready to develop and test v1.1 Enhanced Intelligence & Analytics!**
