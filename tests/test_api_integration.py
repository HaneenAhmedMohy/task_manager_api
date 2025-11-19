"""
Integration tests for Task Manager API endpoints.

This module tests the complete API functionality including HTTP request/response
handling, validation, error handling, and integration between all components.
"""

import pytest
import tempfile
import shutil
import os
import json
from pathlib import Path
from httpx import AsyncClient
from fastapi.testclient import TestClient

from main import app


class TestTaskAPIIntegration:
    """Integration tests for task API endpoints."""

    @pytest.fixture
    def temp_data_dir(self):
        """Create a temporary data directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def client_with_temp_data(self, temp_data_dir):
        """Test client with temporary data directory."""
        original_data_dir = os.environ.get('DATA_DIR')
        os.environ['DATA_DIR'] = temp_data_dir

        client = TestClient(app)

        yield client

        # Restore original environment variable
        if original_data_dir:
            os.environ['DATA_DIR'] = original_data_dir
        else:
            os.environ.pop('DATA_DIR', None)

    @pytest.fixture
    async def async_client_with_temp_data(self, temp_data_dir):
        """Async test client with temporary data directory."""
        original_data_dir = os.environ.get('DATA_DIR')
        os.environ['DATA_DIR'] = temp_data_dir

        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client

        # Restore original environment variable
        if original_data_dir:
            os.environ['DATA_DIR'] = original_data_dir
        else:
            os.environ.pop('DATA_DIR', None)

    @pytest.fixture
    def sample_task_data(self):
        """Sample valid task data."""
        return {
            "title": "Integration Test Task",
            "description": "This is a task created during integration testing",
            "status": "pending"
        }

    @pytest.fixture
    def populated_tasks(self):
        """Sample tasks for testing with populated data."""
        return [
            {
                "id": "test-task-1",
                "title": "First Test Task",
                "description": "Description for first task",
                "status": "pending",
                "created_at": "2024-01-15T10:00:00Z",
                "updated_at": "2024-01-15T10:00:00Z"
            },
            {
                "id": "test-task-2",
                "title": "Second Test Task",
                "description": "Description for second task",
                "status": "in_progress",
                "created_at": "2024-01-15T11:00:00Z",
                "updated_at": "2024-01-15T11:30:00Z"
            },
            {
                "id": "test-task-3",
                "title": "Third Test Task",
                "description": "Description for third task",
                "status": "completed",
                "created_at": "2024-01-15T12:00:00Z",
                "updated_at": "2024-01-15T13:00:00Z"
            }
        ]

    @pytest.fixture
    def client_with_populated_data(self, temp_data_dir, populated_tasks):
        """Test client with pre-populated task data."""
        os.environ['DATA_DIR'] = temp_data_dir

        # Create tasks.json with sample data
        tasks_file = Path(temp_data_dir) / "tasks.json"
        with open(tasks_file, 'w') as f:
            json.dump(populated_tasks, f, indent=2)

        client = TestClient(app)

        yield client

        # Cleanup
        if os.path.exists('DATA_DIR'):
            os.environ.pop('DATA_DIR', None)


class TestTaskCreation:
    """Test task creation endpoint."""

    @pytest.mark.integration
    def test_create_task_success(self, client_with_temp_data, sample_task_data):
        """Test successful task creation."""
        # Act
        response = client_with_temp_data.post("/tasks", json=sample_task_data)

        # Assert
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
        assert data["message"] == "Task created successfully"

    @pytest.mark.integration
    def test_create_task_minimal_data(self, client_with_temp_data):
        """Test task creation with minimal required data."""
        # Arrange
        minimal_data = {"title": "Minimal Task"}

        # Act
        response = client_with_temp_data.post("/tasks", json=minimal_data)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "Minimal Task"
        assert data["data"]["description"] is None
        assert data["data"]["status"] == "pending"  # Default value

    @pytest.mark.integration
    def test_create_task_with_all_status_values(self, client_with_temp_data):
        """Test task creation with all possible status values."""
        statuses = ["pending", "in_progress", "completed"]

        for status in statuses:
            # Arrange
            task_data = {
                "title": f"Task with {status} status",
                "status": status
            }

            # Act
            response = client_with_temp_data.post("/tasks", json=task_data)

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["data"]["status"] == status

    @pytest.mark.integration
    def test_create_task_validation_errors(self, client_with_temp_data):
        """Test task creation with various validation errors."""
        test_cases = [
            # Empty title
            ({"title": ""}, 422),
            # Title too short
            ({"title": "AB"}, 422),
            # Title too long
            ({"title": "A" * 101}, 422),
            # Invalid status
            ({"title": "Valid Title", "status": "invalid_status"}, 422),
            # Missing title
            ({"description": "Task without title"}, 422),
        ]

        for task_data, expected_status in test_cases:
            # Act
            response = client_with_temp_data.post("/tasks", json=task_data)

            # Assert
            assert response.status_code == expected_status
            data = response.json()
            assert "detail" in data

    @pytest.mark.integration
    def test_create_task_invalid_json(self, client_with_temp_data):
        """Test task creation with invalid JSON."""
        # Act
        response = client_with_temp_data.post(
            "/tasks",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )

        # Assert
        assert response.status_code == 422

    @pytest.mark.integration
    def test_create_task_empty_body(self, client_with_temp_data):
        """Test task creation with empty request body."""
        # Act
        response = client_with_temp_data.post("/tasks", json={})

        # Assert
        assert response.status_code == 422


class TestTaskRetrieval:
    """Test task retrieval endpoints."""

    @pytest.mark.integration
    def test_get_tasks_empty(self, client_with_temp_data):
        """Test getting tasks when none exist."""
        # Act
        response = client_with_temp_data.get("/tasks")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data_list"] == []
        assert data["total_count"] == 0

    @pytest.mark.integration
    def test_get_tasks_with_data(self, client_with_populated_data):
        """Test getting tasks when some exist."""
        # Act
        response = client_with_populated_data.get("/tasks")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 3
        assert data["total_count"] == 3
        assert all("id" in task for task in data["data_list"])
        assert all("title" in task for task in data["data_list"])

    @pytest.mark.integration
    def test_get_tasks_with_status_filter(self, client_with_populated_data):
        """Test filtering tasks by status."""
        # Test filtering by each status
        test_cases = [
            ("pending", 1),
            ("in_progress", 1),
            ("completed", 1)
        ]

        for status, expected_count in test_cases:
            # Act
            response = client_with_populated_data.get(f"/tasks?status={status}")

            # Assert
            assert response.status_code == 200
            data = response.json()
            assert len(data["data_list"]) == expected_count
            assert all(task["status"] == status for task in data["data_list"])

    @pytest.mark.integration
    def test_get_tasks_with_invalid_status_filter(self, client_with_populated_data):
        """Test filtering with invalid status."""
        # Act
        response = client_with_populated_data.get("/tasks?status=invalid_status")

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "Invalid status" in data["message"]

    @pytest.mark.integration
    def test_get_tasks_with_pagination(self, client_with_populated_data):
        """Test getting tasks with pagination."""
        # Act
        response = client_with_populated_data.get("/tasks?limit=2&offset=1")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data["data_list"]) == 2  # Limited to 2
        assert data["total_count"] == 3    # Total count unchanged

    @pytest.mark.integration
    def test_get_tasks_with_invalid_pagination(self, client_with_populated_data):
        """Test pagination with invalid parameters."""
        test_cases = [
            ("limit=0", 400),
            ("limit=-1", 400),
            ("offset=-1", 400)
        ]

        for params, expected_status in test_cases:
            # Act
            response = client_with_populated_data.get(f"/tasks?{params}")

            # Assert
            assert response.status_code == expected_status

    @pytest.mark.integration
    def test_get_task_by_id_success(self, client_with_populated_data):
        """Test getting a specific task by ID."""
        # Act
        response = client_with_populated_data.get("/tasks/test-task-1")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["id"] == "test-task-1"
        assert data["data"]["title"] == "First Test Task"

    @pytest.mark.integration
    def test_get_task_by_id_not_found(self, client_with_populated_data):
        """Test getting a task that doesn't exist."""
        # Act
        response = client_with_populated_data.get("/tasks/non-existent-id")

        # Assert
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    @pytest.mark.integration
    def test_get_task_by_id_empty(self, client_with_populated_data):
        """Test getting a task with empty ID."""
        # Act
        response = client_with_populated_data.get("/tasks/")

        # Assert
        assert response.status_code == 404  # FastAPI returns 404 for missing path parameter


