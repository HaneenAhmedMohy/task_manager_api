"""
Task Manager REST API.

This module provides a FastAPI-based REST API for managing tasks with
CRUD operations, search, filtering, and comprehensive error handling.

API Endpoints:
- GET /tasks - List all tasks with optional filtering
- POST /tasks - Create a new task
- GET /tasks/{task_id} - Get a specific task
- PUT /tasks/{task_id} - Update a task
- DELETE /tasks/{task_id} - Delete a task
- GET /tasks/search - Search tasks
- GET /stats - Get task statistics
- GET / - Health check

Features:
- Automatic OpenAPI documentation at /docs
- Pydantic model validation
- Atomic file storage with locking
- Comprehensive error handling
- Type hints throughout
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import (
    Task, TaskCreate, TaskUpdate, TaskResponse,
    ErrorResponse, HealthCheck, TaskStatus
)
from crud import TaskCRUD
from utils import AtomicFileStorage, create_error_response


# Global variables for application components
task_crud: TaskCRUD = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events for the FastAPI application.
    """
    # Startup: Initialize components
    global task_crud

    # Initialize storage with configurable path
    data_dir = os.getenv('DATA_DIR', 'data')
    storage = AtomicFileStorage(data_dir=data_dir, filename='tasks.json')
    task_crud = TaskCRUD(storage)

    print(f"Task Manager API started successfully!")
    print(f"Data directory: {data_dir}")
    print(f"API documentation available at: http://localhost:8000/docs")

    yield

    # Shutdown: Cleanup if needed
    print("Task Manager API shutting down...")


# Create FastAPI application with metadata
app = FastAPI(
    title="Task Manager API",
    description="A simple, beginner-friendly REST API for managing tasks with JSON file storage",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {
            "name": "tasks",
            "description": "Task management operations"
        },
        {
            "name": "system",
            "description": "System operations and health checks"
        }
    ]
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency injection for CRUD operations
async def get_task_crud() -> TaskCRUD:
    """Dependency to get TaskCRUD instance."""
    if task_crud is None:
        raise HTTPException(
            status_code=503,
            detail="Service not available - initialization failed"
        )
    return task_crud


# Exception handlers for consistent error responses
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with consistent error format."""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.detail if isinstance(exc.detail, dict) else {
            "success": False,
            "error": "HTTP_EXCEPTION",
            "message": str(exc.detail)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle unexpected exceptions."""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred"
        }
    )


# System endpoints
@app.get("/", response_model=HealthCheck, tags=["system"])
async def health_check():
    """
    Health check endpoint.

    Returns basic application status and information.
    """
    return HealthCheck(
        status="healthy",
        timestamp=datetime.utcnow(),
        version="1.0.0"
    )


@app.get("/stats", tags=["system"])
async def get_task_statistics(crud: TaskCRUD = Depends(get_task_crud)):
    """
    Get task statistics.

    Returns comprehensive statistics about tasks including counts by status,
    completion rate, and latest/oldest task information.
    """
    try:
        stats = await crud.get_task_stats()
        return {
            "success": True,
            "data": stats,
            "message": "Task statistics retrieved successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="STATS_ERROR",
            message=f"Failed to retrieve statistics: {str(e)}"
        )


