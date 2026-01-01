#!/usr/bin/env python3
"""
JWT Authentication utilities for OPT - OpenPenTest
Validates NextAuth JWT tokens from frontend
"""

import os
import jwt
from typing import Optional, Dict, Any
from fastapi import HTTPException, Header, Depends
from pathlib import Path
from dotenv import load_dotenv

# Load environment from parent .env
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Get NEXTAUTH_SECRET from environment
NEXTAUTH_SECRET = os.getenv('NEXTAUTH_SECRET')
if not NEXTAUTH_SECRET:
    raise ValueError("NEXTAUTH_SECRET not found in environment variables")

JWT_ALGORITHM = "HS256"


def decode_jwt_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate JWT token from NextAuth
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        # Remove 'Bearer ' prefix if present
        if token.startswith('Bearer '):
            token = token[7:]
        
        # Decode and validate token
        payload = jwt.decode(
            token,
            NEXTAUTH_SECRET,
            algorithms=[JWT_ALGORITHM]
        )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError as e:
        raise HTTPException(
            status_code=401,
            detail=f"Invalid token: {str(e)}"
        )


async def get_current_user_from_token(
    authorization: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    FastAPI dependency to extract current user from JWT token
    
    Args:
        authorization: Authorization header with Bearer token
        
    Returns:
        User data from token
        
    Raises:
        HTTPException: If token is missing or invalid
    """
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header missing"
        )
    
    try:
        payload = decode_jwt_token(authorization)
        
        # Extract user data from NextAuth token structure
        # NextAuth tokens have user data in different locations
        user_data = {
            'id': payload.get('sub') or payload.get('id'),
            'email': payload.get('email'),
            'name': payload.get('name'),
            'role': payload.get('role'),
            'organization': payload.get('organization')
        }
        
        if not user_data.get('email'):
            raise HTTPException(
                status_code=401,
                detail="Invalid token: missing user data"
            )
        
        return user_data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail=f"Failed to validate token: {str(e)}"
        )


def require_admin(user: Dict[str, Any] = Depends(get_current_user_from_token)) -> Dict[str, Any]:
    """
    FastAPI dependency to require ADMIN or SUPER_ADMIN role
    
    Args:
        user: Current user from token
        
    Returns:
        User data if authorized
        
    Raises:
        HTTPException: If user is not admin
    """
    if user.get('role') not in ['ADMIN', 'SUPER_ADMIN']:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    return user


def require_super_admin(user: Dict[str, Any] = Depends(get_current_user_from_token)) -> Dict[str, Any]:
    """
    FastAPI dependency to require SUPER_ADMIN role
    
    Args:
        user: Current user from token
        
    Returns:
        User data if authorized
        
    Raises:
        HTTPException: If user is not super admin
    """
    if user.get('role') != 'SUPER_ADMIN':
        raise HTTPException(
            status_code=403,
            detail="Super Admin access required"
        )
    return user
