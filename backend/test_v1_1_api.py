#!/usr/bin/env python
"""
Test script for v1.1 API endpoints
Tests the new ensemble status and training endpoints
"""

import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')
django.setup()

from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token

def get_auth_token():
    """Get or create an auth token for testing."""
    user, created = User.objects.get_or_create(
        username='test_api_user',
        defaults={
            'email': 'test@example.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        user.set_password('testpass123')
        user.save()
    
    token, created = Token.objects.get_or_create(user=user)
    return token.key

def test_ensemble_status_endpoint():
    """Test the ensemble status endpoint."""
    print("🧪 Testing Ensemble Status Endpoint...")
    
    token = get_auth_token()
    headers = {
        'Authorization': f'Token {token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(
            'http://localhost:8000/api/anomalies/anomalies/ensemble_status/',
            headers=headers,
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Ensemble Status API working!")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Is the Django server running on localhost:8000?")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_train_ensemble_endpoint():
    """Test the train ensemble models endpoint."""
    print("\n🧪 Testing Train Ensemble Endpoint...")
    
    token = get_auth_token()
    headers = {
        'Authorization': f'Token {token}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'hours': 24
    }
    
    try:
        response = requests.post(
            'http://localhost:8000/api/anomalies/anomalies/train_ensemble_models/',
            headers=headers,
            json=payload
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Train Ensemble API working!")
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Is the Django server running on localhost:8000?")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_anomalies_endpoint():
    """Test the basic anomalies endpoint to ensure it works."""
    print("\n🧪 Testing Basic Anomalies Endpoint...")
    
    token = get_auth_token()
    headers = {
        'Authorization': f'Token {token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.get(
            'http://localhost:8000/api/anomalies/anomalies/',
            headers=headers
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Basic Anomalies API working!")
            print(f"Found {len(data.get('results', []))} anomalies")
            return True
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Is the Django server running on localhost:8000?")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    """Run all API tests."""
    print("🚀 Testing v1.1 API Endpoints")
    print("=" * 50)
    
    results = []
    
    # Test basic endpoint first
    results.append(test_anomalies_endpoint())
    
    # Test v1.1 endpoints
    results.append(test_ensemble_status_endpoint())
    results.append(test_train_ensemble_endpoint())
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"🎉 All {total} API tests passed!")
        print("✅ v1.1 API endpoints are working correctly")
    else:
        print(f"⚠️  {passed}/{total} tests passed")
        print("❌ Some API endpoints need attention")
    
    print("\n💡 Next steps:")
    print("1. Ensure Django server is running: python manage.py runserver")
    print("2. Check that all migrations are applied: python manage.py migrate")
    print("3. Verify that the frontend can connect to these endpoints")
    
    return passed == total

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
