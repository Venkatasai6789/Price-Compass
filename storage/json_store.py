import os
import json
import shutil
import tempfile
from filelock import FileLock
from typing import Any, Dict, List, Optional

class JSONStore:
    def __init__(self, db_dir: Optional[str] = None):
        if db_dir is None:
            db_dir = os.getenv("DB_DIR", "db")
        self.db_dir = os.path.abspath(db_dir)
        os.makedirs(self.db_dir, exist_ok=True)

    def _get_paths(self, filename: str) -> tuple[str, str]:
        """Returns the absolute file path and its lock file path."""
        # Clean the filename to prevent directory traversal
        base_name = os.path.basename(filename)
        file_path = os.path.join(self.db_dir, base_name)
        lock_path = file_path + ".lock"
        return file_path, lock_path

    def _read_unlocked(self, filename: str, default_factory: Optional[Any] = None) -> Any:
        """Internal unlocked read implementation."""
        file_path, _ = self._get_paths(filename)
        
        if not os.path.exists(file_path):
            if default_factory is not None:
                self._write_unlocked(filename, default_factory)
                return default_factory
            return {}
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            if default_factory is not None:
                self._write_unlocked(filename, default_factory)
                return default_factory
            raise e

    def _write_unlocked(self, filename: str, data: Any) -> None:
        """Internal unlocked write implementation."""
        file_path, _ = self._get_paths(filename)
        fd, temp_path = tempfile.mkstemp(dir=self.db_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
                json.dump(data, temp_file, indent=2, ensure_ascii=False)
            
            with open(temp_path, "r", encoding="utf-8") as f:
                json.load(f)
            
            shutil.move(temp_path, file_path)
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise e

    def read(self, filename: str, default_factory: Optional[Any] = None) -> Any:
        """Reads JSON data from a file safely using a file lock."""
        _, lock_path = self._get_paths(filename)
        lock = FileLock(lock_path)
        with lock:
            return self._read_unlocked(filename, default_factory)

    def write(self, filename: str, data: Any) -> None:
        """Writes JSON data atomically to a file using a file lock."""
        _, lock_path = self._get_paths(filename)
        lock = FileLock(lock_path)
        with lock:
            self._write_unlocked(filename, data)

    def update_nested(self, filename: str, keys: List[Any], value: Any) -> None:
        """Updates a nested key path in a JSON file atomically."""
        _, lock_path = self._get_paths(filename)
        lock = FileLock(lock_path)
        with lock:
            data = self._read_unlocked(filename)
            
            # Navigate to the target location
            current = data
            for key in keys[:-1]:
                if isinstance(current, dict):
                    if key not in current:
                        current[key] = {}
                    current = current[key]
                elif isinstance(current, list):
                    current = current[int(key)]
                else:
                    raise ValueError(f"Cannot traverse path at key: {key}")
            
            # Set the value
            last_key = keys[-1]
            if isinstance(current, dict):
                current[last_key] = value
            elif isinstance(current, list):
                current[int(last_key)] = value
            else:
                raise ValueError("Cannot set value at final path key")
                
            self._write_unlocked(filename, data)