class TestTaskUpdate:
    """Test task update endpoint."""

    @pytest.mark.integration
    def test_update_task_success(self, client_with_populated_data):
        """Test successful task update."""
        # Arrange
        update_data = {
            "title": "Updated First Task",
            "status": "completed"
        }

        # Act
        response = client_with_populated_data.put("/tasks/test-task-1", json=update_data)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == "Updated First Task"
        assert data["data"]["status"] == "completed"
        assert data["data"]["id"] == "test-task-1"

    @pytest.mark.integration
    def test_update_task_partial(self, client_with_populated_data):
        """Test updating a task with partial data."""
        # Arrange
        update_data = {"title": "Partially Updated Task"}

        # Act
        response = client_with_populated_data.put("/tasks/test-task-1", json=update_data)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "Partially Updated Task"
        # Other fields should remain unchanged
        assert data["data"]["status"] == "pending"  # Original value

    @pytest.mark.integration
    def test_update_task_not_found(self, client_with_populated_data):
        """Test updating a task that doesn't exist."""
        # Arrange
        update_data = {"title": "Updated Task"}

        # Act
        response = client_with_populated_data.put("/tasks/non-existent-id", json=update_data)

        # Assert
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()

    @pytest.mark.integration
    def test_update_task_invalid_data(self, client_with_populated_data):
        """Test updating a task with invalid data."""
        # Arrange
        invalid_update = {"title": "AB"}  # Too short

        # Act
        response = client_with_populated_data.put("/tasks/test-task-1", json=invalid_update)

        # Assert
        assert response.status_code == 422

    @pytest.mark.integration
    def test_update_task_empty_update(self, client_with_populated_data):
        """Test updating a task with no fields to update."""
        # Act
        response = client_with_populated_data.put("/tasks/test-task-1", json={})

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert "No valid fields" in data["message"]


