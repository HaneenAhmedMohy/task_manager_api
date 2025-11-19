# Task Manager REST API

A simple, beginner-friendly REST API for managing tasks with JSON file storage, built with Python FastAPI.

![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-green.svg)
![License](https://img.shields.io/badge/license-MIT-purple.svg)

## 🚀 Features

- **RESTful API**: Full CRUD operations for task management
- **JSON File Storage**: Simple, portable data persistence
- **Automatic Documentation**: Interactive API docs at `/docs`
- **Input Validation**: Comprehensive data validation with Pydantic
- **Error Handling**: Consistent error responses with proper HTTP status codes
- **Search & Filtering**: Search tasks and filter by status
- **Pagination**: Support for large datasets
- **Type Safety**: Full type hints throughout the codebase
- **Beginner Friendly**: Clean, well-documented code

## 📋 API Endpoints

### Task Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/tasks` | Create a new task |
| `GET` | `/tasks` | List all tasks with optional filtering |
| `GET` | `/tasks/{task_id}` | Get a specific task by ID |
| `PUT` | `/tasks/{task_id}` | Update an existing task |
| `DELETE` | `/tasks/{task_id}` | Delete a task |
| `GET` | `/tasks/search` | Search tasks by title or description |

### Utility Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/stats` | Task statistics |
| `GET` | `/tasks/status/counts` | Task counts by status |

## 🛠️ Quick Start

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd task-manager-api
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv

   # On macOS/Linux
   source venv/bin/activate

   # On Windows
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   uvicorn main:app --reload
   ```

5. **Access the API**
   - API Documentation: http://localhost:8000/docs
   - Alternative Docs: http://localhost:8000/redoc
   - Health Check: http://localhost:8000/

## 📖 Usage Examples

### Create a Task

```bash
curl -X POST "http://localhost:8000/tasks" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Complete project documentation",
       "description": "Write comprehensive documentation for the task manager API",
       "status": "pending"
     }'
```

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "1705123456789",
    "title": "Complete project documentation",
    "description": "Write comprehensive documentation for the task manager API",
    "status": "pending",
    "created_at": "2024-01-13T10:30:00Z",
    "updated_at": "2024-01-13T10:30:00Z"
  },
  "message": "Task created successfully"
}
```

### Get All Tasks

```bash
curl "http://localhost:8000/tasks"
```

**Response:**
```json
{
  "success": true,
  "data_list": [
    {
      "id": "1705123456789",
      "title": "Complete project documentation",
      "description": "Write comprehensive documentation for the task manager API",
      "status": "pending",
      "created_at": "2024-01-13T10:30:00Z",
      "updated_at": "2024-01-13T10:30:00Z"
    }
  ],
  "total_count": 1,
  "message": "Retrieved 1 tasks successfully"
}
```

### Filter Tasks by Status

```bash
curl "http://localhost:8000/tasks?status=pending"
```

### Update a Task

```bash
curl -X PUT "http://localhost:8000/tasks/1705123456789" \
     -H "Content-Type: application/json" \
     -d '{
       "status": "in_progress",
       "description": "Updated: Working on API documentation"
     }'
```

### Search Tasks

```bash
curl "http://localhost:8000/tasks/search?q=documentation&limit=10"
```

### Delete a Task

```bash
curl -X DELETE "http://localhost:8000/tasks/1705123456789"
```

## 🏗️ Project Structure

```
task-manager-api/
├── main.py              # FastAPI application and routes
├── models.py            # Pydantic models for validation
├── crud.py              # Business logic and CRUD operations
├── utils.py             # File storage utilities
├── requirements.txt     # Python dependencies
├── .gitignore          # Git ignore patterns
├── SETUP.md            # Detailed setup instructions
├── DEVELOPMENT_GUIDE.md # Development guidelines
├── README.md           # This file
├── data/               # Data storage directory
│   └── tasks.json      # JSON file for task storage
└── tests/              # Test files
    ├── __init__.py
    ├── test_models.py  # Model validation tests
    └── test_api.py     # API endpoint tests
```

## 🧪 Testing

Run the test suite:

```bash
# Install test dependencies first
pip install pytest httpx

# Run all tests
pytest

# Run tests with verbose output
pytest -v

# Run tests with coverage
pytest --cov=.
```

The test suite covers:
- Model validation
- API endpoints
- Error handling
- Edge cases

## 🔧 Configuration

Environment variables:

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

## 📊 API Documentation

Once the server is running, you can access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

The documentation includes:
- Interactive API testing
- Request/response examples
- Parameter validation rules
- Error response formats

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Run tests: `pytest`
5. Commit your changes: `git commit -m 'Add amazing feature'`
6. Push to the branch: `git push origin feature/amazing-feature`
7. Open a Pull Request

### Development Guidelines

- Follow the coding standards in [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md)
- Write tests for new functionality
- Update documentation as needed
- Ensure all tests pass before submitting

## 🐛 Troubleshooting

### Common Issues

1. **Port already in use**
   ```bash
   # Use a different port
   uvicorn main:app --port 8001
   ```

2. **Import errors**
   ```bash
   # Ensure virtual environment is activated
   source venv/bin/activate  # macOS/Linux
   venv\Scripts\activate     # Windows
   ```

3. **Permission errors**
   ```bash
   # Check data directory permissions
   chmod 755 data/
   chmod 644 data/tasks.json
   ```

4. **Module not found**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   ```

## 🚀 Deployment

### Development

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Production

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Using Docker (Optional)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Build and run
docker build -t task-manager-api .
docker run -p 8000:8000 task-manager-api
```

## 📈 Performance Considerations

- **File I/O**: Atomic operations prevent data corruption
- **Memory Usage**: Efficient JSON handling
- **Concurrency**: File locking for safe concurrent access
- **Scalability**: Easy migration to database storage

## 🔒 Security Notes

- Input validation on all endpoints
- File path validation
- Error message sanitization
- CORS configuration for frontend integration

## 🎯 Future Enhancements

- **Database Integration**: PostgreSQL/SQLite support
- **User Authentication**: JWT-based auth system
- **Task Categories**: Organize tasks by category
- **Task Dependencies**: Define task relationships
- **Notifications**: Email/webhook notifications
- **Web Dashboard**: Frontend interface
- **API Rate Limiting**: Prevent abuse
- **Caching**: Redis integration for performance

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **FastAPI** - Modern, fast web framework for building APIs
- **Pydantic** - Data validation using Python type annotations
- **Uvicorn** - ASGI server implementation

## 📞 Support

For support and questions:

1. Check the [API Documentation](http://localhost:8000/docs)
2. Review [SETUP.md](SETUP.md) for installation issues
3. Consult [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md) for development questions
4. Create an issue in the repository

---

**Built with ❤️ for the Python community**