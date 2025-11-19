# Task Manager API Development Guide

This guide explains the code structure, architecture, and development standards for the Task Manager REST API.

## Project Architecture

### Overview
The Task Manager API is built using **FastAPI** with a layered architecture that separates concerns for maintainability and scalability.

### Technology Stack
- **FastAPI 0.111.0**: Modern, high-performance web framework
- **Pydantic 2.7.4**: Data validation and serialization
- **Uvicorn 0.29.0**: ASGI server for running the application
- **Python 3.11+**: Programming language with modern type hints

### Architectural Pattern
The application follows a **3-layer architecture**:

1. **Presentation Layer** (`main.py`): FastAPI routes and HTTP handling
2. **Business Logic Layer** (`crud.py`): Core business operations and data manipulation
3. **Data Layer** (`utils.py`): File storage and data persistence

## Project Structure

```
task-manager-api/
├── main.py              # FastAPI application and API routes
├── models.py            # Pydantic models for data validation
├── crud.py              # CRUD operations (Create, Read, Update, Delete)
├── utils.py             # Utility functions for file I/O and helpers
├── requirements.txt     # Python dependencies
├── .gitignore          # Git ignore patterns
├── SETUP.md            # Installation and setup guide
├── DEVELOPMENT_GUIDE.md # This file
├── README.md           # Project documentation
├── data/               # Data storage directory
│   └── tasks.json      # JSON file for task storage
└── tests/              # Test files (optional)
    ├── test_main.py    # API endpoint tests
    └── test_models.py  # Model validation tests
```

## File-by-File Breakdown

### `main.py` - Application Entry Point
**Purpose**: FastAPI application setup and API route definitions

**Key Components**:
- FastAPI app initialization
- API route decorators (`@app.get`, `@app.post`, etc.)
- Request/response handling
- Error handling middleware
- CORS configuration

**Implementation Decisions**:
- Single file for simplicity and beginner-friendliness
- Clear separation between route definitions and business logic
- Comprehensive type hints for better IDE support
- Automatic OpenAPI documentation generation

### `models.py` - Data Models
**Purpose**: Pydantic models for data validation and serialization

**Key Components**:
- `TaskBase`: Base model with common task fields
- `TaskCreate`: Model for creating new tasks
- `TaskUpdate`: Model for updating existing tasks
- `Task`: Complete task model with all fields
- `TaskResponse`: Response model with consistent API format

**Implementation Decisions**:
- Inheritance-based models to reduce code duplication
- Strict validation with field requirements and constraints
- Default values for optional fields
- Type annotations for all fields

### `crud.py` - Business Logic
**Purpose**: CRUD operations and core business logic

**Key Components**:
- `create_task()`: Create new task with validation
- `get_tasks()`: Retrieve tasks with optional filtering
- `get_task_by_id()`: Retrieve single task by ID
- `update_task()`: Update existing task
- `delete_task()`: Remove task from storage
- Helper functions for data manipulation

**Implementation Decisions**:
- Pure functions without side effects where possible
- Comprehensive error handling and validation
- Atomic file operations to prevent data corruption
- Consistent return types for all operations

### `utils.py` - Utility Functions
**Purpose**: File storage operations and helper utilities

**Key Components**:
- `FileStorage`: Class for atomic JSON file operations
- File locking mechanisms to prevent concurrent access issues
- Error handling for file system operations
- Logging utilities

**Implementation Decisions**:
- Atomic file operations to prevent data corruption
- File locking for concurrent access safety
- Comprehensive error handling for file operations
- Separation of file operations from business logic

## Coding Standards

### Python Code Style

#### 1. Type Hints
All functions must include type hints:
```python
def create_task(task: TaskCreate) -> Task:
    """Create a new task with validation."""
    pass
```

#### 2. Docstrings
Use Google-style docstrings for all functions and classes:
```python
def get_tasks(status: Optional[str] = None) -> List[Task]:
    """Retrieve all tasks with optional status filtering.

    Args:
        status: Optional filter for task status ('pending', 'in-progress', 'completed')

    Returns:
        List of tasks matching the criteria

    Raises:
        ValueError: If status filter is invalid
    """
    pass
```

#### 3. Naming Conventions
- **Variables and functions**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: Prefix with underscore (`_method_name`)

#### 4. Import Organization
```python
# Standard library imports
import json
import os
from datetime import datetime
from typing import List, Optional

# Third-party imports
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Local imports
from models import Task
from utils import FileStorage
```

### Error Handling Standards

#### 1. HTTP Exception Handling
Use FastAPI's `HTTPException` for API errors:
```python
from fastapi import HTTPException, status

# Not found
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail=f"Task with ID {task_id} not found"
)

# Validation error
raise HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="Invalid task data provided"
)
```

#### 2. Custom Exception Classes
Create custom exceptions for specific error types:
```python
class TaskNotFoundError(Exception):
    """Raised when a task is not found."""
    pass

class InvalidStatusError(Exception):
    """Raised when an invalid status is provided."""
    pass
```

#### 3. Error Logging
Log errors appropriately:
```python
import logging

logger = logging.getLogger(__name__)

try:
    result = some_operation()
except Exception as e:
    logger.error(f"Failed to create task: {e}")
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error"
    )
```