class TestTaskDeletion:
    """Test task deletion endpoint."""

    @pytest.mark.integration
    def test_delete_task_success(self, client_with_populated_data):
        """Test successful task deletion."""
        # Act
        response = client_with_populated_data.delete("/tasks/test-task-1")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted successfully" in data["message"]

        # Verify deletion
        get_response = client_with_populated_data.get("/tasks/test-task-1")
        assert get_response.status_code == 404

    @pytest.mark.integration
    def test_delete_task_not_found(self, client_with_populated_data):
        """Test deleting a task that doesn't exist."""
        # Act
        response = client_with_populated_data.delete("/tasks/non-existent-id")

        # Assert
        assert response.status_code == 404
        data = response.json()
        assert data["success"] is False
        assert "not found" in data["message"].lower()


class TestTaskSearch:
    """Test task search endpoint."""

    @pytest.mark.integration
    def test_search_tasks_by_title(self, client_with_populated_data):
        """Test searching tasks by title."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=Test")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 3  # All tasks have "Test" in title

    @pytest.mark.integration
    def test_search_tasks_by_description(self, client_with_populated_data):
        """Test searching tasks by description."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=Description")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 3  # All tasks have "Description" in description

    @pytest.mark.integration
    def test_search_tasks_specific_term(self, client_with_populated_data):
        """Test searching for specific terms."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=Second")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 1
        assert data["data_list"][0]["title"] == "Second Test Task"

    @pytest.mark.integration
    def test_search_tasks_case_insensitive(self, client_with_populated_data):
        """Test case-insensitive search."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=SECOND")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data["data_list"]) == 1
        assert data["data_list"][0]["title"] == "Second Test Task"

    @pytest.mark.integration
    def test_search_tasks_with_limit(self, client_with_populated_data):
        """Test search with result limit."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=Test&limit=2")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data["data_list"]) <= 2

    @pytest.mark.integration
    def test_search_tasks_no_results(self, client_with_populated_data):
        """Test search with no matching results."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=nonexistent")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert len(data["data_list"]) == 0

    @pytest.mark.integration
    def test_search_tasks_empty_query(self, client_with_populated_data):
        """Test search with empty query."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=")

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False

    @pytest.mark.integration
    def test_search_tasks_invalid_limit(self, client_with_populated_data):
        """Test search with invalid limit."""
        # Act
        response = client_with_populated_data.get("/tasks/search?q=test&limit=0")

        # Assert
        assert response.status_code == 400


class TestStatisticsEndpoints:
    """Test statistics and utility endpoints."""

    @pytest.mark.integration
    def test_health_check(self, client_with_temp_data):
        """Test health check endpoint."""
        # Act
        response = client_with_temp_data.get("/")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "1.0.0"

    @pytest.mark.integration
    def test_get_stats_empty(self, client_with_temp_data):
        """Test statistics with no tasks."""
        # Act
        response = client_with_temp_data.get("/stats")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["total_tasks"] == 0
        assert data["data"]["by_status"]["pending"] == 0
        assert data["data"]["by_status"]["in_progress"] == 0
        assert data["data"]["by_status"]["completed"] == 0

    @pytest.mark.integration
    def test_get_stats_with_data(self, client_with_populated_data):
        """Test statistics with task data."""
        # Act
        response = client_with_populated_data.get("/stats")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        stats = data["data"]
        assert stats["total_tasks"] == 3
        assert stats["by_status"]["pending"] == 1
        assert stats["by_status"]["in_progress"] == 1
        assert stats["by_status"]["completed"] == 1
        assert stats["completion_rate"] == 33.33333333333333  # 1/3 * 100

    @pytest.mark.integration
    def test_get_status_counts(self, client_with_populated_data):
        """Test status counts endpoint."""
        # Act
        response = client_with_populated_data.get("/tasks/status/counts")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        counts = data["data"]
        assert counts["pending"] == 1
        assert counts["in_progress"] == 1
        assert counts["completed"] == 1
        assert counts["total"] == 3


class TestCompleteWorkflows:
    """Test complete user workflows across multiple endpoints."""

    @pytest.mark.integration
    def test_complete_task_lifecycle(self, client_with_temp_data, sample_task_data):
        """Test complete task lifecycle: create -> read -> update -> delete."""
        # Create task
        create_response = client_with_temp_data.post("/tasks", json=sample_task_data)
        assert create_response.status_code == 200
        task_id = create_response.json()["data"]["id"]

        # Read task
        get_response = client_with_temp_data.get(f"/tasks/{task_id}")
        assert get_response.status_code == 200
        assert get_response.json()["data"]["title"] == sample_task_data["title"]

        # Update task
        update_data = {"status": "in_progress", "description": "Updated description"}
        update_response = client_with_temp_data.put(f"/tasks/{task_id}", json=update_data)
        assert update_response.status_code == 200
        assert update_response.json()["data"]["status"] == "in_progress"

        # Update to completed
        complete_data = {"status": "completed"}
        complete_response = client_with_temp_data.put(f"/tasks/{task_id}", json=complete_data)
        assert complete_response.status_code == 200
        assert complete_response.json()["data"]["status"] == "completed"

        # Delete task
        delete_response = client_with_temp_data.delete(f"/tasks/{task_id}")
        assert delete_response.status_code == 200

        # Verify deletion
        final_get = client_with_temp_data.get(f"/tasks/{task_id}")
        assert final_get.status_code == 404

    @pytest.mark.integration
    def test_search_after_create(self, client_with_temp_data):
        """Test that newly created tasks appear in search results."""
        # Create multiple tasks
        tasks = [
            {"title": "Searchable Task 1", "description": "First searchable task"},
            {"title": "Searchable Task 2", "description": "Second searchable task"},
            {"title": "Different Task", "description": "Not matching"}
        ]

        created_ids = []
        for task_data in tasks:
            response = client_with_temp_data.post("/tasks", json=task_data)
            assert response.status_code == 200
            created_ids.append(response.json()["data"]["id"])

        # Search for "Searchable"
        search_response = client_with_temp_data.get("/tasks/search?q=Searchable")
        assert search_response.status_code == 200
        search_data = search_response.json()
        assert len(search_data["data_list"]) == 2

        # Verify the tasks contain the search term
        titles = [task["title"] for task in search_data["data_list"]]
        assert "Searchable Task 1" in titles
        assert "Searchable Task 2" in titles

    @pytest.mark.integration
    def test_status_filter_workflow(self, client_with_temp_data):
        """Test creating tasks and filtering by status."""
        # Create tasks with different statuses
        task_configs = [
            {"title": "Pending Task 1", "status": "pending"},
            {"title": "Pending Task 2", "status": "pending"},
            {"title": "In Progress Task", "status": "in_progress"},
            {"title": "Completed Task", "status": "completed"}
        ]

        for config in task_configs:
            response = client_with_temp_data.post("/tasks", json=config)
            assert response.status_code == 200

        # Test filtering by each status
        pending_response = client_with_temp_data.get("/tasks?status=pending")
        assert pending_response.status_code == 200
        assert len(pending_response.json()["data_list"]) == 2

        in_progress_response = client_with_temp_data.get("/tasks?status=in_progress")
        assert in_progress_response.status_code == 200
        assert len(in_progress_response.json()["data_list"]) == 1

        completed_response = client_with_temp_data.get("/tasks?status=completed")
        assert completed_response.status_code == 200
        assert len(completed_response.json()["data_list"]) == 1

    @pytest.mark.integration
    def test_pagination_workflow(self, client_with_temp_data):
        """Test pagination with multiple tasks."""
        # Create 10 tasks
        for i in range(10):
            task_data = {"title": f"Task {i}"}
            response = client_with_temp_data.post("/tasks", json=task_data)
            assert response.status_code == 200

        # Test pagination
        page1_response = client_with_temp_data.get("/tasks?limit=3&offset=0")
        assert page1_response.status_code == 200
        page1_data = page1_response.json()
        assert len(page1_data["data_list"]) == 3

        page2_response = client_with_temp_data.get("/tasks?limit=3&offset=3")
        assert page2_response.status_code == 200
        page2_data = page2_response.json()
        assert len(page2_data["data_list"]) == 3

        # Verify no overlap between pages
        page1_ids = {task["id"] for task in page1_data["data_list"]}
        page2_ids = {task["id"] for task in page2_data["data_list"]}
        assert len(page1_ids.intersection(page2_ids)) == 0


class TestErrorHandling:
    """Test error handling across endpoints."""

    @pytest.mark.integration
    def test_method_not_allowed(self, client_with_temp_data):
        """Test unsupported HTTP methods."""
        # Test POST on endpoint that only supports GET
        response = client_with_temp_data.post("/stats")
        assert response.status_code == 405  # Method Not Allowed

    @pytest.mark.integration
    def test_invalid_content_type(self, client_with_temp_data):
        """Test requests with invalid content type."""
        # Act
        response = client_with_temp_data.post(
            "/tasks",
            data='{"title": "test"}',
            headers={"Content-Type": "text/plain"}
        )

        # Assert
        assert response.status_code == 422

    @pytest.mark.integration
    def test_malformed_json(self, client_with_temp_data):
        """Test requests with malformed JSON."""
        # Act
        response = client_with_temp_data.post(
            "/tasks",
            data='{"title": "test",}',  # Trailing comma makes it invalid
            headers={"Content-Type": "application/json"}
        )

        # Assert
        assert response.status_code == 422

    @pytest.mark.integration
    def test_very_large_payload(self, client_with_temp_data):
        """Test handling of very large payloads."""
        # Arrange
        large_data = {
            "title": "A" * 200,  # Exceeds max length of 100
            "description": "B" * 600  # Exceeds max length of 500
        }

        # Act
        response = client_with_temp_data.post("/tasks", json=large_data)

        # Assert
        assert response.status_code == 422

    @pytest.mark.integration
    def test_unicode_handling(self, client_with_temp_data):
        """Test handling of unicode characters."""
        # Arrange
        unicode_data = {
            "title": "Tâsk wïth ünïcödé 🚀",
            "description": "Dëscrïptïön wïth spëcïäl chäräctërs ñoël",
            "status": "pending"
        }

        # Act
        response = client_with_temp_data.post("/tasks", json=unicode_data)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["title"] == unicode_data["title"]
        assert data["data"]["description"] == unicode_data["description"]


class TestConcurrentRequests:
    """Test behavior with concurrent requests."""

    @pytest.mark.integration
    @pytest.mark.slow
    async def test_concurrent_task_creation(self, async_client_with_temp_data):
        """Test creating multiple tasks concurrently."""
        import asyncio

        async def create_task(index):
            """Create a task with given index."""
            task_data = {
                "title": f"Concurrent Task {index}",
                "description": f"Task created concurrently #{index}"
            }
            response = await async_client_with_temp_data.post("/tasks", json=task_data)
            return response

        # Create 10 tasks concurrently
        tasks = [create_task(i) for i in range(10)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # Assert all succeeded
        successful_responses = [r for r in responses if not isinstance(r, Exception)]
        assert len(successful_responses) == 10

        for response in successful_responses:
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True

        # Verify all tasks were created
        all_tasks_response = await async_client_with_temp_data.get("/tasks")
        assert all_tasks_response.status_code == 200
        all_tasks_data = all_tasks_response.json()
        assert len(all_tasks_data["data_list"]) == 10

    @pytest.mark.integration
    @pytest.mark.slow
    async def test_concurrent_read_write_operations(self, async_client_with_temp_data):
        """Test concurrent read and write operations."""
        import asyncio

        # Create initial task
        create_response = await async_client_with_temp_data.post(
            "/tasks",
            json={"title": "Initial Task"}
        )
        task_id = create_response.json()["data"]["id"]

        async def read_task():
            """Read the same task repeatedly."""
            return await async_client_with_temp_data.get(f"/tasks/{task_id}")

        async def update_task(index):
            """Update the task."""
            update_data = {"title": f"Updated Task {index}"}
            return await async_client_with_temp_data.put(f"/tasks/{task_id}", json=update_data)

        # Run concurrent reads and updates
        operations = []
        operations.extend([read_task() for _ in range(5)])
        operations.extend([update_task(i) for i in range(3)])

        responses = await asyncio.gather(*operations, return_exceptions=True)

        # Assert no exceptions and reasonable responses
        successful_responses = [r for r in responses if not isinstance(r, Exception)]
        assert len(successful_responses) == len(operations)

        for response in successful_responses:
            assert response.status_code in [200, 404]  # 404 if task was deleted


class TestAPIResponseFormats:
    """Test API response format consistency."""

    @pytest.mark.integration
    def test_success_response_format(self, client_with_temp_data, sample_task_data):
        """Test that success responses have consistent format."""
        # Create task
        response = client_with_temp_data.post("/tasks", json=sample_task_data)
        assert response.status_code == 200
        data = response.json()

        # Check success response structure
        assert "success" in data
        assert "data" in data
        assert "message" in data
        assert data["success"] is True
        assert isinstance(data["message"], str)

        # Check task data structure
        task = data["data"]
        required_fields = ["id", "title", "status", "created_at", "updated_at"]
        for field in required_fields:
            assert field in task

    @pytest.mark.integration
    def test_list_response_format(self, client_with_populated_data):
        """Test that list responses have consistent format."""
        response = client_with_populated_data.get("/tasks")
        assert response.status_code == 200
        data = response.json()

        # Check list response structure
        assert "success" in data
        assert "data_list" in data
        assert "total_count" in data
        assert "message" in data
        assert data["success"] is True
        assert isinstance(data["total_count"], int)
        assert isinstance(data["data_list"], list)

    @pytest.mark.integration
    def test_error_response_format(self, client_with_temp_data):
        """Test that error responses have consistent format."""
        # Trigger validation error
        response = client_with_temp_data.post("/tasks", json={"title": "AB"})
        assert response.status_code == 422

        # Check error response structure (FastAPI format for validation errors)
        assert "detail" in response.json()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])