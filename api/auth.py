import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr, Field

from storage.json_store import JSONStore
from core.auth import hash_password, verify_password, create_access_token, get_current_user_id

router = APIRouter(prefix="/auth", tags=["auth"])
store = JSONStore()

class RegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    username: str = Field(..., min_length=3)
    email: EmailStr
    password: str = Field(..., min_length=6)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/register", status_code=201)
def register(req: RegisterRequest):
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    # Check if email or username already exists
    for user in users:
        if user.get("email") == req.email:
            raise HTTPException(status_code=409, detail="Email already registered")
        if user.get("username") == req.username:
            raise HTTPException(status_code=409, detail="Username already taken")
            
    # Hash password and save
    hashed = hash_password(req.password)
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    
    new_user = {
        "id": user_id,
        "first_name": req.first_name,
        "last_name": req.last_name,
        "username": req.username,
        "email": req.email,
        "password_hash": hashed,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "favorites": []
    }
    
    users.append(new_user)
    store.write("users.json", {"users": users})
    
    # Mirror favorites database
    favorites_data = store.read("favorites.json", {"favorites": {}})
    favs = favorites_data.get("favorites", {})
    favs[user_id] = []
    store.write("favorites.json", {"favorites": favs})
    
    return {
        "success": True,
        "user_id": user_id,
        "message": "Account created successfully"
    }

@router.post("/login")
def login(req: LoginRequest):
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    target_user = None
    for user in users:
        if user.get("email") == req.email:
            target_user = user
            break
            
    if not target_user or not verify_password(req.password, target_user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    token = create_access_token(target_user["id"])
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 86400,
        "user": {
            "id": target_user["id"],
            "first_name": target_user["first_name"],
            "username": target_user["username"],
            "email": target_user["email"]
        }
    }

@router.get("/me")
def me(user_id: str = Depends(get_current_user_id)):
    users_data = store.read("users.json", {"users": []})
    users = users_data.get("users", [])
    
    for user in users:
        if user.get("id") == user_id:
            return {
                "id": user["id"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "username": user["username"],
                "email": user["email"],
                "created_at": user["created_at"]
            }
            
    raise HTTPException(status_code=404, detail="User not found")