### Testing Standards

#### 1. Test Structure
Organize tests by functionality:
```python
class TestTaskCRUD:
    """Test CRUD operations for tasks."""

    def test_create_task(self):
        """Test creating a new task."""
        pass

    def test_get_task_by_id(self):
        """Test retrieving a task by ID."""
        pass
```

#### 2. Test Naming
Use descriptive test names that explain the scenario:
```python
def test_create_task_with_valid_data_returns_task_with_id():
    """Test creating a task with valid data returns task with generated ID."""
    pass

def test_get_task_by_invalid_id_returns_404():
    """Test getting a task with invalid ID returns 404 error."""
    pass
```

#### 3. Test Data Management
Use fixtures for test data:
```python
import pytest

@pytest.fixture
def sample_task():
    """Create a sample task for testing."""
    return {
        "title": "Test Task",
        "description": "This is a test task",
        "status": "pending"
    }
```

## API Design Standards

### 1. RESTful Conventions
- Use HTTP verbs appropriately: GET (read), POST (create), PUT (update), DELETE (delete)
- Use plural nouns for resource names: `/tasks` not `/task`
- Use resource identifiers in URLs: `/tasks/{task_id}`

### 2. Response Format
Consistent response format for all endpoints:
```json
{
    "success": true,
    "data": {
        "id": "12345",
        "title": "Task Title",
        "description": "Task Description",
        "status": "pending",
        "created_at": "2024-01-15T10:30:00Z"
    },
    "message": "Task created successfully"
}
```

### 3. Error Response Format
Consistent error response format:
```json
{
    "success": false,
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Invalid task data provided",
        "details": {
            "field": "title",
            "issue": "Title is required and must be at least 3 characters"
        }
    }
}
```

### 4. HTTP Status Codes
Use appropriate HTTP status codes:
- `200 OK`: Successful GET, PUT
- `201 Created`: Successful POST
- `204 No Content`: Successful DELETE
- `400 Bad Request`: Validation errors
- `404 Not Found`: Resource not found
- `422 Unprocessable Entity`: Semantic validation errors
- `500 Internal Server Error`: Server errors

## Development Workflow

### 1. Setting Up Development Environment
1. Clone the repository
2. Create and activate virtual environment
3. Install dependencies: `pip install -r requirements.txt`
4. Install development dependencies: `pip install black flake8 mypy pytest`
5. Run the application: `uvicorn main:app --reload`

### 2. Code Quality Tools

#### Black (Code Formatter)
```bash
# Format all Python files
black .

# Check formatting without making changes
black --check .
```

#### Flake8 (Linter)
```bash
# Run linting
flake8 .

# Run with specific configuration
flake8 --max-line-length=88 --extend-ignore=E203,W503 .
```

#### MyPy (Type Checker)
```bash
# Run type checking
mypy .

# Run with strict mode
mypy --strict .
```

### 3. Testing Workflow
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=.

# Run specific test file
pytest test_main.py

# Run with verbose output
pytest -v
```

### 4. Git Workflow
1. Create feature branch: `git checkout -b feature/new-endpoint`
2. Make changes and commit: `git commit -m "Add new task endpoint"`
3. Run tests: `pytest`
4. Push and create pull request

## Performance Considerations

### 1. File I/O Optimization
- Use atomic file operations to prevent corruption
- Implement file locking for concurrent access
- Consider caching frequently accessed data

### 2. Memory Management
- Use generators for large datasets
- Avoid loading entire JSON file into memory when possible
- Implement pagination for large result sets

### 3. Error Handling Performance
- Use specific exception types for better performance
- Avoid catching broad exceptions unless necessary
- Implement appropriate logging levels

## Security Considerations

### 1. Input Validation
- Validate all input data using Pydantic models
- Sanitize user input to prevent injection attacks
- Implement size limits for input data

### 2. File Security
- Secure file permissions on data files
- Validate file paths to prevent directory traversal
- Implement backup mechanisms for data loss prevention

### 3. API Security
- Implement rate limiting (in production)
- Use HTTPS for API communication
- Validate and sanitize all user inputs

## Contributing Guidelines

### 1. Code Review Process
1. All changes must be reviewed before merging
2. Ensure all tests pass
3. Update documentation as needed
4. Follow coding standards

### 2. Pull Request Requirements
- Clear description of changes
- Tests for new functionality
- Documentation updates
- Adherence to coding standards

### 3. Issue Reporting
- Use descriptive issue titles
- Provide reproduction steps
- Include error messages and logs
- Specify environment details

## Future Enhancements

### 1. Database Migration
- Replace JSON file storage with SQLite/PostgreSQL
- Implement database connection pooling
- Add database migrations

### 2. Advanced Features
- User authentication and authorization
- Task categories and tags
- Search and filtering capabilities
- Task dependencies and scheduling

### 3. Performance Improvements
- Implement caching with Redis
- Add pagination for large datasets
- Optimize database queries
- Implement background task processing

This development guide ensures consistent, maintainable, and scalable code while remaining beginner-friendly and educational.