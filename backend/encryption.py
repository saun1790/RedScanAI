"""
Encryption utilities for sensitive data like API keys
Uses Fernet (symmetric encryption) from cryptography library
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet
from typing import Optional

# Load environment variables from parent directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Get encryption key from environment or generate one
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')

if not ENCRYPTION_KEY:
    # Generate a key for development (DO NOT USE IN PRODUCTION)
    # In production, set ENCRYPTION_KEY environment variable
    print("⚠️  WARNING: No ENCRYPTION_KEY found in environment. Generating temporary key.")
    print("⚠️  Set ENCRYPTION_KEY environment variable in production!")
    ENCRYPTION_KEY = Fernet.generate_key().decode()

# Create Fernet cipher
cipher = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)


def encrypt_api_key(api_key: Optional[str]) -> Optional[str]:
    """
    Encrypt an API key for secure storage
    
    Args:
        api_key: Plain text API key
        
    Returns:
        Encrypted API key as string, or None if input is None
    """
    if not api_key:
        return None
    
    try:
        encrypted = cipher.encrypt(api_key.encode())
        return encrypted.decode()
    except Exception as e:
        print(f"Error encrypting API key: {e}")
        return None


def decrypt_api_key(encrypted_key: Optional[str]) -> Optional[str]:
    """
    Decrypt an API key for use
    
    Args:
        encrypted_key: Encrypted API key from database
        
    Returns:
        Decrypted API key as string, or None if input is None
    """
    if not encrypted_key:
        return None
    
    try:
        decrypted = cipher.decrypt(encrypted_key.encode())
        return decrypted.decode()
    except Exception as e:
        print(f"Error decrypting API key: {e}")
        return None


def generate_encryption_key() -> str:
    """
    Generate a new encryption key for ENCRYPTION_KEY environment variable
    
    Returns:
        Base64-encoded encryption key
    """
    return Fernet.generate_key().decode()


if __name__ == "__main__":
    # Generate a new encryption key for production use
    print("Generated encryption key for production:")
    print(generate_encryption_key())
    print("\nSet this as ENCRYPTION_KEY environment variable")
