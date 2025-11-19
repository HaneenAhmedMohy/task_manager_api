"""
Pydantic models for Task Manager API.

This module defines all data models used throughout the application for
validation, serialization, and API documentation.
"""

from datetime import datetime
from typing import List, Optional
from enum import Enum

from pydantic import BaseModel, Field, validator


class TaskStatus(str, Enum):
    """Enumeration for valid task statuses."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"

    @classmethod
    def __get_validators__(cls):
        """Custom validator for TaskStatus."""
        yield cls.validate

    @classmethod
    def validate(cls, v):
        """Validate status string against enum values."""
        if isinstance(v, str):
            # Allow different case variations and convert to lowercase
            v_lower = v.lower().replace(" ", "_").replace("-", "_")
            try:
                return cls(v_lower)
            except ValueError:
                raise ValueError(f"Invalid status: {v}. Must be one of: {[s.value for s in cls]}")
        raise ValueError("Status must be a string")


class TaskBase(BaseModel):
    """Base model with common task fields."""

    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Task title must be between 3 and 100 characters"
    )

    description: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional task description (max 500 characters)"
    )

    status: TaskStatus = Field(
        TaskStatus.PENDING,
        description="Current status of the task"
    )

    @validator('title')
    def validate_title(cls, v):
        """Custom validator for title field."""
        if not v or not v.strip():
            raise ValueError('Title cannot be empty')
        # Remove leading/trailing whitespace
        return v.strip()

    @validator('description')
    def validate_description(cls, v):
        """Custom validator for description field."""
        if v is not None:
            return v.strip()
        return None


class TaskCreate(TaskBase):
    """Model for creating new tasks (inherits from TaskBase)."""

    # No additional fields - inherits all from TaskBase
    # This separation allows for future expansion while maintaining
    # backwards compatibility
    pass


class TaskUpdate(BaseModel):
    """Model for updating existing tasks with optional fields."""

    title: Optional[str] = Field(
        None,
        min_length=3,
        max_length=100,
        description="Optional updated title"
    )

    description: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional updated description"
    )

    status: Optional[TaskStatus] = Field(
        None,
        description="Optional updated status"
    )

    @validator('title')
    def validate_title(cls, v):
        """Custom validator for title field."""
        if v is not None:
            if not v or not v.strip():
                raise ValueError('Title cannot be empty')
            return v.strip()
        return v

    @validator('description')
    def validate_description(cls, v):
        """Custom validator for description field."""
        if v is not None:
            return v.strip()
        return v

    @validator('status')
    def validate_status(cls, v):
        """Custom validator for status field."""
        if v is not None:
            return TaskStatus.validate(v)
        return v


class Task(TaskBase):
    """Complete task model with all fields including system-generated ones."""

    id: str = Field(
        ...,
        description="Unique identifier for the task"
    )

    created_at: datetime = Field(
        ...,
        description="Timestamp when the task was created"
    )

    updated_at: datetime = Field(
        ...,
        description="Timestamp when the task was last updated"
    )

    class Config:
        """Pydantic configuration for Task model."""

        # Allow enum values to be serialized as their string values
        use_enum_values = True

        # Enable JSON schema generation for documentation
        schema_extra = {
            "example": {
                "id": "1234567890",
                "title": "Complete project documentation",
                "description": "Write comprehensive documentation for the project",
                "status": "in_progress",
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T14:45:00Z"
            }
        }


class TaskResponse(BaseModel):
    """Standard API response model for task operations."""

    success: bool = Field(
        True,
        description="Indicates whether the operation was successful"
    )

    data: Optional[Task] = Field(
        None,
        description="Task data for single-task operations"
    )

    data_list: Optional[List[Task]] = Field(
        None,
        description="List of tasks for multi-task operations"
    )

    message: str = Field(
        ...,
        description="Human-readable message describing the operation result"
    )

    total_count: Optional[int] = Field(
        None,
        description="Total count of tasks (for list operations)"
    )

    class Config:
        """Configuration for response model."""
        schema_extra = {
            "example": {
                "success": True,
                "data": {
                    "id": "1234567890",
                    "title": "Complete project documentation",
                    "description": "Write comprehensive documentation for the project",
                    "status": "in_progress",
                    "created_at": "2024-01-15T10:30:00Z",
                    "updated_at": "2024-01-15T14:45:00Z"
                },
                "message": "Task created successfully"
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response model."""

    success: bool = Field(
        False,
        description="Always false for error responses"
    )

    error: str = Field(
        ...,
        description="Error type or code"
    )

    message: str = Field(
        ...,
        description="Human-readable error message"
    )

    details: Optional[dict] = Field(
        None,
        description="Additional error details (e.g., validation errors)"
    )

    class Config:
        """Configuration for error response model."""
        schema_extra = {
            "example": {
                "success": False,
                "error": "VALIDATION_ERROR",
                "message": "Invalid task data provided",
                "details": {
                    "field": "title",
                    "issue": "Title must be at least 3 characters long"
                }
            }
        }


class HealthCheck(BaseModel):
    """Health check response model."""

    status: str = Field(
        "healthy",
        description="Application health status"
    )

    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Current timestamp"
    )

    version: str = Field(
        "1.0.0",
        description="API version"
    )

    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-15T10:30:00Z",
                "version": "1.0.0"
            }
        }


# Model documentation for developers:
"""
MODEL DESIGN DECISIONS:

1. **Inheritance Hierarchy**:
   - TaskBase: Contains common fields with validation
   - TaskCreate: Inherits from TaskBase for creation operations
   - TaskUpdate: Separate model for updates with all optional fields
   - Task: Complete model with system fields (id, timestamps)

2. **Status Handling**:
   - Enum-based status for type safety
   - Custom validator for case-insensitive status handling
   - Default status of PENDING for new tasks

3. **Validation Strategy**:
   - Field-level validation using Pydantic validators
   - Custom validators for complex validation logic
   - Clear error messages for validation failures

4. **API Response Standardization**:
   - TaskResponse for successful operations
   - ErrorResponse for error scenarios
   - Consistent structure across all endpoints

5. **Extensibility**:
   - Optional fields allow for future feature additions
   - Separate models for different operations (create vs update)
   - Configuration classes for schema generation
"""