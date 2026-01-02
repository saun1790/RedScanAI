#!/usr/bin/env python3
"""
Temporary Authentication Tokens for 2FA
Generates short-lived tokens after successful 2FA verification
"""

import secrets
import redis
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# Redis configuration for temp tokens (use database 2 to avoid conflicts)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
# Change to database 2 for temp tokens
REDIS_URL = REDIS_URL.rsplit('/', 1)[0] + '/2'

# Token expiration (2 minutes)
TOKEN_EXPIRATION_SECONDS = 120

# Initialize Redis client
redis_client = redis.from_url(REDIS_URL, decode_responses=True)


def generate_temp_token(user_identifier: str) -> str:
    """
    Generate a temporary authentication token after successful 2FA verification
    
    Args:
        user_identifier: Email or username of the user
        
    Returns:
        Temporary token string (valid for 2 minutes)
    """
    # Generate a secure random token
    token = secrets.token_urlsafe(32)
    
    # Store in Redis with expiration
    # Key: temp_auth:{token}
    # Value: user_identifier (email or username)
    redis_client.setex(
        f"temp_auth:{token}",
        TOKEN_EXPIRATION_SECONDS,
        user_identifier
    )
    
    return token


def verify_temp_token(token: str) -> Optional[str]:
    """
    Verify a temporary authentication token and return the user identifier
    Token is automatically deleted after verification (one-time use)
    
    Args:
        token: The temporary token to verify
        
    Returns:
        User identifier (email or username) if valid, None if invalid/expired
    """
    key = f"temp_auth:{token}"
    
    # Get the user identifier
    user_identifier = redis_client.get(key)
    
    if user_identifier:
        # Delete the token immediately (one-time use)
        redis_client.delete(key)
        return user_identifier
    
    return None


def invalidate_temp_token(token: str) -> bool:
    """
    Manually invalidate a temporary token
    
    Args:
        token: The token to invalidate
        
    Returns:
        True if token was found and deleted, False otherwise
    """
    key = f"temp_auth:{token}"
    result = redis_client.delete(key)
    return result > 0
