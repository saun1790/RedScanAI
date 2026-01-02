#!/usr/bin/env python3
"""
Two-Factor Authentication (2FA) Module
Implements TOTP-based 2FA compatible with Google Authenticator and Microsoft Authenticator
"""

import pyotp
import qrcode
import io
import base64
from typing import Tuple, Optional
from fastapi import HTTPException, status
from encryption import encrypt_api_key, decrypt_api_key


def generate_2fa_secret() -> str:
    """Generate a new random secret for TOTP"""
    return pyotp.random_base32()


def generate_qr_code(secret: str, user_email: str, issuer_name: str = "OpenPenTest") -> str:
    """
    Generate QR code as base64 string for TOTP setup
    
    Args:
        secret: The TOTP secret
        user_email: User's email for display in authenticator app
        issuer_name: Name of the application
        
    Returns:
        Base64 encoded PNG image of QR code
    """
    # Create provisioning URI
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(
        name=user_email,
        issuer_name=issuer_name
    )
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_base64}"


def verify_totp_code(secret: str, code: str, window: int = 1) -> bool:
    """
    Verify a TOTP code
    
    Args:
        secret: The TOTP secret
        code: The 6-digit code to verify
        window: Number of time windows to check (default 1 = ±30 seconds)
        
    Returns:
        True if code is valid, False otherwise
    """
    if not secret or not code:
        return False
    
    try:
        totp = pyotp.TOTP(secret)
        # Verify with time window to account for clock drift
        return totp.verify(code, valid_window=window)
    except Exception:
        return False


def encrypt_2fa_secret(secret: str) -> str:
    """Encrypt 2FA secret before storing in database"""
    return encrypt_api_key(secret)


def decrypt_2fa_secret(encrypted_secret: str) -> str:
    """Decrypt 2FA secret from database"""
    return decrypt_api_key(encrypted_secret)


def validate_totp_code_format(code: str) -> bool:
    """Validate that code is 6 digits"""
    return code.isdigit() and len(code) == 6
