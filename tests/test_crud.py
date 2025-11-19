"""
Unit tests for TaskCRUD business logic.

This module tests the CRUD operations and business logic layer with
mocked dependencies to ensure isolated unit testing.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from datetime import datetime

from fastapi import HTTPException, status

from crud import TaskCRUD
from models import Task, TaskCreate, TaskUpdate, TaskStatus
from utils import AtomicFileStorage, create_error_response


class TestTaskCRUD:
    """Test suite for TaskCRUD business logic."""

    @pytest.fixture
    def mock_storage(self):
        """Mock storage dependency with predefined behaviors."""
        storage = Mock(spec=AtomicFileStorage)

        # Configure async methods with default returns
        storage.add_item = AsyncMock(return_value={
            "id": "test-task-123",
            "title": "Test Task",
            "description": "Test description",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        })

        storage.find_item = AsyncMock(return_value=None)
        storage.update_item = AsyncMock(return_value=None)
        storage.delete_item = AsyncMock(return_value=True)
        storage.read_all = AsyncMock(return_value=[])
        storage.count_items = AsyncMock(return_value=0)

        return storage

    @pytest.fixture
    def sample_task_data(self):
        """Sample TaskCreate instance for testing."""
        return TaskCreate(
            title="Test Task Title",
            description="Test task description",
            status=TaskStatus.PENDING
        )

    @pytest.fixture
    def sample_update_data(self):
        """Sample TaskUpdate instance for testing."""
        return TaskUpdate(
            title="Updated Task Title",
            status=TaskStatus.IN_PROGRESS
        )

    @pytest.fixture
    def task_crud(self, mock_storage):
        """TaskCRUD instance with mocked storage."""
        return TaskCRUD(mock_storage)


class TestTaskCreation:
    """Test task creation operations."""

    @pytest.mark.unit
    async def test_create_task_success(self, task_crud, mock_storage, sample_task_data):
        """Test successful task creation."""
        # Arrange
        expected_task_dict = {
            "id": "test-task-123",
            "title": "Test Task Title",
            "description": "Test task description",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        mock_storage.add_item.return_value = expected_task_dict

        # Act
        result = await task_crud.create_task(sample_task_data)

        # Assert
        assert isinstance(result, Task)
        assert result.id == "test-task-123"
        assert result.title == "Test Task Title"
        assert result.description == "Test task description"
        assert result.status == TaskStatus.PENDING
        mock_storage.add_item.assert_called_once_with(sample_task_data.dict())

    @pytest.mark.unit
    async def test_create_task_storage_failure(self, task_crud, mock_storage, sample_task_data):
        """Test task creation when storage fails."""
        # Arrange
        mock_storage.add_item.side_effect = Exception("Storage error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.create_task(sample_task_data)

        assert exc_info.value.status_code == 500
        assert "Failed to create task" in str(exc_info.value.detail)

    @pytest.mark.unit
    async def test_create_task_minimal_data(self, task_crud, mock_storage):
        """Test task creation with minimal required data."""
        # Arrange
        minimal_task = TaskCreate(title="Minimal Task")
        expected_task = {
            "id": "minimal-123",
            "title": "Minimal Task",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        mock_storage.add_item.return_value = expected_task

        # Act
        result = await task_crud.create_task(minimal_task)

        # Assert
        assert result.title == "Minimal Task"
        assert result.status == TaskStatus.PENDING
        assert result.description is None

    @pytest.mark.unit
    async def test_create_task_with_all_status_types(self, task_crud, mock_storage, sample_task_data):
        """Test task creation with different status types."""
        statuses = [TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED]

        for status in statuses:
            # Arrange
            sample_task_data.status = status
            expected_task = {
                "id": f"task-{status.value}",
                "title": "Test Task Title",
                "status": status.value,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            }
            mock_storage.add_item.return_value = expected_task

            # Act
            result = await task_crud.create_task(sample_task_data)

            # Assert
            assert result.status == status
            mock_storage.add_item.assert_called_with(sample_task_data.dict())


class TestTaskRetrieval:
    """Test task retrieval operations."""

    @pytest.mark.unit
    async def test_get_tasks_success(self, task_crud, mock_storage):
        """Test successful task retrieval."""
        # Arrange
        sample_tasks = [
            {
                "id": "task-1",
                "title": "First Task",
                "status": "pending",
                "created_at": "2024-01-15T10:00:00Z",
                "updated_at": "2024-01-15T10:00:00Z"
            },
            {
                "id": "task-2",
                "title": "Second Task",
                "status": "completed",
                "created_at": "2024-01-15T11:00:00Z",
                "updated_at": "2024-01-15T12:00:00Z"
            }
        ]
        mock_storage.read_all.return_value = sample_tasks

        # Act
        result = await task_crud.get_tasks()

        # Assert
        assert len(result) == 2
        assert all(isinstance(task, Task) for task in result)
        assert result[0].title == "First Task"
        assert result[1].title == "Second Task"

    @pytest.mark.unit
    async def test_get_tasks_with_status_filter(self, task_crud, mock_storage):
        """Test task retrieval with status filtering."""
        # Arrange
        all_tasks = [
            {
                "id": "task-1",
                "title": "Pending Task",
                "status": "pending",
                "created_at": "2024-01-15T10:00:00Z",
                "updated_at": "2024-01-15T10:00:00Z"
            },
            {
                "id": "task-2",
                "title": "Completed Task",
                "status": "completed",
                "created_at": "2024-01-15T11:00:00Z",
                "updated_at": "2024-01-15T12:00:00Z"
            }
        ]
        mock_storage.read_all.return_value = all_tasks

        # Act
        pending_tasks = await task_crud.get_tasks(status="pending")
        completed_tasks = await task_crud.get_tasks(status="completed")

        # Assert
        assert len(pending_tasks) == 1
        assert pending_tasks[0].status == TaskStatus.PENDING
        assert len(completed_tasks) == 1
        assert completed_tasks[0].status == TaskStatus.COMPLETED

    @pytest.mark.unit
    async def test_get_tasks_with_pagination(self, task_crud, mock_storage):
        """Test task retrieval with pagination."""
        # Arrange
        tasks = [
            {
                "id": f"task-{i}",
                "title": f"Task {i}",
                "status": "pending",
                "created_at": f"2024-01-15T10:{i:02d}:00Z",
                "updated_at": f"2024-01-15T10:{i:02d}:00Z"
            }
            for i in range(10)
        ]
        # Reverse to test newest-first sorting
        tasks.reverse()
        mock_storage.read_all.return_value = tasks

        # Act
        first_page = await task_crud.get_tasks(limit=3, offset=0)
        second_page = await task_crud.get_tasks(limit=3, offset=3)

        # Assert
        assert len(first_page) == 3
        assert len(second_page) == 3
        # Verify newest first ordering
        assert first_page[0].title == "Task 9"
        assert second_page[0].title == "Task 6"

    @pytest.mark.unit
    async def test_get_tasks_invalid_pagination(self, task_crud, mock_storage):
        """Test task retrieval with invalid pagination parameters."""
        # Arrange
        mock_storage.read_all.return_value = []

        # Act & Assert - Negative offset
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_tasks(offset=-1)
        assert exc_info.value.status_code == 400
        assert "Offset must be non-negative" in str(exc_info.value.detail)

        # Act & Assert - Zero limit
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_tasks(limit=0)
        assert exc_info.value.status_code == 400
        assert "Limit must be positive" in str(exc_info.value.detail)

    @pytest.mark.unit
    async def test_get_task_by_id_success(self, task_crud, mock_storage):
        """Test successful single task retrieval."""
        # Arrange
        task_id = "task-123"
        task_data = {
            "id": task_id,
            "title": "Test Task",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        mock_storage.find_item.return_value = task_data

        # Act
        result = await task_crud.get_task_by_id(task_id)

        # Assert
        assert isinstance(result, Task)
        assert result.id == task_id
        assert result.title == "Test Task"
        mock_storage.find_item.assert_called_once_with(task_id)

    @pytest.mark.unit
    async def test_get_task_by_id_not_found(self, task_crud, mock_storage):
        """Test retrieval of non-existent task."""
        # Arrange
        task_id = "non-existent"
        mock_storage.find_item.return_value = None

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_task_by_id(task_id)

        assert exc_info.value.status_code == 404
        assert "not found" in str(exc_info.value.detail).lower()

    @pytest.mark.unit
    async def test_get_task_by_id_invalid_id(self, task_crud):
        """Test retrieval with invalid task ID."""
        # Act & Assert - Empty ID
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_task_by_id("")
        assert exc_info.value.status_code == 400

        # Act & Assert - Whitespace only ID
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_task_by_id("   ")
        assert exc_info.value.status_code == 400

    @pytest.mark.unit
    async def test_get_tasks_storage_failure(self, task_crud, mock_storage):
        """Test task retrieval when storage fails."""
        # Arrange
        mock_storage.read_all.side_effect = Exception("Storage error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_tasks()

        assert exc_info.value.status_code == 500


class TestTaskUpdate:
    """Test task update operations."""

    @pytest.mark.unit
    async def test_update_task_success(self, task_crud, mock_storage, sample_update_data):
        """Test successful task update."""
        # Arrange
        task_id = "task-123"
        existing_task = {
            "id": task_id,
            "title": "Original Title",
            "description": "Original description",
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        }
        updated_task = {
            **existing_task,
            "title": "Updated Task Title",
            "status": "in_progress",
            "updated_at": "2024-01-15T11:00:00Z"
        }

        mock_storage.find_item.return_value = existing_task
        mock_storage.update_item.return_value = updated_task

        # Act
        result = await task_crud.update_task(task_id, sample_update_data)

        # Assert
        assert isinstance(result, Task)
        assert result.id == task_id
        assert result.title == "Updated Task Title"
        assert result.status == TaskStatus.IN_PROGRESS
        assert result.updated_at == "2024-01-15T11:00:00Z"

    @pytest.mark.unit
    async def test_update_task_partial_update(self, task_crud, mock_storage):
        """Test partial task update (only some fields)."""
        # Arrange
        task_id = "task-123"
        existing_task = {
            "id": task_id,
            "title": "Original Title",
            "description": "Original description",
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        }
        updated_task = {
            **existing_task,
            "status": "completed",
            "updated_at": "2024-01-15T11:00:00Z"
        }

        mock_storage.find_item.return_value = existing_task
        mock_storage.update_item.return_value = updated_task

        partial_update = TaskUpdate(status=TaskStatus.COMPLETED)

        # Act
        result = await task_crud.update_task(task_id, partial_update)

        # Assert
        assert result.status == TaskStatus.COMPLETED
        assert result.title == "Original Title"  # Unchanged
        assert result.description == "Original description"  # Unchanged

    @pytest.mark.unit
    async def test_update_task_not_found(self, task_crud, mock_storage, sample_update_data):
        """Test update of non-existent task."""
        # Arrange
        task_id = "non-existent"
        mock_storage.find_item.return_value = None

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.update_task(task_id, sample_update_data)

        assert exc_info.value.status_code == 404
        assert "not found" in str(exc_info.value.detail).lower()

    @pytest.mark.unit
    async def test_update_task_invalid_id(self, task_crud, sample_update_data):
        """Test update with invalid task ID."""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.update_task("", sample_update_data)
        assert exc_info.value.status_code == 400

    @pytest.mark.unit
    async def test_update_task_empty_update_data(self, task_crud, mock_storage):
        """Test update with no fields to update."""
        # Arrange
        task_id = "task-123"
        existing_task = {
            "id": task_id,
            "title": "Original Title",
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        }
        mock_storage.find_item.return_value = existing_task

        empty_update = TaskUpdate()

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.update_task(task_id, empty_update)

        assert exc_info.value.status_code == 400
        assert "No valid fields" in str(exc_info.value.detail)

    @pytest.mark.unit
    async def test_update_task_empty_title(self, task_crud, mock_storage):
        """Test update with empty title."""
        # Arrange
        task_id = "task-123"
        existing_task = {
            "id": task_id,
            "title": "Original Title",
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        }
        mock_storage.find_item.return_value = existing_task

        invalid_update = TaskUpdate(title="")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.update_task(task_id, invalid_update)

        assert exc_info.value.status_code == 400
        assert "Title cannot be empty" in str(exc_info.value.detail)


class TestTaskDeletion:
    """Test task deletion operations."""

    @pytest.mark.unit
    async def test_delete_task_success(self, task_crud, mock_storage):
        """Test successful task deletion."""
        # Arrange
        task_id = "task-123"
        existing_task = {
            "id": task_id,
            "title": "Task to Delete",
            "status": "pending"
        }
        mock_storage.find_item.return_value = existing_task
        mock_storage.delete_item.return_value = True

        # Act
        result = await task_crud.delete_task(task_id)

        # Assert
        assert result is True
        mock_storage.find_item.assert_called_once_with(task_id)
        mock_storage.delete_item.assert_called_once_with(task_id)

    @pytest.mark.unit
    async def test_delete_task_not_found(self, task_crud, mock_storage):
        """Test deletion of non-existent task."""
        # Arrange
        task_id = "non-existent"
        mock_storage.find_item.return_value = None

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.delete_task(task_id)

        assert exc_info.value.status_code == 404
        assert "not found" in str(exc_info.value.detail).lower()

    @pytest.mark.unit
    async def test_delete_task_invalid_id(self, task_crud):
        """Test deletion with invalid task ID."""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.delete_task("")
        assert exc_info.value.status_code == 400

    @pytest.mark.unit
    async def test_delete_task_storage_failure(self, task_crud, mock_storage):
        """Test task deletion when storage fails."""
        # Arrange
        task_id = "task-123"
        existing_task = {"id": task_id, "title": "Task"}
        mock_storage.find_item.return_value = existing_task
        mock_storage.delete_item.side_effect = Exception("Storage error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.delete_task(task_id)

        assert exc_info.value.status_code == 500


class TestTaskStatistics:
    """Test task statistics operations."""

    @pytest.mark.unit
    async def test_get_task_stats_empty(self, task_crud, mock_storage):
        """Test statistics with no tasks."""
        # Arrange
        mock_storage.read_all.return_value = []

        # Act
        result = await task_crud.get_task_stats()

        # Assert
        assert result["total_tasks"] == 0
        assert result["by_status"]["pending"] == 0
        assert result["by_status"]["in_progress"] == 0
        assert result["by_status"]["completed"] == 0
        assert result["completion_rate"] == 0

    @pytest.mark.unit
    async def test_get_task_stats_with_data(self, task_crud, mock_storage):
        """Test statistics with task data."""
        # Arrange
        tasks = [
            {"status": "pending"},
            {"status": "pending"},
            {"status": "in_progress"},
            {"status": "completed"},
            {"status": "completed"}
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.get_task_stats()

        # Assert
        assert result["total_tasks"] == 5
        assert result["by_status"]["pending"] == 2
        assert result["by_status"]["in_progress"] == 1
        assert result["by_status"]["completed"] == 2
        assert result["completion_rate"] == 40.0  # 2/5 * 100

    @pytest.mark.unit
    async def test_get_task_stats_storage_failure(self, task_crud, mock_storage):
        """Test statistics when storage fails."""
        # Arrange
        mock_storage.read_all.side_effect = Exception("Storage error")

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_task_stats()

        assert exc_info.value.status_code == 500


class TestTaskSearch:
    """Test task search operations."""

    @pytest.mark.unit
    async def test_search_tasks_by_title(self, task_crud, mock_storage):
        """Test searching tasks by title."""
        # Arrange
        tasks = [
            {"id": "1", "title": "Documentation Task", "description": "Write docs"},
            {"id": "2", "title": "Code Review", "description": "Review documentation"},
            {"id": "3", "title": "Testing", "description": "Write tests"}
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.search_tasks("documentation")

        # Assert
        assert len(result) == 2
        assert any(task.id == "1" for task in result)
        assert any(task.id == "2" for task in result)

    @pytest.mark.unit
    async def test_search_tasks_by_description(self, task_crud, mock_storage):
        """Test searching tasks by description."""
        # Arrange
        tasks = [
            {"id": "1", "title": "Task 1", "description": "Documentation needed"},
            {"id": "2", "title": "Task 2", "description": "Testing required"},
            {"id": "3", "title": "Task 3", "description": "Documentation complete"}
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.search_tasks("documentation")

        # Assert
        assert len(result) == 2
        # Title matches should come first
        assert result[0].title == "Task 1" or result[0].title == "Task 3"

    @pytest.mark.unit
    async def test_search_tasks_case_insensitive(self, task_crud, mock_storage):
        """Test case-insensitive search."""
        # Arrange
        tasks = [
            {"id": "1", "title": "DOCUMENTATION Task", "description": ""},
            {"id": "2", "title": "Testing", "description": ""}
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.search_tasks("documentation")

        # Assert
        assert len(result) == 1
        assert result[0].id == "1"

    @pytest.mark.unit
    async def test_search_tasks_with_limit(self, task_crud, mock_storage):
        """Test search with result limit."""
        # Arrange
        tasks = [
            {"id": str(i), "title": f"Task {i}", "description": "documentation"}
            for i in range(10)
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.search_tasks("documentation", limit=5)

        # Assert
        assert len(result) == 5

    @pytest.mark.unit
    async def test_search_tasks_empty_query(self, task_crud):
        """Test search with empty query."""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.search_tasks("")
        assert exc_info.value.status_code == 400

    @pytest.mark.unit
    async def test_search_tasks_invalid_limit(self, task_crud):
        """Test search with invalid limit."""
        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.search_tasks("test", limit=0)
        assert exc_info.value.status_code == 400

    @pytest.mark.unit
    async def test_search_tasks_no_results(self, task_crud, mock_storage):
        """Test search with no matching results."""
        # Arrange
        tasks = [
            {"id": "1", "title": "Task 1", "description": ""},
            {"id": "2", "title": "Task 2", "description": ""}
        ]
        mock_storage.read_all.return_value = tasks

        # Act
        result = await task_crud.search_tasks("nonexistent")

        # Assert
        assert len(result) == 0


class TestTaskCRUDEdgeCases:
    """Test edge cases and error conditions for TaskCRUD."""

    @pytest.mark.unit
    async def test_whitespace_handling_in_task_ids(self, task_crud, mock_storage):
        """Test that whitespace in task IDs is handled correctly."""
        # Arrange
        task_id = "  task-123  "
        task_data = {
            "id": "task-123",
            "title": "Test Task",
            "status": "pending"
        }
        mock_storage.find_item.return_value = task_data

        # Act
        result = await task_crud.get_task_by_id(task_id)

        # Assert
        assert result.id == "task-123"
        mock_storage.find_item.assert_called_once_with("task-123")

    @pytest.mark.unit
    async def test_unicode_handling_in_tasks(self, task_crud, mock_storage):
        """Test handling of unicode characters in tasks."""
        # Arrange
        unicode_task = TaskCreate(
            title="Tâsk wïth ünïcödé",
            description="Dëscrïptïön wïth spëcïål chäräctërs"
        )
        expected_task = {
            "id": "unicode-123",
            "title": "Tâsk wïth ünïcödé",
            "description": "Dëscrïptïön wïth spëcïål chäräctërs",
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        mock_storage.add_item.return_value = expected_task

        # Act
        result = await task_crud.create_task(unicode_task)

        # Assert
        assert result.title == "Tâsk wïth ünïcödé"
        assert result.description == "Dëscrïptïön wïth spëcïål chäräctërs"

    @pytest.mark.unit
    async def test_very_long_task_titles(self, task_crud, mock_storage):
        """Test handling of very long task titles."""
        # Arrange
        long_title = "A" * 100  # Maximum allowed length
        long_task = TaskCreate(title=long_title)
        expected_task = {
            "id": "long-123",
            "title": long_title,
            "status": "pending",
            "created_at": "2024-01-15T10:30:00Z",
            "updated_at": "2024-01-15T10:30:00Z"
        }
        mock_storage.add_item.return_value = expected_task

        # Act
        result = await task_crud.create_task(long_task)

        # Assert
        assert result.title == long_title
        assert len(result.title) == 100

    @pytest.mark.unit
    async def test_concurrent_operations_simulation(self, task_crud, mock_storage):
        """Test behavior that might occur during concurrent operations."""
        # This test simulates potential race conditions
        # Arrange
        task_id = "concurrent-123"
        find_responses = [
            {"id": task_id, "title": "Original", "status": "pending"},  # First call
            None  # Second call (deleted between calls)
        ]
        mock_storage.find_item.side_effect = find_responses

        # Act & Assert
        # First call should succeed
        result1 = await task_crud.get_task_by_id(task_id)
        assert result1.id == task_id

        # Second call should raise not found
        with pytest.raises(HTTPException) as exc_info:
            await task_crud.get_task_by_id(task_id)
        assert exc_info.value.status_code == 404


class TestTaskCRUDIntegrationPatterns:
    """Test patterns that would appear in integration scenarios."""

    @pytest.mark.unit
    async def test_task_workflow_simulation(self, task_crud, mock_storage):
        """Test a complete task workflow using mocked storage."""
        # Arrange - Create task
        create_data = TaskCreate(title="Workflow Task", status=TaskStatus.PENDING)
        created_task = {
            "id": "workflow-123",
            "title": "Workflow Task",
            "description": None,
            "status": "pending",
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z"
        }
        mock_storage.add_item.return_value = created_task

        # Act - Create task
        created = await task_crud.create_task(create_data)
        assert created.status == TaskStatus.PENDING

        # Arrange - Find task for update
        mock_storage.find_item.return_value = created_task.copy()

        # Act - Update task to in_progress
        update_data = TaskUpdate(status=TaskStatus.IN_PROGRESS)
        updated_task = created_task.copy()
        updated_task["status"] = "in_progress"
        updated_task["updated_at"] = "2024-01-15T11:00:00Z"
        mock_storage.update_item.return_value = updated_task

        updated = await task_crud.update_task("workflow-123", update_data)
        assert updated.status == TaskStatus.IN_PROGRESS

        # Arrange - Find task for deletion
        mock_storage.find_item.return_value = updated_task.copy()
        mock_storage.delete_item.return_value = True

        # Act - Delete task
        deleted = await task_crud.delete_task("workflow-123")
        assert deleted is True

        # Verify storage calls
        mock_storage.add_item.assert_called_once()
        mock_storage.find_item.assert_called()
        mock_storage.update_item.assert_called_once()
        mock_storage.delete_item.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])