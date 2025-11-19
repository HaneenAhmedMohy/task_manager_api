# Testing Strategy for Task Manager API

This document outlines the comprehensive testing approach for the Task Manager API, including unit tests, integration tests, testing tools, and best practices.

## 📋 Table of Contents

1. [Testing Philosophy](#testing-philosophy)
2. [Testing Pyramid](#testing-pyramid)
3. [Test Categories](#test-categories)
4. [Testing Tools and Framework](#testing-tools-and-framework)
5. [Unit Testing Strategy](#unit-testing-strategy)
6. [Integration Testing Strategy](#integration-testing-strategy)
7. [Test Data Management](#test-data-management)
8. [Mock Strategy](#mock-strategy)
9. [Test Coverage Goals](#test-coverage-goals)
10. [Continuous Integration](#continuous-integration)
11. [Performance Testing](#performance-testing)
12. [Test Maintenance](#test-maintenance)

## 🎯 Testing Philosophy

### Core Principles

1. **Test Early, Test Often**: Write tests alongside code development
2. **Comprehensive Coverage**: Test all critical paths and edge cases
3. **Fast Feedback**: Keep unit tests fast and reliable
4. **Clear Intent**: Tests should be self-documenting
5. **Isolation**: Tests should not depend on each other
6. **Realistic Scenarios**: Test actual use cases, not just theoretical ones

### Testing Goals

- **Reliability**: Ensure the API works correctly under various conditions
- **Maintainability**: Make code changes safer with automated tests
- **Documentation**: Tests serve as living documentation
- **Regression Prevention**: Catch breaking changes early
- **Quality Assurance**: Maintain high code quality standards

## 🏗️ Testing Pyramid

```
    /\
   /  \     E2E Tests (5%)
  /____\    Integration Tests (25%)
 /______\   Unit Tests (70%)
```

### Layer Breakdown

#### **Unit Tests (70%)**
- **Scope**: Individual functions, methods, and classes
- **Speed**: Very fast (milliseconds)
- **Isolation**: Test one thing at a time
- **Dependencies**: Mocked or stubbed
- **Examples**: Model validation, utility functions, business logic

#### **Integration Tests (25%)**
- **Scope**: Multiple components working together
- **Speed**: Moderate (seconds)
- **Dependencies**: Real dependencies where appropriate
- **Examples**: API endpoints, database operations, file I/O

#### **End-to-End Tests (5%)**
- **Scope**: Complete user workflows
- **Speed**: Slow (tens of seconds)
- **Environment**: Production-like setup
- **Examples**: Complete API workflows, frontend integration

## 📊 Test Categories

### 1. Model Tests
- Pydantic model validation
- Custom validator logic
- Serialization/deserialization
- Edge cases and error conditions

### 2. Service/CRUD Tests
- Business logic validation
- Data transformation
- Error handling
- Edge case scenarios

### 3. Storage/Utility Tests
- File I/O operations
- Atomic operations
- Error recovery
- Data integrity

### 4. API Endpoint Tests
- Request/response validation
- HTTP status codes
- Error handling
- Integration between layers

### 5. Integration Tests
- End-to-end workflows
- Database/file storage integration
- Middleware functionality
- Cross-component interactions

## 🛠️ Testing Tools and Framework

### Core Testing Stack

```python
# requirements-test.txt
pytest==8.2.2                # Testing framework
pytest-asyncio==0.21.1       # Async test support
pytest-cov==5.0.0           # Coverage reporting
httpx==0.27.0                # Async HTTP client for testing
aiofiles==23.2.1             # Async file operations
pytest-mock==3.14.0         # Mocking support
factory-boy==3.3.0          # Test data factories
freezegun==1.5.1            # Time mocking
```

### Tool Configuration

#### **pytest.ini**
```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    --strict-markers
    --strict-config
    --verbose
    --cov=.
    --cov-report=term-missing
    --cov-report=html:htmlcov
    --cov-fail-under=80
    --tb=short
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Slow running tests
    external: Tests that require external dependencies
asyncio_mode = auto
```

#### **pyproject.toml** (Modern Alternative)
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = [
    "--strict-markers",
    "--strict-config",
    "--verbose",
    "--cov=.",
    "--cov-report=term-missing",
    "--cov-report=html:htmlcov",
    "--cov-fail-under=80",
    "--tb=short"
]
markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "slow: Slow running tests",
    "external: Tests that require external dependencies"
]
asyncio_mode = "auto"
```

## 🧪 Unit Testing Strategy

### Test Structure

```python
class TestClassName:
    """Test suite for ClassName."""

    @pytest.fixture
    def setup_data(self):
        """Fixture providing test data."""
        return {...}

    @pytest.mark.unit
    def test_method_success_case(self, setup_data):
        """Test method with valid input."""
        # Arrange
        # Act
        # Assert

    @pytest.mark.unit
    def test_method_edge_case(self):
        """Test method with edge case input."""
        # Test boundary conditions

    @pytest.mark.unit
    def test_method_error_case(self):
        """Test method with invalid input."""
        # Test error conditions
```

### Unit Test Examples

#### **Model Validation Tests**
```python
class TestTaskCreate:
    """Test TaskCreate model validation."""

    def test_valid_task_creation(self):
        """Test creating a task with valid data."""
        task_data = {
            "title": "Valid Task Title",
            "description": "Valid description",
            "status": "pending"
        }
        task = TaskCreate(**task_data)
        assert task.title == "Valid Task Title"
        assert task.description == "Valid description"
        assert task.status == TaskStatus.PENDING

    @pytest.mark.parametrize("invalid_title", [
        "",           # Empty string
        "AB",         # Too short
        "A" * 101,    # Too long
        "   ",        # Only whitespace
    ])
    def test_invalid_title_rejection(self, invalid_title):
        """Test that invalid titles are rejected."""
        with pytest.raises(ValidationError):
            TaskCreate(title=invalid_title)

    def test_title_whitespace_trimming(self):
        """Test that title whitespace is trimmed."""
        task = TaskCreate(title="  Padded Title  ")
        assert task.title == "Padded Title"
```

#### **Service Logic Tests**
```python
class TestTaskCRUD:
    """Test TaskCRUD business logic."""

    @pytest.fixture
    def mock_storage(self):
        """Mock storage dependency."""
        storage = Mock(spec=AtomicFileStorage)
        storage.add_item = AsyncMock(return_value={
            "id": "12345",
            "title": "Test Task",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        })
        return storage

    @pytest.fixture
    def task_crud(self, mock_storage):
        """TaskCRUD instance with mocked storage."""
        return TaskCRUD(mock_storage)

    @pytest.mark.unit
    async def test_create_task_success(self, task_crud, mock_storage):
        """Test successful task creation."""
        # Arrange
        task_data = TaskCreate(title="Test Task")

        # Act
        result = await task_crud.create_task(task_data)

        # Assert
        assert isinstance(result, Task)
        assert result.title == "Test Task"
        assert result.status == TaskStatus.PENDING
        mock_storage.add_item.assert_called_once()

    @pytest.mark.unit
    async def test_create_task_storage_error(self, task_crud, mock_storage):
        """Test task creation when storage fails."""
        # Arrange
        task_data = TaskCreate(title="Test Task")
        mock_storage.add_item.side_effect = Exception("Storage error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.create_task(task_data)

        assert exc_info.value.status_code == 500
```

#### **Utility Function Tests**
```python
class TestAtomicFileStorage:
    """Test AtomicFileStorage utility functions."""

    @pytest.fixture
    def temp_data_dir(self, tmp_path):
        """Temporary data directory for testing."""
        return tmp_path / "test_data"

    @pytest.fixture
    def storage(self, temp_data_dir):
        """Storage instance with temporary directory."""
        return AtomicFileStorage(data_dir=str(temp_data_dir), filename="test_tasks.json")

    @pytest.mark.unit
    async def test_add_item_generates_unique_id(self, storage):
        """Test that add_item generates unique IDs."""
        # Arrange
        item_data = {"title": "Test Task"}

        # Act
        item1 = await storage.add_item(item_data.copy())
        item2 = await storage.add_item(item_data.copy())

        # Assert
        assert item1["id"] != item2["id"]
        assert "id" in item1
        assert "id" in item2
        assert "created_at" in item1
        assert "created_at" in item2

    @pytest.mark.unit
    async def test_file_locking_concurrent_access(self, storage):
        """Test that file locking prevents concurrent access."""
        # This would require more complex setup with asyncio
        # For demonstration purposes
        pass
```

## 🌐 Integration Testing Strategy

### API Endpoint Testing

#### **Test Client Setup**
```python
import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

@pytest.fixture
def client():
    """Synchronous test client."""
    return TestClient(app)

@pytest.fixture
async def async_client():
    """Asynchronous test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

@pytest.fixture
def temp_data_dir(tmp_path):
    """Temporary data directory for integration tests."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir()
    return str(data_dir)

@pytest.fixture
def client_with_temp_data(temp_data_dir):
    """Test client with temporary data directory."""
    original_data_dir = os.environ.get('DATA_DIR')
    os.environ['DATA_DIR'] = temp_data_dir

    client = TestClient(app)

    yield client

    # Cleanup
    if original_data_dir:
        os.environ['DATA_DIR'] = original_data_dir
    else:
        os.environ.pop('DATA_DIR', None)
```

#### **Endpoint Integration Tests**
```python
@pytest.mark.integration
class TestTaskAPIEndpoints:
    """Test task API endpoints integration."""

    @pytest.mark.unit
    def test_create_task_endpoint_success(self, client_with_temp_data):
        """Test successful task creation via API."""
        # Arrange
        task_data = {
            "title": "API Test Task",
            "description": "Created via API",
            "status": "pending"
        }

        # Act
        response = client_with_temp_data.post("/tasks", json=task_data)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["title"] == "API Test Task"
        assert "id" in data["data"]
        assert "created_at" in data["data"]

    @pytest.mark.integration
    def test_create_task_endpoint_validation_error(self, client_with_temp_data):
        """Test task creation with invalid data."""
        # Arrange
        invalid_data = {
            "title": "AB",  # Too short
            "status": "invalid_status"
        }

        # Act
        response = client_with_temp_data.post("/tasks", json=invalid_data)

        # Assert
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data
        assert any("min_length" in str(detail) for detail in data["detail"])

    @pytest.mark.integration
    def test_complete_task_workflow(self, client_with_temp_data):
        """Test complete task lifecycle: create -> read -> update -> delete."""
        # Create task
        create_data = {"title": "Workflow Test Task"}
        create_response = client_with_temp_data.post("/tasks", json=create_data)
        assert create_response.status_code == 200

        task_id = create_response.json()["data"]["id"]

        # Read task
        get_response = client_with_temp_data.get(f"/tasks/{task_id}")
        assert get_response.status_code == 200
        assert get_response.json()["data"]["title"] == "Workflow Test Task"

        # Update task
        update_data = {"status": "completed"}
        update_response = client_with_temp_data.put(f"/tasks/{task_id}", json=update_data)
        assert update_response.status_code == 200
        assert update_response.json()["data"]["status"] == "completed"

        # Delete task
        delete_response = client_with_temp_data.delete(f"/tasks/{task_id}")
        assert delete_response.status_code == 200

        # Verify deletion
        get_after_delete = client_with_temp_data.get(f"/tasks/{task_id}")
        assert get_after_delete.status_code == 404
```

### Database/Storage Integration Tests

```python
@pytest.mark.integration
class TestStorageIntegration:
    """Test storage layer integration."""

    @pytest.mark.slow
    async def test_concurrent_file_access(self, tmp_path):
        """Test storage behavior under concurrent access."""
        import asyncio
        from utils import AtomicFileStorage

        # Setup
        storage = AtomicFileStorage(data_dir=str(tmp_path), filename="concurrent_test.json")

        async def create_tasks(task_ids):
            """Create multiple tasks concurrently."""
            tasks = []
            for i in task_ids:
                item_data = {"title": f"Task {i}", "status": "pending"}
                task = await storage.add_item(item_data)
                tasks.append(task)
            return tasks

        # Act
        task_sets = await asyncio.gather(
            create_tasks([1, 2, 3]),
            create_tasks([4, 5, 6]),
            create_tasks([7, 8, 9])
        )

        # Assert
        all_tasks = [task for task_set in task_sets for task in task_set]
        assert len(all_tasks) == 9
        assert len(set(task["id"] for task in all_tasks)) == 9  # All unique IDs

        # Verify file integrity
        file_data = await storage.read_all()
        assert len(file_data) == 9
```

## 📊 Test Data Management

### Test Factories

```python
import factory
from factory.alchemy import SQLAlchemyFactory
from models import TaskCreate, TaskStatus

class TaskCreateFactory(factory.Factory):
    """Factory for creating TaskCreate instances."""

    class Meta:
        model = TaskCreate

    title = factory.Faker("sentence", nb_words=4)
    description = factory.Faker("paragraph", nb_sentences=2)
    status = factory.Iterator([
        TaskStatus.PENDING,
        TaskStatus.IN_PROGRESS,
        TaskStatus.COMPLETED
    ])

class TaskFactory(factory.Factory):
    """Factory for creating complete Task instances."""

    class Meta:
        model = Task

    id = factory.Sequence(lambda n: str(1000 + n))
    title = factory.Faker("sentence", nb_words=4)
    description = factory.Faker("paragraph", nb_sentences=2)
    status = factory.Iterator([TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED])
    created_at = factory.Faker("date_time_this_year")
    updated_at = factory.Faker("date_time_this_year")
```

### Test Data Fixtures

```python
@pytest.fixture
def sample_tasks():
    """Sample tasks for testing."""
    return [
        {
            "id": "1001",
            "title": "First Task",
            "description": "First task description",
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        },
        {
            "id": "1002",
            "title": "Second Task",
            "description": "Second task description",
            "status": "in_progress",
            "created_at": "2024-01-15T11:00:00Z",
            "updated_at": "2024-01-15T11:30:00Z"
        },
        {
            "id": "1003",
            "title": "Third Task",
            "description": "Third task description",
            "status": "completed",
            "created_at": "2024-01-15T12:00:00Z",
            "updated_at": "2024-01-15T13:00:00Z"
        }
    ]

@pytest.fixture
async def populated_storage(temp_data_dir, sample_tasks):
    """Storage instance populated with sample data."""
    storage = AtomicFileStorage(data_dir=temp_data_dir, filename="populated_tasks.json")

    # Write initial data
    await storage.write_all(sample_tasks)

    return storage
```

## 🎭 Mock Strategy

### When to Mock

#### **Mock When:**
- External dependencies (databases, APIs)
- Slow operations (file I/O, network calls)
- Unpredictable behavior (random data, time)
- Testing error conditions
- Isolating units under test

#### **Don't Mock When:**
- Testing integration between components
- The dependency is fast and reliable
- The dependency behavior is critical to test
- Testing configuration and setup

### Mocking Examples

#### **Mocking Storage in Unit Tests**
```python
from unittest.mock import AsyncMock, Mock, patch

@pytest.mark.unit
class TestTaskCRUDWithMocks:
    """Test TaskCRUD with mocked dependencies."""

    @pytest.fixture
    def mock_storage(self):
        """Mock storage with predefined behavior."""
        storage = Mock(spec=AtomicFileStorage)

        # Configure async methods
        storage.add_item = AsyncMock(return_value={
            "id": "mock-id-123",
            "title": "Mock Task",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        })

        storage.find_item = AsyncMock(return_value=None)
        storage.update_item = AsyncMock(return_value=None)
        storage.delete_item = AsyncMock(return_value=True)
        storage.read_all = AsyncMock(return_value=[])

        return storage

    async def test_create_task_with_mock(self, mock_storage):
        """Test task creation with mocked storage."""
        # Arrange
        crud = TaskCRUD(mock_storage)
        task_data = TaskCreate(title="Test Task")

        # Act
        result = await crud.create_task(task_data)

        # Assert
        assert result.title == "Test Task"
        mock_storage.add_item.assert_called_once()
```

#### **Mocking Time for Testing**
```python
from freezegun import freeze_time

@pytest.mark.unit
def test_timestamp_generation():
    """Test that timestamps are generated correctly."""
    with freeze_time("2024-01-15 10:30:00"):
        # Test code that generates timestamps
        task_data = {
            "title": "Test",
            "created_at": datetime.utcnow().isoformat() + "Z"
        }

        assert task_data["created_at"] == "2024-01-15T10:30:00Z"
```

## 📈 Test Coverage Goals

### Coverage Targets

| Component | Target Coverage | Rationale |
|-----------|----------------|-----------|
| Models | 95% | Critical validation logic |
| Services/CRUD | 90% | Business logic importance |
| Utilities | 85% | Helper functions |
| API Routes | 80% | Integration complexity |
| Overall | 85% | Balanced approach |

### Coverage Commands

```bash
# Run tests with coverage
pytest --cov=. --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=. --cov-report=html

# Check coverage thresholds
pytest --cov=. --cov-fail-under=80

# Coverage by component
pytest --cov=models --cov-report=term-missing
pytest --cov=crud --cov-report=term-missing
pytest --cov=utils --cov-report=term-missing
```

### Coverage Exclusions

```python
# .coveragerc
[run]
omit =
    tests/*
    venv/*
    __pycache__/*
    */migrations/*
    setup.py

[report]
exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
    raise NotImplementedError
    if __name__ == .__main__.:
```

## 🔄 Continuous Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.11, 3.12]

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install -r requirements-test.txt

    - name: Lint with flake8
      run: |
        flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
        flake8 . --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics

    - name: Type check with mypy
      run: mypy .

    - name: Run tests with pytest
      run: |
        pytest --cov=. --cov-report=xml

    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

### Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files

  - repo: https://github.com/psf/black
    rev: 23.7.0
    hooks:
      - id: black

  - repo: https://github.com/pycqa/flake8
    rev: 6.0.0
    hooks:
      - id: flake8

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.5.1
    hooks:
      - id: mypy
```

## ⚡ Performance Testing

### Load Testing with Locust

```python
# tests/performance/locustfile.py
from locust import HttpUser, task, between

class TaskAPILoadTest(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Setup before tests start."""
        pass

    @task(3)
    def create_task(self):
        """Test task creation endpoint."""
        task_data = {
            "title": f"Load Test Task {self.environment.parsed_options.num_users}",
            "description": "Created during load testing",
            "status": "pending"
        }
        self.client.post("/tasks", json=task_data)

    @task(2)
    def get_tasks(self):
        """Test task listing endpoint."""
        self.client.get("/tasks")

    @task(1)
    def get_task_stats(self):
        """Test statistics endpoint."""
        self.client.get("/stats")

    @task(1)
    def search_tasks(self):
        """Test search endpoint."""
        self.client.get("/tasks/search?q=Load%20Test&limit=10")
```

### Performance Benchmark Tests

```python
@pytest.mark.slow
@pytest.mark.performance
class TestPerformanceBenchmarks:
    """Performance benchmark tests."""

    @pytest.mark.parametrize("task_count", [10, 100, 1000])
    def test_task_creation_performance(self, client_with_temp_data, task_count, benchmark):
        """Benchmark task creation performance."""
        task_data = {"title": "Benchmark Task"}

        def create_multiple_tasks():
            for _ in range(task_count):
                client_with_temp_data.post("/tasks", json=task_data)

        # Benchmark the operation
        result = benchmark(create_multiple_tasks)

        # Assert performance expectations
        # These values would depend on your requirements
        assert result < 10.0  # Should complete within 10 seconds

    def test_large_dataset_search_performance(self, client_with_temp_data, benchmark):
        """Benchmark search performance with large dataset."""
        # Create large dataset first
        for i in range(1000):
            task_data = {"title": f"Task {i} with unique content"}
            client_with_temp_data.post("/tasks", json=task_data)

        def search_operation():
            return client_with_temp_data.get("/tasks/search?q=unique&limit=50")

        result = benchmark(search_operation)
        assert result.status_code == 200
        assert len(result.json()["data_list"]) <= 50
```

## 🔧 Test Maintenance

### Best Practices

#### **1. Test Organization**
```python
# Organize tests by feature
tests/
├── unit/
│   ├── test_models.py
│   ├── test_crud.py
│   └── test_utils.py
├── integration/
│   ├── test_api.py
│   └── test_storage.py
├── performance/
│   ├── test_benchmarks.py
│   └── locustfile.py
└── conftest.py
```

#### **2. Test Naming Conventions**
```python
# Clear, descriptive test names
def test_create_task_with_valid_data_returns_task_with_id():
    """Tests that creating a task with valid data returns a task with generated ID."""
    pass

def test_create_task_with_short_title_raises_validation_error():
    """Tests that creating a task with title shorter than 3 chars raises validation error."""
    pass
```

#### **3. Test Documentation**
```python
class TestTaskCRUD:
    """
    Test suite for TaskCRUD business logic.

    These tests verify the CRUD operations work correctly, including:
    - Data validation and transformation
    - Error handling for edge cases
    - Integration with storage layer
    - Business rule enforcement
    """
```

#### **4. Test Data Management**
```python
# Use fixtures for test data setup
@pytest.fixture
def sample_task_data():
    """Reusable sample task data for testing."""
    return {
        "title": "Sample Task",
        "description": "Sample description",
        "status": "pending"
    }

# Clean up after tests
@pytest.fixture(autouse=True)
def cleanup_test_data():
    """Automatically clean up test data after each test."""
    yield  # Test runs here
    # Cleanup code here
```

### Test Review Checklist

When writing or reviewing tests, ensure:

- [ ] Test has a clear, descriptive name
- [ ] Test follows AAA pattern (Arrange, Act, Assert)
- [ ] Test is isolated and doesn't depend on other tests
- [ ] Test covers both success and failure cases
- [ ] Test has appropriate assertions
- [ ] Test uses fixtures appropriately
- [ ] Test is marked with correct pytest markers
- [ ] Test doesn't have hardcoded delays or sleeps
- [ ] Test cleans up after itself
- [ ] Test documentation explains what and why

---

**This comprehensive testing strategy ensures high code quality, reliability, and maintainability while providing clear guidelines for developers to write effective tests.** 🚀