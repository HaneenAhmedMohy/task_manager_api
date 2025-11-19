# Task Manager API Setup Guide

This guide will help you set up and run the Task Manager REST API on your local machine.

## Prerequisites

### Python Version
- **Required**: Python 3.11 or higher
- **Recommended**: Python 3.11.6 (LTS)

### Checking Python Version
```bash
python --version
# or
python3 --version
```

If you don't have Python 3.11+ installed, download it from:
- [Official Python Website](https://www.python.org/downloads/)
- Or use your system's package manager (brew, apt, etc.)

## Installation Steps

### 1. Clone or Create the Project Directory
```bash
mkdir task-manager-api
cd task-manager-api
```

### 2. Create Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate on macOS/Linux
source venv/bin/activate

# Activate on Windows
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt after activation.

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

If `requirements.txt` doesn't exist yet, install dependencies manually:
```bash
pip install fastapi==0.111.0 uvicorn[standard]==0.29.0 pydantic==2.7.4
```

### 4. Create Data Directory
```bash
mkdir -p data
touch data/tasks.json
```

### 5. Run the Application
```bash
# Development mode with auto-reload
uvicorn main:app --reload

# Or for production
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 6. Verify Installation
Open your browser and navigate to:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/

## Development Setup

### IDE Configuration
For the best development experience, configure your IDE:

#### VSCode
1. Install Python extension
2. Select the virtual environment interpreter:
   - Open Command Palette (`Cmd+Shift+P` or `Ctrl+Shift+P`)
   - Type "Python: Select Interpreter"
   - Choose the interpreter in `./venv/bin/python`

#### PyCharm
1. File → Settings → Project → Python Interpreter
2. Click the gear → Add
3. Select "Existing environment"
4. Choose `./venv/bin/python`

### Code Formatting (Optional)
Install development tools for code quality:
```bash
pip install black isort flake8 mypy
```

Format your code:
```bash
black .
isort .
flake8 .
mypy .
```

## Environment Variables

Create a `.env` file in the project root:
```env
# Application settings
APP_NAME="Task Manager API"
APP_VERSION="1.0.0"
DEBUG=true

# Server settings
HOST=0.0.0.0
PORT=8000

# Data storage
DATA_DIR=./data
```

## Testing the Installation

### 1. Test the API Endpoints
```bash
# Test health endpoint
curl http://localhost:8000/

# Test creating a task
curl -X POST "http://localhost:8000/tasks" \
     -H "Content-Type: application/json" \
     -d '{"title": "My First Task", "description": "Testing the API"}'

# Test getting all tasks
curl http://localhost:8000/tasks
```

### 2. Test with Python
```python
import requests

# Test the API
response = requests.get("http://localhost:8000/tasks")
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

### 3. Run Tests (if implemented)
```bash
pytest
```

## Troubleshooting

### Common Issues

#### 1. Port Already in Use
If port 8000 is already in use:
```bash
# Use a different port
uvicorn main:app --port 8001

# Or find and kill the process using port 8000
lsof -ti:8000 | xargs kill -9
```

#### 2. Virtual Environment Issues
If you encounter virtual environment problems:
```bash
# Deactivate and reactivate
deactivate
source venv/bin/activate

# Or recreate the virtual environment
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 3. Permission Errors
If you encounter permission issues:
```bash
# On macOS/Linux
chmod +x main.py

# Or ensure the data directory is writable
chmod 755 data/
chmod 644 data/tasks.json
```

#### 4. Module Import Errors
Ensure you're in the project directory and the virtual environment is active:
```bash
# Verify you're in the right directory
pwd
# Should show: /path/to/task-manager-api

# Verify virtual environment is active
which python
# Should show: /path/to/task-manager-api/venv/bin/python
```

### Getting Help

1. **Check the logs**: Look at the terminal output for error messages
2. **Verify dependencies**: Run `pip list` to see installed packages
3. **Check Python version**: Ensure you're using Python 3.11+
4. **Test API endpoints**: Use the /docs endpoint to interact with the API

## Production Deployment

For production deployment, consider:

### 1. Use Production Server
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 2. Environment Variables
Set production environment variables:
```env
DEBUG=false
HOST=0.0.0.0
PORT=8000
```

### 3. Consider Using Docker
Create a `Dockerfile` for containerized deployment.

## Next Steps

Once the setup is complete:

1. **Explore the API**: Visit http://localhost:8000/docs
2. **Read the Development Guide**: Check `DEVELOPMENT_GUIDE.md`
3. **Review the Code**: Look through the implementation files
4. **Run Tests**: Execute the test suite to verify functionality
5. **Start Building**: Begin using the API for your applications

## Support

If you encounter any issues not covered in this guide:

1. Check the terminal output for specific error messages
2. Verify all installation steps were completed correctly
3. Ensure your Python version meets the requirements
4. Check that all dependencies are properly installed