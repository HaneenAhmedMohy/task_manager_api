"""
Utility functions for Task Manager API.

This module provides file storage operations, logging, and other
utility functions needed throughout the application.
"""

import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from contextlib import asynccontextmanager

import fcntl  # Unix file locking
from fastapi import HTTPException, status


class FileStorageError(Exception):
    """Custom exception for file storage operations."""
    pass


class FileLockError(Exception):
    """Custom exception for file locking operations."""
    pass


class AtomicFileStorage:
    """
    Atomic file storage operations with locking and backup support.

    This class provides thread-safe and process-safe file operations for JSON data storage.
    It implements atomic writes to prevent data corruption and includes backup mechanisms.
    """

    def __init__(self, data_dir: str = "data", filename: str = "tasks.json"):
        """
        Initialize the file storage with specified directory and filename.

        Args:
            data_dir: Directory path for data storage
            filename: Name of the JSON file for data storage
        """
        self.data_dir = Path(data_dir)
        self.filename = filename
        self.file_path = self.data_dir / filename
        self.lock_file_path = self.data_dir / f"{filename}.lock"
        self.backup_file_path = self.data_dir / f"{filename}.backup"

        # Ensure data directory exists
        self.data_dir.mkdir(exist_ok=True)

        # Initialize empty file if it doesn't exist
        if not self.file_path.exists():
            self._write_data([])

    @asynccontextmanager
    async def _file_lock(self, timeout: int = 30):
        """
        Acquire file lock for atomic operations.

        Args:
            timeout: Maximum time to wait for lock (seconds)

        Yields:
            File handle with exclusive lock

        Raises:
            FileLockError: If lock cannot be acquired within timeout
        """
        start_time = time.time()

        while True:
            try:
                # Try to acquire exclusive lock
                lock_file = open(self.lock_file_path, 'w')
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (IOError, OSError):
                # Lock is held by another process
                if time.time() - start_time > timeout:
                    raise FileLockError(f"Could not acquire file lock within {timeout} seconds")
                await asyncio.sleep(0.1)  # Wait before retrying

        try:
            yield lock_file
        finally:
            try:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                lock_file.close()
                os.unlink(self.lock_file_path)
            except (IOError, OSError):
                # Log warning but don't raise - cleanup is best-effort
                pass

    def _read_data(self) -> List[Dict[str, Any]]:
        """
        Read data from JSON file.

        Returns:
            List of dictionaries representing the stored data

        Raises:
            FileStorageError: If file cannot be read or parsed
        """
        try:
            if not self.file_path.exists():
                return []

            with open(self.file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

                # Ensure data is a list
                if not isinstance(data, list):
                    raise FileStorageError(f"Invalid data format in {self.filename}. Expected list.")

                return data

        except json.JSONDecodeError as e:
            # Try to restore from backup
            try:
                if self.backup_file_path.exists():
                    data = self._restore_from_backup()
                    return data
            except Exception:
                pass

            raise FileStorageError(f"Invalid JSON in {self.filename}: {e}")

        except (IOError, OSError) as e:
            raise FileStorageError(f"Failed to read {self.filename}: {e}")

    def _write_data(self, data: List[Dict[str, Any]]) -> None:
        """
        Write data to JSON file with backup.

        Args:
            data: List of dictionaries to write to file

        Raises:
            FileStorageError: If file cannot be written
        """
        try:
            # Create backup before writing
            if self.file_path.exists():
                import shutil
                shutil.copy2(self.file_path, self.backup_file_path)

            # Write to temporary file first, then move atomically
            temp_file_path = self.file_path.with_suffix('.tmp')

            with open(temp_file_path, 'w', encoding='utf-8') as file:
                json.dump(data, file, indent=2, ensure_ascii=False, default=str)
                file.flush()  # Ensure data is written to disk
                os.fsync(file.fileno())  # Force write to disk

            # Atomic move to final location
            temp_file_path.replace(self.file_path)

        except (IOError, OSError, json.JSONDecodeError) as e:
            raise FileStorageError(f"Failed to write {self.filename}: {e}")

    def _restore_from_backup(self) -> List[Dict[str, Any]]:
        """
        Restore data from backup file.

        Returns:
            List of dictionaries from backup file

        Raises:
            FileStorageError: If backup cannot be read or is invalid
        """
        try:
            with open(self.backup_file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

                if not isinstance(data, list):
                    raise FileStorageError("Invalid data format in backup file")

                # Restore from backup
                import shutil
                shutil.copy2(self.backup_file_path, self.file_path)

                return data

        except (json.JSONDecodeError, IOError, OSError) as e:
            raise FileStorageError(f"Failed to restore from backup: {e}")

    async def read_all(self) -> List[Dict[str, Any]]:
        """
        Read all data from storage file.

        Returns:
            List of dictionaries representing all stored items
        """
        async with self._file_lock():
            return self._read_data()

    async def write_all(self, data: List[Dict[str, Any]]) -> None:
        """
        Write all data to storage file.

        Args:
            data: List of dictionaries to store
        """
        async with self._file_lock():
            self._write_data(data)

    async def add_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add a new item to storage.

        Args:
            item: Dictionary representing the item to add

        Returns:
            The added item with generated ID and timestamps

        Raises:
            FileStorageError: If item cannot be added
        """
        async with self._file_lock():
            data = self._read_data()

            # Generate unique ID using timestamp and counter
            timestamp = int(time.time() * 1000)  # Milliseconds
            item_id = str(timestamp)

            # Ensure ID is unique
            while any(existing_item.get('id') == item_id for existing_item in data):
                timestamp += 1
                item_id = str(timestamp)

            # Add ID and timestamps
            current_time = datetime.utcnow().isoformat() + 'Z'
            item_with_meta = {
                **item,
                'id': item_id,
                'created_at': current_time,
                'updated_at': current_time
            }

            data.append(item_with_meta)
            self._write_data(data)

            return item_with_meta

    async def update_item(self, item_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Update an existing item in storage.

        Args:
            item_id: ID of the item to update
            updates: Dictionary of fields to update

        Returns:
            Updated item dictionary, or None if not found

        Raises:
            FileStorageError: If item cannot be updated
        """
        async with self._file_lock():
            data = self._read_data()

            # Find the item to update
            item_index = None
            for i, item in enumerate(data):
                if item.get('id') == item_id:
                    item_index = i
                    break

            if item_index is None:
                return None

            # Update the item
            updated_item = {
                **data[item_index],
                **updates,
                'id': item_id,  # Ensure ID cannot be changed
                'updated_at': datetime.utcnow().isoformat() + 'Z'
            }

            data[item_index] = updated_item
            self._write_data(data)

            return updated_item

    async def delete_item(self, item_id: str) -> bool:
        """
        Delete an item from storage.

        Args:
            item_id: ID of the item to delete

        Returns:
            True if item was deleted, False if not found

        Raises:
            FileStorageError: If item cannot be deleted
        """
        async with self._file_lock():
            data = self._read_data()

            # Find and remove the item
            original_length = len(data)
            data = [item for item in data if item.get('id') != item_id]

            if len(data) == original_length:
                return False  # Item not found

            self._write_data(data)
            return True

    async def find_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        """
        Find an item by ID.

        Args:
            item_id: ID of the item to find

        Returns:
            Item dictionary if found, None otherwise

        Raises:
            FileStorageError: If search cannot be performed
        """
        async with self._file_lock():
            data = self._read_data()

            for item in data:
                if item.get('id') == item_id:
                    return item

            return None

    async def count_items(self, filter_func: Optional callable = None) -> int:
        """
        Count items in storage with optional filter.

        Args:
            filter_func: Optional function to filter items

        Returns:
            Count of matching items

        Raises:
            FileStorageError: If count cannot be performed
        """
        async with self._file_lock():
            data = self._read_data()

            if filter_func is None:
                return len(data)

            return sum(1 for item in data if filter_func(item))

    def get_storage_info(self) -> Dict[str, Any]:
        """
        Get information about the storage system.

        Returns:
            Dictionary with storage information
        """
        info = {
            'file_path': str(self.file_path),
            'file_exists': self.file_path.exists(),
            'file_size': self.file_path.stat().st_size if self.file_path.exists() else 0,
            'backup_exists': self.backup_file_path.exists(),
            'backup_size': self.backup_file_path.stat().st_size if self.backup_file_path.exists() else 0,
            'data_directory': str(self.data_dir)
        }

        return info


def create_error_response(
    error_code: str,
    message: str,
    details: Optional[dict] = None,
    status_code: int = 400
) -> HTTPException:
    """
    Create a standardized HTTP exception for API errors.

    Args:
        error_code: Machine-readable error code
        message: Human-readable error message
        details: Additional error details (optional)
        status_code: HTTP status code

    Returns:
        HTTPException with standardized error format
    """
    error_data = {
        "success": False,
        "error": error_code,
        "message": message
    }

    if details:
        error_data["details"] = details

    return HTTPException(
        status_code=status_code,
        detail=error_data
    )


def validate_status_filter(status: Optional[str]) -> Optional[str]:
    """
    Validate and normalize status filter parameter.

    Args:
        status: Status filter value from query parameters

    Returns:
        Normalized status string or None if invalid

    Raises:
        HTTPException: If status is invalid
    """
    if status is None:
        return None

    # Normalize status string
    normalized_status = status.lower().replace(" ", "_").replace("-", "_")

    valid_statuses = ["pending", "in_progress", "completed"]

    if normalized_status not in valid_statuses:
        raise create_error_response(
            error_code="INVALID_STATUS_FILTER",
            message=f"Invalid status filter: {status}. Must be one of: {valid_statuses}",
            status_code=status.HTTP_400_BAD_REQUEST
        )

    return normalized_status


# Storage utility documentation for developers:
"""
STORAGE SYSTEM DESIGN DECISIONS:

1. **Atomic Operations**:
   - Use temporary files and atomic moves to prevent corruption
   - Create backups before writing for recovery options
   - Force disk synchronization with fsync()

2. **Concurrency Control**:
   - File locking prevents concurrent access issues
   - Asynchronous context managers for proper resource cleanup
   - Timeout mechanisms to prevent deadlocks

3. **Error Handling**:
   - Custom exceptions for different error types
   - Backup restoration for JSON parsing errors
   - Comprehensive error logging and reporting

4. **ID Generation**:
   - Timestamp-based IDs ensure uniqueness
   - Collision detection and resolution
   - Millisecond precision for high-frequency operations

5. **Data Integrity**:
   - Type validation and structure verification
   - UTF-8 encoding for proper character handling
   - Indented JSON for human readability

6. **Performance Considerations**:
   - Minimal file I/O with lock-based operations
   - Efficient list-based data operations
   - Memory-efficient data handling
"""