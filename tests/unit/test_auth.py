import pytest
from core.auth import hash_password, verify_password, create_access_token

def test_password_hashing():
    password = "secret_password"
    hashed = hash_password(password)
    
    assert hashed != password
    assert len(hashed) > 10
    
    # Test verification
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False

def test_access_token_generation():
    user_id = "usr_12345abcd"
    token = create_access_token(user_id)
    
    assert isinstance(token, str)
    assert len(token) > 20
