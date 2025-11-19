"""
CRUD operations for Task Manager API.

This module contains all business logic for task management, including
create, read, update, and delete operations with proper validation and
error handling.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import HTTPException, status

from models import Task, TaskCreate, TaskStatus, TaskUpdate
from utils import AtomicFileStorage, create_error_response, validate_status_filter


class TaskCRUD:
    """
    CRUD operations for task management.

    This class provides all business logic for managing tasks, including
    validation, error handling, and data transformation.
    """

    def __init__(self, storage: AtomicFileStorage):
        """
        Initialize CRUD operations with storage backend.

        Args:
            storage: AtomicFileStorage instance for data persistence
        """
        self.storage = storage

    async def create_task(self, task_data: TaskCreate) -> Task:
        """
        Create a new task with validation.

        Args:
            task_data: Task creation data with validated fields

        Returns:
            Created task with generated ID and timestamps

        Raises:
            HTTPException: If task creation fails
        """
        try:
            # Convert TaskCreate to dict for storage
            task_dict = task_data.dict()

            # Add task to storage
            created_task_dict = await self.storage.add_item(task_dict)

            # Convert back to Task model
            return Task(**created_task_dict)

        except Exception as e:
            raise create_error_response(
                error_code="TASK_CREATION_FAILED",
                message=f"Failed to create task: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def get_tasks(
        self,
        status: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None
    ) -> List[Task]:
        """
        Retrieve tasks with optional filtering and pagination.

        Args:
            status: Optional status filter ('pending', 'in_progress', 'completed')
            limit: Optional maximum number of tasks to return
            offset: Optional number of tasks to skip

        Returns:
            List of Task objects matching the criteria

        Raises:
            HTTPException: If task retrieval fails
        """
        try:
            # Validate status filter
            validated_status = validate_status_filter(status) if status else None

            # Read all tasks from storage
            tasks_data = await self.storage.read_all()

            # Filter by status if specified
            if validated_status:
                tasks_data = [
                    task for task in tasks_data
                    if task.get('status') == validated_status
                ]

            # Sort by creation date (newest first)
            tasks_data.sort(
                key=lambda x: x.get('created_at', ''),
                reverse=True
            )

            # Apply pagination
            if offset is not None:
                if offset < 0:
                    raise create_error_response(
                        error_code="INVALID_OFFSET",
                        message="Offset must be non-negative",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                tasks_data = tasks_data[offset:]

            if limit is not None:
                if limit <= 0:
                    raise create_error_response(
                        error_code="INVALID_LIMIT",
                        message="Limit must be positive",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                tasks_data = tasks_data[:limit]

            # Convert to Task models
            tasks = [Task(**task_data) for task_data in tasks_data]

            return tasks

        except HTTPException:
            # Re-raise HTTP exceptions from validation
            raise
        except Exception as e:
            raise create_error_response(
                error_code="TASK_RETRIEVAL_FAILED",
                message=f"Failed to retrieve tasks: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def get_task_by_id(self, task_id: str) -> Task:
        """
        Retrieve a single task by ID.

        Args:
            task_id: Unique identifier of the task

        Returns:
            Task object with the specified ID

        Raises:
            HTTPException: If task is not found or retrieval fails
        """
        try:
            # Validate task ID format
            if not task_id or not task_id.strip():
                raise create_error_response(
                    error_code="INVALID_TASK_ID",
                    message="Task ID cannot be empty",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Find task in storage
            task_data = await self.storage.find_item(task_id.strip())

            if task_data is None:
                raise create_error_response(
                    error_code="TASK_NOT_FOUND",
                    message=f"Task with ID '{task_id}' not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Convert to Task model
            return Task(**task_data)

        except HTTPException:
            # Re-raise HTTP exceptions from validation
            raise
        except Exception as e:
            raise create_error_response(
                error_code="TASK_RETRIEVAL_FAILED",
                message=f"Failed to retrieve task: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def update_task(self, task_id: str, task_update: TaskUpdate) -> Task:
        """
        Update an existing task.

        Args:
            task_id: Unique identifier of the task to update
            task_update: Task update data with fields to modify

        Returns:
            Updated Task object

        Raises:
            HTTPException: If task is not found, invalid data, or update fails
        """
        try:
            # Validate task ID
            if not task_id or not task_id.strip():
                raise create_error_response(
                    error_code="INVALID_TASK_ID",
                    message="Task ID cannot be empty",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Check if task exists
            existing_task = await self.storage.find_item(task_id.strip())
            if existing_task is None:
                raise create_error_response(
                    error_code="TASK_NOT_FOUND",
                    message=f"Task with ID '{task_id}' not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Prepare update data (exclude None values)
            update_dict = task_update.dict(exclude_unset=True)

            if not update_dict:
                raise create_error_response(
                    error_code="NO_UPDATE_DATA",
                    message="No valid fields provided for update",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Ensure we don't allow empty strings for required fields
            if 'title' in update_dict:
                if not update_dict['title'] or not update_dict['title'].strip():
                    raise create_error_response(
                        error_code="INVALID_TITLE",
                        message="Title cannot be empty",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                update_dict['title'] = update_dict['title'].strip()

            if 'description' in update_dict and update_dict['description'] is not None:
                update_dict['description'] = update_dict['description'].strip()

            # Update task in storage
            updated_task_dict = await self.storage.update_item(task_id.strip(), update_dict)

            if updated_task_dict is None:
                raise create_error_response(
                    error_code="TASK_UPDATE_FAILED",
                    message="Failed to update task",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # Convert to Task model
            return Task(**updated_task_dict)

        except HTTPException:
            # Re-raise HTTP exceptions from validation
            raise
        except Exception as e:
            raise create_error_response(
                error_code="TASK_UPDATE_FAILED",
                message=f"Failed to update task: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def delete_task(self, task_id: str) -> bool:
        """
        Delete a task by ID.

        Args:
            task_id: Unique identifier of the task to delete

        Returns:
            True if task was deleted, False if task was not found

        Raises:
            HTTPException: If deletion fails
        """
        try:
            # Validate task ID
            if not task_id or not task_id.strip():
                raise create_error_response(
                    error_code="INVALID_TASK_ID",
                    message="Task ID cannot be empty",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Check if task exists first
            existing_task = await self.storage.find_item(task_id.strip())
            if existing_task is None:
                raise create_error_response(
                    error_code="TASK_NOT_FOUND",
                    message=f"Task with ID '{task_id}' not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Delete task from storage
            deleted = await self.storage.delete_item(task_id.strip())

            return deleted

        except HTTPException:
            # Re-raise HTTP exceptions from validation
            raise
        except Exception as e:
            raise create_error_response(
                error_code="TASK_DELETION_FAILED",
                message=f"Failed to delete task: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def get_task_stats(self) -> dict:
        """
        Get statistics about tasks.

        Returns:
            Dictionary with task statistics

        Raises:
            HTTPException: If stats retrieval fails
        """
        try:
            # Get all tasks
            all_tasks = await self.storage.read_all()

            # Calculate statistics
            total_tasks = len(all_tasks)
            pending_tasks = sum(1 for task in all_tasks if task.get('status') == 'pending')
            in_progress_tasks = sum(1 for task in all_tasks if task.get('status') == 'in_progress')
            completed_tasks = sum(1 for task in all_tasks if task.get('status') == 'completed')

            # Find latest and oldest tasks
            if all_tasks:
                sorted_tasks = sorted(
                    all_tasks,
                    key=lambda x: x.get('created_at', ''),
                    reverse=True
                )
                latest_task = sorted_tasks[0]
                oldest_task = sorted_tasks[-1]
            else:
                latest_task = None
                oldest_task = None

            stats = {
                'total_tasks': total_tasks,
                'by_status': {
                    'pending': pending_tasks,
                    'in_progress': in_progress_tasks,
                    'completed': completed_tasks
                },
                'latest_task': latest_task.get('created_at') if latest_task else None,
                'oldest_task': oldest_task.get('created_at') if oldest_task else None,
                'completion_rate': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            }

            return stats

        except Exception as e:
            raise create_error_response(
                error_code="STATS_RETRIEVAL_FAILED",
                message=f"Failed to retrieve task statistics: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    async def search_tasks(self, query: str, limit: Optional[int] = None) -> List[Task]:
        """
        Search tasks by title or description.

        Args:
            query: Search query string
            limit: Optional maximum number of results

        Returns:
            List of Task objects matching the search query

        Raises:
            HTTPException: If search fails
        """
        try:
            # Validate search query
            if not query or not query.strip():
                raise create_error_response(
                    error_code="INVALID_SEARCH_QUERY",
                    message="Search query cannot be empty",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

            # Get all tasks
            all_tasks_data = await self.storage.read_all()

            # Search in title and description (case-insensitive)
            search_query = query.strip().lower()
            matching_tasks = []

            for task_data in all_tasks_data:
                title = task_data.get('title', '').lower()
                description = task_data.get('description', '').lower()

                if search_query in title or search_query in description:
                    matching_tasks.append(task_data)

            # Sort by relevance (title matches first, then by creation date)
            matching_tasks.sort(key=lambda x: (
                0 if search_query in x.get('title', '').lower() else 1,
                x.get('created_at', ''),
            ), reverse=True)

            # Apply limit
            if limit is not None:
                if limit <= 0:
                    raise create_error_response(
                        error_code="INVALID_LIMIT",
                        message="Limit must be positive",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                matching_tasks = matching_tasks[:limit]

            # Convert to Task models
            return [Task(**task_data) for task_data in matching_tasks]

        except HTTPException:
            # Re-raise HTTP exceptions from validation
            raise
        except Exception as e:
            raise create_error_response(
                error_code="TASK_SEARCH_FAILED",
                message=f"Failed to search tasks: {str(e)}",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# CRUD operations documentation for developers:
"""
CRUD DESIGN DECISIONS:

1. **Separation of Concerns**:
   - Business logic separated from storage layer
   - Validation at both model and business logic levels
   - Error handling specific to business rules

2. **Data Validation**:
   - Comprehensive input validation for all operations
   - Edge case handling (empty strings, invalid IDs)
   - Business rule enforcement (e.g., non-empty titles)

3. **Error Handling Strategy**:
   - Consistent error response format
   - Specific error codes for different failure types
   - Proper HTTP status codes

4. **Performance Considerations**:
   - Pagination support for large datasets
   - Efficient filtering and sorting
   - Search with relevance ranking

5. **Extensibility**:
   - Clean interfaces for adding new operations
   - Modular design for easy testing
   - Type annotations for IDE support

6. **Business Logic Rules**:
   - ID format validation and sanitization
   - Status consistency checking
   - Data integrity maintenance
"""