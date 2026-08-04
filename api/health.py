import os
from fastapi import APIRouter
from storage.json_store import JSONStore
from core.scheduler import scheduler

router = APIRouter(prefix="/health", tags=["health"])
store = JSONStore()

@router.get("")
def health():
    """Shallow health check endpoint."""
    return {"status": "healthy"}

@router.get("/dependencies")
def health_dependencies():
    """Deep health check validating storage reads, json files, scheduler, and environment settings."""
    db_files = ["users.json", "products.json", "favorites.json", "cache.json", "trending.json"]
    file_status = {}
    
    # 1. Check storage & files
    storage_ok = True
    for f in db_files:
        try:
            # Try reading with default empty structures
            store.read(f)
            file_status[f] = "accessible"
        except Exception as e:
            file_status[f] = f"error: {str(e)}"
            storage_ok = False
            
    # 2. Check scheduler
    scheduler_ok = scheduler.running
    
    # 3. Check environment configuration
    env_configured = os.path.exists(".env") or "SECRET_KEY" in os.environ
    
    overall_status = "healthy" if (storage_ok and scheduler_ok) else "degraded"
    
    return {
        "status": overall_status,
        "details": {
            "storage": {
                "status": "healthy" if storage_ok else "unhealthy",
                "files": file_status
            },
            "scheduler": {
                "status": "healthy" if scheduler_ok else "unhealthy",
                "running": scheduler_ok,
                "jobs_count": len(scheduler.get_jobs())
            },
            "environment": {
                "status": "healthy" if env_configured else "degraded",
                "env_file_present": os.path.exists(".env")
            }
        }
    }
