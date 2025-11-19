"""
Test API endpoints for Task Manager API.

This module tests all API endpoints using the TestClient from FastAPI.
It covers success cases, error cases, and edge cases.
"""

import pytest
import tempfile
import shutil
import os
from pathlib import Path
from httpx import AsyncClient

from fastapi.testclient import TestClient
from main import app

# Test data fixtures
@pytest.fixture
def sample_task_data():
    """Sample task data for testing."""
    return {
        "title": "Test Task",
        "description": "This is a test task",
        "status": "pending"
    }


@pytest.fixture
def sample_task_update():
    """Sample task update data for testing."""
    return {
        "title": "Updated Task Title",
        "description": "Updated description",
        "status": "completed"
    }


@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory for testing."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def client_with_temp_data(temp_data_dir):
    """Create a test client with temporary data directory."""
    # Override environment variable for tests
    original_data_dir = os.environ.get('DATA_DIR')
    os.environ['DATA_DIR'] = temp_data_dir

    client = TestClient(app)

    yield client

    # Restore original environment variable
    if original_data_dir:
        os.environ['DATA_DIR'] = original_data_dir
    else:
        os.environ.pop('DATA_DIR', None)


class TestHealthCheck:
    """Test health check and system endpoints."""

    def test_health_check(self, client_with_temp_data):
        """Test the health check endpoint."""
        response = client_with_temp_data.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "1.0.0"

    def test_stats_endpoint(self, client_with_temp_data, sample_task_data):
        """Test the statistics endpoint."""
        # Create a task first
        client_with_temp_data.post("/tasks", json=sample_task_data)

        response = client_with_temp_data.get("/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "total_tasks" in data["data"]
        assert "by_status" in data["data"]


class TestTaskCreation:
    """Test task creation endpoints."""

    def test_create_task_success(self, client_with_temp_data, sample_task_data):
        """Test successful task creation."""
        response = client_with_temp_data.post("/tasks", json=sample_task_data)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["title"] == sample_task_data["title"]
        assert data["data"]["description"] == sample_task_data["description"]
        assert data["data"]["status"] == sample_task_data["status"]
        assert "id" in data["data"]
        assert "created_at" in data["data"]
        assert "updated_at" in data["data"]

    def test_create_task_minimal_data(self, client_with_temp_data):
        """Test creating a task with minimal data."""
        minimal_data = {"title": "Minimal Task"}

        response = client_with_temp_data.post("/tasks", json=minimal_data)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "Minimal Task"
        assert data["data"]["description"] is None
        assert data["data"]["status"] == "pending"

    def test_create_task_invalid_title_too_short(self, client_with_temp_data):
        """Test creating a task with title too short."""
        invalid_data = {"title": "AB"}

        response = client_with_temp_data.post("/tasks", json=invalid_data)

        assert response.status_code == 422  # Validation error

    def test_create_task_missing_title(self, client_with_temp_data):
        """Test creating a task without title."""
        invalid_data = {"description": "Task without title"}

        response = client_with_temp_data.post("/tasks", json=invalid_data)

        assert response.status_code == 422  # Validation error

    def test_create_task_invalid_status(self, client_with_temp_data):
        """Test creating a task with invalid status."""
        invalid_data = {
            "title": "Valid Title",
            "status": "invalid_status"
        }

        response = client_with_temp_data.post("/tasks", json=invalid_data)

        assert response.status_code == 422  # Validation error


class TestTaskRetrieval:
    """Test task retrieval endpoints."""

    def test_get_tasks_empty(self, client_with_temp_data):
        """Test getting tasks when none exist."""
        response = client_with_temp_data.get("/tasks")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data_list"] == []
        assert data["total_count"] == 0

    def test_get_tasks_with_data(self, client_with_temp_data, sample_task_data):
        """Test getting tasks when some exist."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Get all tasks
        response = client_with_temp_data.get("/tasks")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 1
        assert data["total_count"] == 1
        assert data["data_list"][0]["id"] == task_id

    def test_get_task_by_id_success(self, client_with_temp_data, sample_task_data):
        """Test getting a specific task by ID."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Get specific task
        response = client_with_temp_data.get(f"/tasks/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == task_id
        assert data["data"]["title"] == sample_task_data["title"]

    def test_get_task_by_id_not_found(self, client_with_temp_data):
        """Test getting a task that doesn't exist."""
        response = client_with_temp_data.get("/tasks/nonexistent_id")

        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    def test_get_tasks_with_status_filter(self, client_with_temp_data, sample_task_data):
        """Test filtering tasks by status."""
        # Create tasks with different statuses
        pending_data = sample_task_data.copy()
        pending_data["status"] = "pending"

        completed_data = sample_task_data.copy()
        completed_data["title"] = "Completed Task"
        completed_data["status"] = "completed"

        client_with_temp_data.post("/tasks", json=pending_data)
        client_with_temp_data.post("/tasks", json=completed_data)

        # Get only pending tasks
        response = client_with_temp_data.get("/tasks?status=pending")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert all(task["status"] == "pending" for task in data["data_list"])

    def test_get_tasks_with_pagination(self, client_with_temp_data):
        """Test getting tasks with pagination."""
        # Create multiple tasks
        for i in range(5):
            task_data = {"title": f"Task {i}"}
            client_with_temp_data.post("/tasks", json=task_data)

        # Get tasks with limit and offset
        response = client_with_temp_data.get("/tasks?limit=2&offset=1")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 2

    def test_search_tasks(self, client_with_temp_data, sample_task_data):
        """Test searching tasks."""
        # Create a task first
        client_with_temp_data.post("/tasks", json=sample_task_data)

        # Search for the task
        response = client_with_temp_data.get("/tasks/search?q=Test")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) > 0
        assert any("Test" in task["title"] for task in data["data_list"])

    def test_search_tasks_empty_query(self, client_with_temp_data):
        """Test searching with empty query."""
        response = client_with_temp_data.get("/tasks/search?q=")

        assert response.status_code == 400  # Bad request


class TestTaskUpdate:
    """Test task update endpoints."""

    def test_update_task_success(self, client_with_temp_data, sample_task_data, sample_task_update):
        """Test successful task update."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Update the task
        response = client_with_temp_data.put(f"/tasks/{task_id}", json=sample_task_update)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == sample_task_update["title"]
        assert data["data"]["description"] == sample_task_update["description"]
        assert data["data"]["status"] == sample_task_update["status"]

    def test_update_task_partial(self, client_with_temp_data, sample_task_data):
        """Test updating a task with partial data."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Update only the title
        partial_update = {"title": "Updated Title Only"}
        response = client_with_temp_data.put(f"/tasks/{task_id}", json=partial_update)

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "Updated Title Only"
        # Other fields should remain unchanged
        assert data["data"]["description"] == sample_task_data["description"]

    def test_update_task_not_found(self, client_with_temp_data, sample_task_update):
        """Test updating a task that doesn't exist."""
        response = client_with_temp_data.put("/tasks/nonexistent_id", json=sample_task_update)

        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    def test_update_task_invalid_data(self, client_with_temp_data, sample_task_data):
        """Test updating a task with invalid data."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Try to update with invalid title
        invalid_update = {"title": "AB"}
        response = client_with_temp_data.put(f"/tasks/{task_id}", json=invalid_update)

        assert response.status_code == 422  # Validation error


class TestTaskDeletion:
    """Test task deletion endpoints."""

    def test_delete_task_success(self, client_with_temp_data, sample_task_data):
        """Test successful task deletion."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Delete the task
        response = client_with_temp_data.delete(f"/tasks/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert task_id in data["message"]

    def test_delete_task_not_found(self, client_with_temp_data):
        """Test deleting a task that doesn't exist."""
        response = client_with_temp_data.delete("/tasks/nonexistent_id")

        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    def test_delete_task_then_get(self, client_with_temp_data, sample_task_data):
        """Test that deleted tasks cannot be retrieved."""
        # Create a task first
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        task_id = create_response.json()["data"]["id"]

        # Delete the task
        client_with_temp_data.delete(f"/tasks/{task_id}")

        # Try to get the deleted task
        response = client_with_temp_data.get(f"/tasks/{task_id}")

        assert response.status_code == 404


class TestStatusCounts:
    """Test status counts endpoint."""

    def test_get_status_counts(self, client_with_temp_data, sample_task_data):
        """Test getting task counts by status."""
        # Create tasks with different statuses
        pending_data = sample_task_data.copy()
        pending_data["status"] = "pending"

        completed_data = sample_task_data.copy()
        completed_data["title"] = "Completed Task"
        completed_data["status"] = "completed"

        client_with_temp_data.post("/tasks", json=pending_data)
        client_with_temp_data.post("/tasks", json=completed_data)

        # Get status counts
        response = client_with_temp_data.get("/tasks/status/counts")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        counts = data["data"]
        assert counts["pending"] == 1
        assert counts["completed"] == 1
        assert counts["in_progress"] == 0
        assert counts["total"] == 2


class TestErrorHandling:
    """Test error handling across endpoints."""

    def test_invalid_json(self, client_with_temp_data):
        """Test handling of invalid JSON."""
        response = client_with_temp_data.post(
            "/tasks",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_empty_request_body(self, client_with_temp_data):
        """Test handling of empty request body."""
        response = client_with_temp_data.post("/tasks", json={})

        assert response.status_code == 422

    def test_invalid_task_id_format(self, client_with_temp_data):
        """Test handling of invalid task ID format."""
        response = client_with_temp_data.get("/tasks/")

        assert response.status_code == 404  # Not found


# Integration test example
class TestTaskWorkflow:
    """Test complete task management workflow."""

    def test_complete_task_lifecycle(self, client_with_temp_data):
        """Test creating, updating, and deleting a task."""
        # Create task
        task_data = {
            "title": "Lifecycle Task",
            "description": "Testing complete lifecycle"
        }

        create_response = client_with_temp_data.post("/tasks", json=task_data)
        assert create_response.status_code == 200

        task_id = create_response.json()["data"]["id"]

        # Get task
        get_response = client_with_temp_data.get(f"/tasks/{task_id}")
        assert get_response.status_code == 200
        assert get_response.json()["data"]["title"] == "Lifecycle Task"

        # Update task
        update_data = {"status": "in_progress"}
        update_response = client_with_temp_data.put(f"/tasks/{task_id}", json=update_data)
        assert update_response.status_code == 200
        assert update_response.json()["data"]["status"] == "in_progress"

        # Delete task
        delete_response = client_with_temp_data.delete(f"/tasks/{task_id}")
        assert delete_response.status_code == 200

        # Verify deletion
        get_after_delete = client_with_temp_data.get(f"/tasks/{task_id}")
        assert get_after_delete.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])