# Task management endpoints
@app.post("/tasks", response_model=TaskResponse, tags=["tasks"])
async def create_task(
    task_data: TaskCreate,
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    Create a new task.

    Creates a new task with the provided data. The task will be assigned
    a unique ID and timestamps for creation and last update.
    """
    try:
        task = await crud.create_task(task_data)
        return TaskResponse(
            data=task,
            message="Task created successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_CREATION_ERROR",
            message=f"Failed to create task: {str(e)}"
        )


@app.get("/tasks", response_model=TaskResponse, tags=["tasks"])
async def get_tasks(
    status: Optional[str] = Query(
        None,
        description="Filter tasks by status: pending, in_progress, completed"
    ),
    limit: Optional[int] = Query(
        None,
        ge=1,
        le=1000,
        description="Maximum number of tasks to return (1-1000)"
    ),
    offset: Optional[int] = Query(
        None,
        ge=0,
        description="Number of tasks to skip for pagination"
    ),
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    List all tasks with optional filtering and pagination.

    Can filter tasks by status and support pagination for large datasets.
    Tasks are returned in reverse chronological order (newest first).
    """
    try:
        tasks = await crud.get_tasks(status=status, limit=limit, offset=offset)
        total_count = await crud.storage.count_items()

        return TaskResponse(
            data_list=tasks,
            total_count=total_count,
            message=f"Retrieved {len(tasks)} tasks successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_RETRIEVAL_ERROR",
            message=f"Failed to retrieve tasks: {str(e)}"
        )


@app.get("/tasks/{task_id}", response_model=TaskResponse, tags=["tasks"])
async def get_task(
    task_id: str,
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    Get a specific task by ID.

    Retrieves detailed information about a single task using its unique identifier.
    """
    try:
        task = await crud.get_task_by_id(task_id)
        return TaskResponse(
            data=task,
            message="Task retrieved successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_RETRIEVAL_ERROR",
            message=f"Failed to retrieve task: {str(e)}"
        )


@app.put("/tasks/{task_id}", response_model=TaskResponse, tags=["tasks"])
async def update_task(
    task_id: str,
    task_update: TaskUpdate,
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    Update an existing task.

    Updates a task with the provided data. Only the fields included in the
    request body will be modified. The task's updated_at timestamp will be
    automatically refreshed.
    """
    try:
        task = await crud.update_task(task_id, task_update)
        return TaskResponse(
            data=task,
            message="Task updated successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_UPDATE_ERROR",
            message=f"Failed to update task: {str(e)}"
        )


@app.delete("/tasks/{task_id}", tags=["tasks"])
async def delete_task(
    task_id: str,
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    Delete a task.

    Permanently removes a task from the system. This action cannot be undone.
    """
    try:
        await crud.delete_task(task_id)
        return {
            "success": True,
            "message": f"Task '{task_id}' deleted successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_DELETION_ERROR",
            message=f"Failed to delete task: {str(e)}"
        )


@app.get("/tasks/search", response_model=TaskResponse, tags=["tasks"])
async def search_tasks(
    q: str = Query(
        ...,
        min_length=1,
        max_length=100,
        description="Search query for task titles and descriptions"
    ),
    limit: Optional[int] = Query(
        50,
        ge=1,
        le=100,
        description="Maximum number of results to return (1-100)"
    ),
    crud: TaskCRUD = Depends(get_task_crud)
):
    """
    Search tasks by title or description.

    Performs a case-insensitive search across task titles and descriptions.
    Results are ranked by relevance (title matches first) and limited by
    the specified limit.
    """
    try:
        tasks = await crud.search_tasks(query=q, limit=limit)
        return TaskResponse(
            data_list=tasks,
            total_count=len(tasks),
            message=f"Found {len(tasks)} tasks matching '{q}'"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="TASK_SEARCH_ERROR",
            message=f"Failed to search tasks: {str(e)}"
        )


# Utility endpoints
@app.get("/tasks/status/counts", tags=["tasks"])
async def get_status_counts(crud: TaskCRUD = Depends(get_task_crud)):
    """
    Get count of tasks by status.

    Returns the number of tasks for each status category (pending, in_progress, completed).
    """
    try:
        # Get tasks for each status
        pending_tasks = await crud.get_tasks(status="pending")
        in_progress_tasks = await crud.get_tasks(status="in_progress")
        completed_tasks = await crud.get_tasks(status="completed")

        counts = {
            "pending": len(pending_tasks),
            "in_progress": len(in_progress_tasks),
            "completed": len(completed_tasks),
            "total": len(pending_tasks) + len(in_progress_tasks) + len(completed_tasks)
        }

        return {
            "success": True,
            "data": counts,
            "message": "Task status counts retrieved successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise create_error_response(
            error_code="STATUS_COUNTS_ERROR",
            message=f"Failed to get status counts: {str(e)}"
        )


# Development-only endpoints (disabled in production)
if os.getenv("DEBUG", "false").lower() == "true":
    @app.get("/debug/storage", tags=["system"])
    async def get_storage_info(crud: TaskCRUD = Depends(get_task_crud)):
        """
        Get storage system information (debug mode only).

        Returns detailed information about the file storage system including
        file paths, sizes, and backup status.
        """
        try:
            storage_info = crud.storage.get_storage_info()
            return {
                "success": True,
                "data": storage_info,
                "message": "Storage information retrieved successfully"
            }
        except Exception as e:
            raise create_error_response(
                error_code="STORAGE_INFO_ERROR",
                message=f"Failed to get storage info: {str(e)}"
            )


# Application startup message
if __name__ == "__main__":
    import uvicorn

    print("Starting Task Manager API...")
    print("This is a development server. For production, use:")
    print("uvicorn main:app --host 0.0.0.0 --port 8000")

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )


# API documentation for developers:
"""
API ENDPOINT DESIGN DECISIONS:

1. **RESTful Design**:
   - Proper HTTP methods (GET, POST, PUT, DELETE)
   - Resource-based URL structure (/tasks/{task_id})
   - Query parameters for filtering and pagination
   - Consistent response formats

2. **Error Handling**:
   - Global exception handlers for consistent error responses
   - Specific error codes for different failure scenarios
   - Appropriate HTTP status codes
   - Detailed error messages for debugging

3. **Response Formats**:
   - TaskResponse model for single and multiple tasks
   - Consistent success/error structure
   - Total count for list endpoints
   - Descriptive messages

4. **Advanced Features**:
   - Search functionality with relevance ranking
   - Pagination support for large datasets
   - Status filtering
   - Task statistics and status counts
   - Health check endpoint

5. **Security & Validation**:
   - Pydantic model validation for all inputs
   - Query parameter validation
   - CORS middleware for frontend integration
   - Development-only debug endpoints

6. **Documentation**:
   - Automatic OpenAPI/Swagger documentation
   - Comprehensive endpoint descriptions
   - Example responses and parameters
   - Tagged endpoints for organization

7. **Production Readiness**:
   - Lifespan management for startup/shutdown
   - Environment-based configuration
   - Dependency injection for testability
   - Error logging and monitoring ready
"""