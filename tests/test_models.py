"""
Test Pydantic models for Task Manager API.

This module tests the validation and serialization of all Pydantic models
used throughout the application.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from models import (
    TaskCreate, TaskUpdate, Task, TaskStatus,
    TaskResponse, ErrorResponse, HealthCheck
)


class TestTaskStatus:
    """Test TaskStatus enum."""

    def test_valid_statuses(self):
        """Test all valid status values."""
        assert TaskStatus.PENDING == "pending"
        assert TaskStatus.IN_PROGRESS == "in_progress"
        assert TaskStatus.COMPLETED == "completed"

    def test_status_validation(self):
        """Test status validation with different case formats."""
        # Should work with enum values
        assert TaskStatus.validate("pending") == TaskStatus.PENDING
        assert TaskStatus.validate("IN_PROGRESS") == TaskStatus.IN_PROGRESS
        assert TaskStatus.validate("completed") == TaskStatus.COMPLETED

    def test_invalid_status_raises_error(self):
        """Test that invalid status values raise validation error."""
        with pytest.raises(ValueError, match="Invalid status"):
            TaskStatus.validate("invalid_status")


class TestTaskCreate:
    """Test TaskCreate model."""

    def test_valid_task_creation(self):
        """Test creating a valid task."""
        task_data = {
            "title": "Test Task",
            "description": "This is a test task",
            "status": TaskStatus.PENDING
        }
        task = TaskCreate(**task_data)

        assert task.title == "Test Task"
        assert task.description == "This is a test task"
        assert task.status == TaskStatus.PENDING

    def test_minimal_task_creation(self):
        """Test creating a task with only required fields."""
        task = TaskCreate(title="Minimal Task")

        assert task.title == "Minimal Task"
        assert task.description is None
        assert task.status == TaskStatus.PENDING

    def test_title_too_short_raises_error(self):
        """Test that title shorter than 3 characters raises validation error."""
        with pytest.raises(ValidationError):
            TaskCreate(title="AB")

    def test_title_too_long_raises_error(self):
        """Test that title longer than 100 characters raises validation error."""
        long_title = "A" * 101
        with pytest.raises(ValidationError):
            TaskCreate(title=long_title)

    def test_description_too_long_raises_error(self):
        """Test that description longer than 500 characters raises validation error."""
        long_description = "A" * 501
        with pytest.raises(ValidationError):
            TaskCreate(title="Valid Title", description=long_description)

    def test_title_whitespace_trimming(self):
        """Test that title whitespace is trimmed."""
        task = TaskCreate(title="  Padded Title  ")
        assert task.title == "Padded Title"

    def test_empty_title_raises_error(self):
        """Test that empty title raises validation error."""
        with pytest.raises(ValidationError):
            TaskCreate(title="   ")


class TestTaskUpdate:
    """Test TaskUpdate model."""

    def test_valid_task_update(self):
        """Test updating a task with valid data."""
        update_data = {
            "title": "Updated Task",
            "description": "Updated description",
            "status": TaskStatus.IN_PROGRESS
        }
        task_update = TaskUpdate(**update_data)

        assert task_update.title == "Updated Task"
        assert task_update.description == "Updated description"
        assert task_update.status == TaskStatus.IN_PROGRESS

    def test_partial_task_update(self):
        """Test updating a task with partial data."""
        task_update = TaskUpdate(title="New Title Only")

        assert task_update.title == "New Title Only"
        assert task_update.description is None
        assert task_update.status is None

    def test_empty_task_update(self):
        """Test creating TaskUpdate with no data."""
        task_update = TaskUpdate()

        assert task_update.title is None
        assert task_update.description is None
        assert task_update.status is None


class TestTask:
    """Test complete Task model."""

    def test_complete_task_creation(self):
        """Test creating a complete task with all fields."""
        task_data = {
            "id": "12345",
            "title": "Complete Task",
            "description": "This is a complete task",
            "status": TaskStatus.COMPLETED,
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T14:45:00Z"
        }
        task = Task(**task_data)

        assert task.id == "12345"
        assert task.title == "Complete Task"
        assert task.description == "This is a complete task"
        assert task.status == TaskStatus.COMPLETED
        assert task.created_at == "2024-01-15T10:30:00Z"
        assert task.updated_at == "2024-01-15T14:45:00Z"

    def test_task_with_datetime_objects(self):
        """Test creating a task with datetime objects."""
        now = datetime.utcnow()
        task_data = {
            "id": "12346",
            "title": "Datetime Task",
            "status": TaskStatus.PENDING,
            "created_at": now,
            "updated_at": now
        }
        task = Task(**task_data)

        assert task.id == "12346"
        assert task.title == "Datetime Task"
        assert task.created_at == now
        assert task.updated_at == now


class TestTaskResponse:
    """Test TaskResponse model."""

    def test_task_response_with_data(self):
        """Test TaskResponse with single task data."""
        task = Task(
            id="12345",
            title="Test Task",
            status=TaskStatus.PENDING,
            created_at="2024-01-15T10:30:00Z",
            updated_at="2024-01-15T10:30:00Z"
        )

        response = TaskResponse(
            data=task,
            message="Task created successfully"
        )

        assert response.success is True
        assert response.data == task
        assert response.data_list is None
        assert response.message == "Task created successfully"

    def test_task_response_with_data_list(self):
        """Test TaskResponse with task list."""
        tasks = [
            Task(
                id="12345",
                title="Task 1",
                status=TaskStatus.PENDING,
                created_at="2024-01-15T10:30:00Z",
                updated_at="2024-01-15T10:30:00Z"
            ),
            Task(
                id="12346",
                title="Task 2",
                status=TaskStatus.COMPLETED,
                created_at="2024-01-15T10:35:00Z",
                updated_at="2024-01-15T10:35:00Z"
            )
        ]

        response = TaskResponse(
            data_list=tasks,
            total_count=2,
            message="Tasks retrieved successfully"
        )

        assert response.success is True
        assert response.data is None
        assert response.data_list == tasks
        assert response.total_count == 2
        assert response.message == "Tasks retrieved successfully"


class TestErrorResponse:
    """Test ErrorResponse model."""

    def test_error_response_creation(self):
        """Test creating an error response."""
        error = ErrorResponse(
            error="VALIDATION_ERROR",
            message="Invalid task data",
            details={"field": "title", "issue": "Too short"}
        )

        assert error.success is False
        assert error.error == "VALIDATION_ERROR"
        assert error.message == "Invalid task data"
        assert error.details == {"field": "title", "issue": "Too short"}

    def test_error_response_without_details(self):
        """Test creating an error response without details."""
        error = ErrorResponse(
            error="NOT_FOUND",
            message="Task not found"
        )

        assert error.success is False
        assert error.error == "NOT_FOUND"
        assert error.message == "Task not found"
        assert error.details is None


class TestHealthCheck:
    """Test HealthCheck model."""

    def test_health_check_creation(self):
        """Test creating a health check response."""
        health = HealthCheck(
            status="healthy",
            timestamp=datetime.utcnow(),
            version="1.0.0"
        )

        assert health.status == "healthy"
        assert isinstance(health.timestamp, datetime)
        assert health.version == "1.0.0"

    def test_health_check_defaults(self):
        """Test health check with default values."""
        health = HealthCheck()

        assert health.status == "healthy"
        assert isinstance(health.timestamp, datetime)
        assert health.version == "1.0.0"