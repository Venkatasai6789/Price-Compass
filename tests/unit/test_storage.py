import os
import shutil
import tempfile
import pytest
from storage.json_store import JSONStore

@pytest.fixture
def temp_store():
    # Setup temporary directory
    temp_dir = tempfile.mkdtemp()
    store = JSONStore(db_dir=temp_dir)
    yield store
    # Teardown
    shutil.rmtree(temp_dir)

def test_read_write(temp_store):
    data = {"users": [{"id": "usr_1", "username": "alice"}]}
    temp_store.write("test_users.json", data)
    
    loaded = temp_store.read("test_users.json")
    assert loaded == data
    
    # Test default factory
    default = {"test": True}
    loaded_default = temp_store.read("missing.json", default_factory=default)
    assert loaded_default == default

def test_update_nested(temp_store):
    data = {
        "users": [
            {
                "id": "usr_1",
                "favorites": ["prod_1"]
            }
        ]
    }
    temp_store.write("nested.json", data)
    
    # Update nested favorites list
    temp_store.update_nested("nested.json", ["users", 0, "favorites"], ["prod_1", "prod_2"])
    
    loaded = temp_store.read("nested.json")
    assert loaded["users"][0]["favorites"] == ["prod_1", "prod_2"]
