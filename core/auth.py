import os
from datetime import datetime, timedelta, timezone
import bcrypt
from jose import jwt, JWTError
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from storage.json_store import JSONStore

SECRET_KEY = os.getenv("SECRET_KEY", "your-very-secret-jwt-key-here-change-this")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

security_scheme = HTTPBearer()
store = JSONStore()

def hash_password(password: str) -> str:
    """Hashes a password using bcrypt (12 rounds)."""
    # bcrypt requires bytes
    passwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(passwd_bytes, salt)
    return hashed.decode("utf-8")

def verify_password(password: str, hashed_password: str) -> bool:
    """Verifies a password against a bcrypt hash."""
    try:
        passwd_bytes = password.encode("utf-8")
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(passwd_bytes, hash_bytes)
    except Exception:
        return False

def create_access_token(user_id: str) -> str:
    """Generates a JWT token for the user_id."""
    expire = datetime.now(timezone.utc) + timedelta(hours=EXPIRY_HOURS)
    to_encode = {
        "sub": user_id,
        "exp": expire
    }
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)) -> str:
    """Dependency to retrieve and validate user_id from Bearer token."""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        
        # Verify user still exists
        users_data = store.read("users.json", {"users": []})
        users = users_data.get("users", [])
        if not any(u.get("id") == user_id for u in users):
            raise HTTPException(status_code=401, detail="User not found")
            
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
