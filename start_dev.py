#!/usr/bin/env python3
"""
Development startup script for IoT Anomaly Detection Platform.
This script helps start all the necessary services for development.
"""

import os
import sys
import subprocess
import time
import signal
import threading
from pathlib import Path

# Colors for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_colored(message, color=Colors.OKGREEN):
    print(f"{color}{message}{Colors.ENDC}")

def print_header(message):
    print_colored(f"\n{'='*60}", Colors.HEADER)
    print_colored(f" {message}", Colors.HEADER)
    print_colored(f"{'='*60}", Colors.HEADER)

def run_command(command, cwd=None, shell=True):
    """Run a command and return the process."""
    try:
        process = subprocess.Popen(
            command,
            shell=shell,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        return process
    except Exception as e:
        print_colored(f"Error running command '{command}': {e}", Colors.FAIL)
        return None

def check_requirements():
    """Check if required tools are installed."""
    print_header("Checking Requirements")
    
    requirements = {
        'python': 'python --version',
        'node': 'node --version',
        'npm': 'npm --version',
    }
    
    missing = []
    for tool, command in requirements.items():
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                version = result.stdout.strip()
                print_colored(f"✓ {tool}: {version}", Colors.OKGREEN)
            else:
                missing.append(tool)
                print_colored(f"✗ {tool}: Not found", Colors.FAIL)
        except Exception:
            missing.append(tool)
            print_colored(f"✗ {tool}: Not found", Colors.FAIL)
    
    if missing:
        print_colored(f"\nMissing requirements: {', '.join(missing)}", Colors.FAIL)
        print_colored("Please install the missing tools and try again.", Colors.WARNING)
        return False
    
    return True

def setup_backend():
    """Set up the Django backend."""
    print_header("Setting Up Backend")
    
    backend_dir = Path(__file__).parent / "backend"
    
    # Check if virtual environment exists
    venv_path = backend_dir / "venv"
    if not venv_path.exists():
        print_colored("Creating virtual environment...", Colors.OKCYAN)
        subprocess.run([sys.executable, "-m", "venv", "venv"], cwd=backend_dir)
    
    # Activate virtual environment and install dependencies
    if os.name == 'nt':  # Windows
        pip_path = venv_path / "Scripts" / "pip.exe"
        python_path = venv_path / "Scripts" / "python.exe"
    else:  # Unix/Linux/Mac
        pip_path = venv_path / "bin" / "pip"
        python_path = venv_path / "bin" / "python"
    
    print_colored("Installing Python dependencies...", Colors.OKCYAN)
    subprocess.run([str(pip_path), "install", "-r", "requirements.txt"], cwd=backend_dir)
    
    # Run migrations
    print_colored("Running database migrations...", Colors.OKCYAN)
    subprocess.run([str(python_path), "manage.py", "migrate"], cwd=backend_dir)
    
    # Create superuser if it doesn't exist
    print_colored("Setting up admin user...", Colors.OKCYAN)
    create_superuser_script = """
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('Superuser created: admin/admin123')
else:
    print('Superuser already exists')
"""
    
    subprocess.run([
        str(python_path), "manage.py", "shell", "-c", create_superuser_script
    ], cwd=backend_dir)
    
    return python_path

def setup_frontend():
    """Set up the React frontend."""
    print_header("Setting Up Frontend")
    
    frontend_dir = Path(__file__).parent / "frontend"
    
    # Install npm dependencies
    print_colored("Installing Node.js dependencies...", Colors.OKCYAN)
    subprocess.run(["npm", "install"], cwd=frontend_dir)
    
    return True

def start_services():
    """Start all development services."""
    print_header("Starting Development Services")
    
    backend_dir = Path(__file__).parent / "backend"
    frontend_dir = Path(__file__).parent / "frontend"
    
    # Get Python path
    venv_path = backend_dir / "venv"
    if os.name == 'nt':  # Windows
        python_path = venv_path / "Scripts" / "python.exe"
    else:  # Unix/Linux/Mac
        python_path = venv_path / "bin" / "python"
    
    processes = []
    
    try:
        # Start Django development server
        print_colored("Starting Django backend on http://localhost:8000", Colors.OKGREEN)
        django_process = run_command(
            [str(python_path), "manage.py", "runserver", "0.0.0.0:8000"],
            cwd=backend_dir,
            shell=False
        )
        if django_process:
            processes.append(("Django Backend", django_process))
        
        # Wait a bit for Django to start
        time.sleep(3)
        
        # Start React development server
        print_colored("Starting React frontend on http://localhost:3000", Colors.OKGREEN)
        react_process = run_command(
            ["npm", "start"],
            cwd=frontend_dir,
            shell=False
        )
        if react_process:
            processes.append(("React Frontend", react_process))
        
        # Print startup information
        print_header("Development Environment Ready!")
        print_colored("🚀 Services started successfully!", Colors.OKGREEN)
        print_colored("📊 Frontend: http://localhost:3000", Colors.OKCYAN)
        print_colored("🔧 Backend API: http://localhost:8000/api/", Colors.OKCYAN)
        print_colored("👨‍💼 Admin Panel: http://localhost:8000/admin/", Colors.OKCYAN)
        print_colored("📚 API Docs: http://localhost:8000/api/docs/", Colors.OKCYAN)
        print_colored("\n💡 Default admin credentials: admin/admin123", Colors.WARNING)
        print_colored("\nPress Ctrl+C to stop all services", Colors.WARNING)
        
        # Wait for processes
        try:
            while True:
                time.sleep(1)
                # Check if any process has died
                for name, process in processes:
                    if process.poll() is not None:
                        print_colored(f"⚠️  {name} has stopped", Colors.WARNING)
        except KeyboardInterrupt:
            print_colored("\n🛑 Shutting down services...", Colors.WARNING)
    
    finally:
        # Clean up processes
        for name, process in processes:
            if process.poll() is None:
                print_colored(f"Stopping {name}...", Colors.OKCYAN)
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()

def main():
    """Main function."""
    print_header("IoT Anomaly Detection Platform - Development Setup")
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Setup backend
    python_path = setup_backend()
    
    # Setup frontend
    setup_frontend()
    
    # Start services
    start_services()

if __name__ == "__main__":
    main()
