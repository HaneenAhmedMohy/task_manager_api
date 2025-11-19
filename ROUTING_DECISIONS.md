# Routing Decisions & Architecture Documentation

This document explains the routing architecture, error handling strategy, and validation approach used in the Task Manager REST API.

## 📋 Table of Contents

1. [Route Structure Design](#route-structure-design)
2. [HTTP Method Usage](#http-method-usage)
3. [URL Naming Conventions](#url-naming-conventions)
4. [Error Handling Strategy](#error-handling-strategy)
5. [Validation Approach](#validation-approach)
6. [Response Format Design](#response-format-design)
7. [Parameter Handling](#parameter-handling)
8. [Middleware and Cross-Cutting Concerns](#middleware-and-cross-cutting-concerns)

## 🏗️ Route Structure Design

### Primary Resource Routes

```
GET    /tasks              # List tasks
POST   /tasks              # Create task
GET    /tasks/{task_id}    # Get specific task
PUT    /tasks/{task_id}    # Update task
DELETE /tasks/{task_id}    # Delete task
```

### Secondary/Utility Routes

```
GET    /tasks/search       # Search tasks
GET    /tasks/status/counts# Get status counts
GET    /stats              # General statistics
GET    /                   # Health check
```

### Design Rationale

1. **Resource-Centric Design**: Routes are organized around the primary resource (tasks)
2. **Hierarchical Structure**: Logical grouping of related functionality
3. **REST Compliance**: Follows REST architectural principles
4. **Discoverability**: Related routes share a common prefix (`/tasks`)

### Why This Structure Works

#### ✅ **Advantages:**

1. **Intuitive Navigation**: Developers can easily guess endpoint URLs
2. **Logical Grouping**: All task-related operations are under `/tasks`
3. **Scalability**: Easy to add new features without breaking existing routes
4. **Documentation-Friendly**: Clear structure helps with API documentation

#### 🔄 **Alternative Considered:**

```python
# Alternative: Action-based routes
GET    /get_tasks          # Less RESTful
POST   /create_task        # Verbose
PUT    /update_task/{id}   # Inconsistent with resource pattern
```

**Reason for Rejection**: Action-based routes are less RESTful and harder to scale

## 🌐 HTTP Method Usage

### Method Selection Strategy

| HTTP Method | Use Case | Status Code (Success) | Status Code (Error) |
|-------------|----------|----------------------|---------------------|
| `GET`       | Retrieve data | `200 OK` | `404 Not Found`, `400 Bad Request` |
| `POST`      | Create resource | `201 Created` | `422 Validation Error`, `400 Bad Request` |
| `PUT`       | Update resource | `200 OK` | `404 Not Found`, `422 Validation Error` |
| `DELETE`    | Remove resource | `200 OK` | `404 Not Found` |

### Why PUT Instead of PATCH?

```python
# We chose PUT for updates:
PUT /tasks/{task_id}

# Instead of PATCH:
PATCH /tasks/{task_id}
```

**Reasoning:**
1. **Simplicity**: PUT is more straightforward for beginners
2. **Partial Updates**: Our PUT implementation supports partial updates
3. **Consistency**: Single update method reduces complexity
4. **Learning Value**: PUT's idempotency is easier to understand

### Idempotency Considerations

```python
# PUT operations are idempotent:
PUT /tasks/123 { "title": "New Title" }
# Multiple calls yield same result

# POST is not idempotent:
POST /tasks { "title": "Task" }
# Each call creates a new task
```

## 🏷️ URL Naming Conventions

### Plural vs Singular Resources

```python
# Chosen: Plural for collections
GET /tasks              # Collection of tasks
GET /tasks/{task_id}    # Specific task from collection

# Rejected: Singular
GET /task              # Less clear
GET /task/{task_id}    # Inconsistent
```

### Parameter Naming

```python
# Consistent parameter naming:
GET /tasks?status=pending&limit=10&offset=0
GET /tasks/search?q=keyword&limit=5

# Clear and descriptive:
- status: Clear status filter
- limit: Pagination limit
- offset: Pagination offset
- q: Standard for search query
```

### Resource ID Handling

```python
# URL-based resource identification:
GET /tasks/{task_id}
PUT /tasks/{task_id}
DELETE /tasks/{task_id}

# Benefits:
- Clear resource hierarchy
- Cache-friendly URLs
- Standard REST practice
```

## 🚨 Error Handling Strategy

### Multi-Layer Error Handling

#### 1. **Global Exception Handlers**

```python
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions with consistent format."""
    return JSONResponse(
        status_code=exc.status_code,
        content=standardize_error_response(exc)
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
```

#### 2. **Business Logic Layer Errors**

```python
# In CRUD operations:
async def get_task_by_id(self, task_id: str) -> Task:
    if not task_id or not task_id.strip():
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": "INVALID_TASK_ID",
                "message": "Task ID cannot be empty"
            }
        )
```

#### 3. **Storage Layer Errors**

```python
# File storage with custom exceptions:
class FileStorageError(Exception):
    """Custom exception for file operations."""

try:
    data = await self.storage.read_all()
except FileStorageError as e:
    raise HTTPException(
        status_code=500,
        detail={
            "success": False,
            "error": "STORAGE_ERROR",
            "message": str(e)
        }
    )
```

### Error Response Format

```python
# Standard error response structure:
{
    "success": false,
    "error": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {            # Optional
        "field": "title",
        "issue": "Must be at least 3 characters"
    }
}
```

### Error Code Strategy

| Error Code | Category | Example Usage |
|------------|----------|---------------|
| `VALIDATION_ERROR` | Input Validation | Invalid data format |
| `INVALID_TASK_ID` | Business Logic | Empty or malformed task ID |
| `TASK_NOT_FOUND` | Resource Not Found | Task ID doesn't exist |
| `STORAGE_ERROR` | System Error | File I/O failures |
| `INTERNAL_SERVER_ERROR` | Unexpected | Unhandled exceptions |

### Why This Error Handling Approach?

#### ✅ **Advantages:**

1. **Consistency**: All errors follow the same format
2. **Debuggability**: Error codes help identify issues quickly
3. **User-Friendly**: Clear messages for API consumers
4. **Machine-Readable**: Error codes for automated handling
5. **Security**: No sensitive information leaked in error messages

## ✅ Validation Approach

### Multi-Tier Validation Strategy

#### 1. **Pydantic Model Validation**

```python
# Input models with validation rules:
class TaskCreate(BaseModel):
    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Task title must be between 3 and 100 characters"
    )

    @validator('title')
    def validate_title(cls, v):
        if not v or not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip()
```

#### 2. **Business Logic Validation**

```python
# Additional validation in CRUD operations:
async def update_task(self, task_id: str, task_update: TaskUpdate):
    # Validate task ID format
    if not task_id or not task_id.strip():
        raise HTTPException(status_code=400, detail="Invalid task ID")

    # Check if task exists
    existing_task = await self.storage.find_item(task_id)
    if existing_task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    # Validate update data
    update_dict = task_update.dict(exclude_unset=True)
    if not update_dict:
        raise HTTPException(status_code=400, detail="No valid fields to update")
```

#### 3. **Parameter Validation**

```python
# Query parameter validation:
@app.get("/tasks")
async def get_tasks(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: Optional[int] = Query(None, ge=1, le=1000, description="Max results"),
    offset: Optional[int] = Query(None, ge=0, description="Skip results")
):
    # FastAPI validates query parameters automatically
```

### Validation Flow

```python
# Request validation pipeline:
1. FastAPI parses request → Pydantic model validation
2. Model validators run → Custom validation logic
3. Business logic validation → CRUD operations
4. Storage validation → File operations
```

### Validation Error Responses

```python
# Validation errors provide detailed feedback:
{
    "success": false,
    "error": "VALIDATION_ERROR",
    "message": "Invalid task data provided",
    "details": {
        "field": "title",
        "issue": "ensure this value has at least 3 characters"
    }
}
```

## 📦 Response Format Design

### Success Response Structure

```python
# Single task response:
{
    "success": true,
    "data": {
        "id": "12345",
        "title": "Task Title",
        "description": "Task Description",
        "status": "pending",
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-15T10:30:00Z"
    },
    "message": "Task retrieved successfully"
}

# Multiple tasks response:
{
    "success": true,
    "data_list": [...],
    "total_count": 25,
    "message": "Retrieved 25 tasks successfully"
}
```

### Why This Response Format?

1. **Consistency**: Single format across all endpoints
2. **Clarity**: Clear success/failure indication
3. **Flexibility**: Handles single and multiple items
4. **Metadata**: Includes useful information (counts, messages)
5. **Future-Proof**: Easy to extend with additional fields

## 📊 Parameter Handling

### Query Parameters

```python
# Type-safe query parameters:
@app.get("/tasks")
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
    )
):
```

### Path Parameters

```python
# Path parameter validation:
@app.get("/tasks/{task_id}")
async def get_task(task_id: str):
    # Manual validation for path parameters
    if not task_id or not task_id.strip():
        raise HTTPException(status_code=400, detail="Invalid task ID")
```

### Request Body Validation

```python
# Automatic validation with Pydantic:
@app.post("/tasks")
async def create_task(task_data: TaskCreate):
    # FastAPI automatically validates and converts request body
    return await task_crud.create_task(task_data)
```

## 🔧 Middleware and Cross-Cutting Concerns

### CORS Middleware

```python
# CORS configuration for frontend integration:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Lifespan Management

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize components
    task_crud = TaskCRUD(AtomicFileStorage())

    yield

    # Shutdown: Cleanup if needed
    pass
```

### Dependency Injection

```python
# Clean dependency injection:
async def get_task_crud() -> TaskCRUD:
    """Dependency to get TaskCRUD instance."""
    return task_crud

@app.get("/tasks")
async def get_tasks(crud: TaskCRUD = Depends(get_task_crud)):
    return await crud.get_tasks()
```

## 🎯 Key Design Principles Applied

### 1. **Simplicity Over Complexity**
- Single update method (PUT) instead of multiple (PUT/PATCH)
- Straightforward error messages
- Minimal configuration required

### 2. **Consistency is King**
- Consistent response formats
- Consistent error handling
- Consistent naming conventions

### 3. **Beginner-Friendly**
- Clear, descriptive error messages
- Automatic documentation generation
- Type hints throughout

### 4. **Production-Ready**
- Comprehensive error handling
- Input validation
- Atomic operations
- Logging ready

### 5. **Extensible Design**
- Easy to add new endpoints
- Simple to add new fields
- Clear separation of concerns

## 🔄 Alternative Approaches Considered

### 1. **Nested Resource Routes**
```python
# Considered but rejected:
GET /users/{user_id}/tasks
POST /users/{user_id}/tasks

# Reason: Current scope doesn't include user management
```

### 2. **Versioned API**
```python
# Considered for future:
GET /api/v1/tasks
POST /api/v1/tasks

# Reason: Not needed for current simplicity requirements
```

### 3. **GraphQL Instead of REST**
```python
# Considered but rejected:
# GraphQL provides flexibility but adds complexity
# REST is more suitable for this beginner-friendly project
```

## 📈 Performance Considerations

### 1. **File I/O Optimization**
- Atomic operations prevent corruption
- File locking handles concurrent access
- Efficient JSON parsing

### 2. **Memory Usage**
- Streaming for large datasets (future enhancement)
- Pagination limits memory usage
- Efficient data structures

### 3. **Response Optimization**
- Only include requested data
- Optional field selection (future)
- Compression support (future)

## 🔮 Future Extensibility

### Easy to Add:
1. **User Authentication**: Add auth middleware
2. **Database Storage**: Replace file storage layer
3. **Rate Limiting**: Add rate limiting middleware
4. **Caching**: Add Redis caching layer
5. **WebSocket Support**: Add real-time updates

### Architecture Supports:
1. **Microservices**: Clean separation of concerns
2. **API Versioning**: Clear structure for versioning
3. **Testing**: Dependency injection enables easy testing
4. **Monitoring**: Structured logging and error handling

---

**This routing architecture provides a solid foundation that balances simplicity, functionality, and scalability while remaining accessible to beginners and robust enough for production use.**