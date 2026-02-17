#!/usr/bin/env python3
"""
Database models and connection for RedScanAI
Uses SQLAlchemy to connect to shared MySQL database with frontend
"""

import os
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pathlib import Path
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Index, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, scoped_session
from dotenv import load_dotenv

# Load environment variables from parent directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Build DATABASE_URL from individual variables or use provided URL
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DB_USER = os.getenv("DB_USER", "openpentest")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "S1st3m4s018*+")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "openpentest")
    DATABASE_URL = f"mysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Auto-convert Prisma format (mysql://) to SQLAlchemy format (mysql+pymysql://)
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

# Create engine with robust connection handling
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,      # Verify connections before using (detect stale connections)
    pool_recycle=300,        # Recycle connections every 5 minutes (was 1 hour - too long)
    pool_size=10,             # Maintain 5 connections in the pool
    max_overflow=20,         # Allow up to 10 additional connections
    pool_timeout=30,         # Wait up to 30 seconds for a connection
    echo=False,              # Set to True for SQL query logging
    connect_args={
        'connect_timeout': 10,  # Connection timeout in seconds
        'read_timeout': 60,     # Read timeout for long queries
        'write_timeout': 60,    # Write timeout
    }
)

# Create session factory with scoped session for thread safety
# This ensures each thread gets its own session
_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
SessionLocal = scoped_session(_session_factory)

# Base class for models
Base = declarative_base()


# Enums (matching Prisma)
class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    USER = "USER"
    VIEWER = "VIEWER"


class ScanStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class AIProvider(str, Enum):
    OPENAI = "OPENAI"
    ANTHROPIC = "ANTHROPIC"
    GEMINI = "GEMINI"


# Models (matching Prisma schema exactly)
class User(Base):
    __tablename__ = "User"

    id = Column(String(191), primary_key=True)
    name = Column(String(191), nullable=True)
    username = Column(String(191), unique=True, nullable=True)
    email = Column(String(191), unique=True, nullable=True)
    emailVerified = Column(DateTime, nullable=True)
    password = Column(String(191), nullable=True)
    image = Column(String(191), nullable=True)
    googleId = Column(String(191), unique=True, nullable=True)  # Google OAuth ID

    # Role & Permissions
    role = Column(String(20), nullable=False, default=UserRole.USER.value)
    organization = Column(String(191), nullable=True)
    isActive = Column(Boolean, nullable=False, default=True)

    # Limits
    maxScansPerDay = Column(Integer, nullable=True, default=10)
    canUseAI = Column(Boolean, nullable=False, default=True)
    aiAnalysisEnabled = Column(Boolean, nullable=False, default=True)

    # Two-Factor Authentication
    twoFactorEnabled = Column(Boolean, nullable=False, default=False)
    twoFactorSecret = Column(String(255), nullable=True)

    # AI API Key Configuration
    aiKeySource = Column(String(20), nullable=False, default='organization')  # 'organization' or 'own'
    ownOpenaiKey = Column(String(500), nullable=True)  # Encrypted
    ownAnthropicKey = Column(String(500), nullable=True)  # Encrypted
    ownGeminiKey = Column(String(500), nullable=True)  # Encrypted

    # Timestamps
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    updatedAt = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    approvedAt = Column(DateTime, nullable=True)  # Set when admin approves user for first time

    # Relationships
    scans = relationship("Scan", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index('User_role_idx', 'role'),
        Index('User_organization_idx', 'organization'),
        Index('User_isActive_idx', 'isActive'),
        Index('User_username_idx', 'username'),
    )


class Scan(Base):
    __tablename__ = "Scan"

    id = Column(String(191), primary_key=True)
    userId = Column(String(191), ForeignKey("User.id", ondelete="CASCADE"), nullable=False)
    backendScanId = Column(String(191), unique=True, nullable=True)
    target = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False, default=ScanStatus.QUEUED.value)
    progress = Column(Integer, nullable=False, default=0)

    # AI Configuration
    useAI = Column(Boolean, nullable=False, default=False)
    aiProvider = Column(String(20), nullable=True)
    aiModel = Column(String(100), nullable=True)
    aiAgentId = Column(String(50), nullable=True, default='passive-recon-v1')
    aiTokensUsed = Column(Integer, nullable=True)
    aiCostUsd = Column(Float, nullable=True)
    
    # Exploit Agent Configuration
    useExploitAgent = Column(Boolean, nullable=False, default=False)
    agentMaxIterations = Column(Integer, nullable=False, default=5)

    # Results - Raw counts (ungrouped, from scanners)
    totalVulnerabilities = Column(Integer, nullable=True)
    rawCriticalCount = Column(Integer, nullable=True)
    rawHighCount = Column(Integer, nullable=True)
    rawMediumCount = Column(Integer, nullable=True)
    rawLowCount = Column(Integer, nullable=True)
    rawInfoCount = Column(Integer, nullable=True)

    # Results - Grouped counts (for display/deduplication)
    criticalCount = Column(Integer, nullable=True)
    highCount = Column(Integer, nullable=True)
    mediumCount = Column(Integer, nullable=True)
    lowCount = Column(Integer, nullable=True)
    infoCount = Column(Integer, nullable=True)

    # Risk Scores
    scannerRawScore = Column(Integer, nullable=True)  # Always calculated from raw findings
    aiValidatedScore = Column(Integer, nullable=True)  # Only if useAI=true, based on confidence

    # AI Validation Stats (only if useAI=true)
    aiValidatedCount = Column(Integer, nullable=True)  # Vulnerabilities validated by AI
    aiUnvalidatedCount = Column(Integer, nullable=True)  # Skipped due to budget/errors
    aiConfirmedCritical = Column(Integer, nullable=True)  # AI confirmed with high confidence
    aiConfirmedHigh = Column(Integer, nullable=True)
    aiConfirmedMedium = Column(Integer, nullable=True)
    aiConfirmedLow = Column(Integer, nullable=True)

    # Timing
    startedAt = Column(DateTime, nullable=True)
    completedAt = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)

    # Scan Configuration
    targetType = Column(String(50), nullable=True)
    technologies = Column(Text, nullable=True)
    database = Column(String(50), nullable=True)

    # Metadata
    currentPhase = Column(String(191), nullable=True)
    error = Column(Text, nullable=True)
    outputDir = Column(String(500), nullable=True)
    tags = Column(Text, nullable=True)
    isArchived = Column(Boolean, nullable=False, default=False)

    # Timestamps
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    updatedAt = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="scans")

    __table_args__ = (
        Index('Scan_userId_idx', 'userId'),
        Index('Scan_status_idx', 'status'),
        Index('Scan_createdAt_idx', 'createdAt'),
        Index('Scan_backendScanId_idx', 'backendScanId'),
        Index('Scan_isArchived_idx', 'isArchived'),
    )


class AIModelConfig(Base):
    """AI Model configuration - stores available AI models"""
    __tablename__ = "AIModel"
    
    id = Column(String(191), primary_key=True)
    providerId = Column(String(50), nullable=False)  # 'openai', 'anthropic', 'gemini'
    modelId = Column(String(100), nullable=False)    # API model ID
    name = Column(String(100), nullable=False)       # Display name
    description = Column(Text, nullable=True)
    contextWindow = Column(Integer, default=128000)
    costPer1kInput = Column(Float, default=0)
    costPer1kOutput = Column(Float, default=0)
    features = Column(Text, nullable=True)           # JSON array
    isActive = Column(Boolean, default=True)
    isRecommended = Column(Boolean, default=False)
    isBuiltIn = Column(Boolean, default=True)
    displayOrder = Column(Integer, default=100)
    createdAt = Column(DateTime, default=datetime.utcnow)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    createdBy = Column(String(191), nullable=True)
    
    __table_args__ = (
        Index('AIModel_providerId_idx', 'providerId'),
        Index('AIModel_isActive_idx', 'isActive'),
    )


class SecurityTool(Base):
    """Security tools used by RedScanAI"""
    __tablename__ = "SecurityTool"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    command = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False)
    website = Column(String(255), nullable=True)
    githubRepo = Column(String(100), nullable=True)
    purpose = Column(Text, nullable=True)
    installCommand = Column(Text, nullable=True)
    versionArgs = Column(String(255), default='--version')
    versionPattern = Column(String(255), nullable=True)
    isRequired = Column(Boolean, default=False)
    isInstalled = Column(Boolean, default=False)
    installedVersion = Column(String(50), nullable=True)
    latestVersion = Column(String(50), nullable=True)
    installLocation = Column(String(20), default='system')  # 'system', 'venv', 'manual'
    owaspCategories = Column(Text, nullable=True)  # JSON array
    lastChecked = Column(DateTime, nullable=True)
    displayOrder = Column(Integer, default=100)
    isActive = Column(Boolean, default=True)
    createdAt = Column(DateTime, default=datetime.utcnow)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('SecurityTool_command_idx', 'command'),
        Index('SecurityTool_category_idx', 'category'),
        Index('SecurityTool_isActive_idx', 'isActive'),
    )


# Database utilities
def get_db():
    """Get database session with proper cleanup"""
    db = _session_factory()  # Use factory directly for fresh connection
    try:
        yield db
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()


def get_fresh_session():
    """Get a completely fresh database session (for long-running tasks)"""
    return _session_factory()


def init_db():
    """Initialize database (create tables if they don't exist)"""
    Base.metadata.create_all(bind=engine)


def get_scan_by_id(db, scan_id: str) -> Optional[Scan]:
    """Get scan by ID (either Prisma ID or backend scan ID)"""
    # Try by backendScanId first
    scan = db.query(Scan).filter(Scan.backendScanId == scan_id).first()
    if not scan:
        # Try by id
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
    return scan


def create_scan(db, scan_data: dict) -> Scan:
    """Create a new scan record"""
    scan = Scan(**scan_data)
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


def update_scan(db, scan_id: str, update_data: dict, retries: int = 3) -> Optional[Scan]:
    """Update scan record with proper error handling and retry logic for connection issues"""
    import time
    from sqlalchemy.exc import OperationalError, DisconnectionError, InvalidRequestError

    last_error = None
    current_db = db

    for attempt in range(retries):
        try:
            scan = get_scan_by_id(current_db, scan_id)
            if scan:
                for key, value in update_data.items():
                    setattr(scan, key, value)
                scan.updatedAt = datetime.utcnow()
                current_db.commit()
                current_db.refresh(scan)
            return scan
        except (OperationalError, DisconnectionError, InvalidRequestError) as e:
            # Connection lost or invalid transaction - need fresh session
            last_error = e
            error_msg = str(e)

            # Always rollback the failed transaction
            try:
                current_db.rollback()
            except Exception:
                pass

            if attempt < retries - 1:
                wait_time = (attempt + 1) * 2  # 2s, 4s, 6s
                print(f"[DB RETRY] Database error during update_scan for {scan_id}: {error_msg[:100]}")
                print(f"[DB RETRY] Retrying with fresh session in {wait_time}s (attempt {attempt+1}/{retries})")
                time.sleep(wait_time)

                # Close old session and create completely fresh one
                try:
                    if current_db != db:  # Don't close the original session
                        current_db.close()
                except Exception:
                    pass

                # Create brand new session for retry
                current_db = _session_factory()
            else:
                print(f"[DB ERROR] update_scan failed after {retries} retries for {scan_id}: {error_msg}")
        except Exception as e:
            # Other unexpected errors - rollback and raise immediately
            last_error = e
            try:
                current_db.rollback()
            except Exception:
                pass
            print(f"[DB ERROR] update_scan failed for {scan_id}: {str(e)[:200]}")
            break
        finally:
            # Clean up any extra sessions we created
            if attempt == retries - 1 and current_db != db:
                try:
                    current_db.close()
                except Exception:
                    pass

    raise Exception(f"Task failed after retries: {last_error}")


def get_all_scans(db, user_id: Optional[str] = None, status: Optional[str] = None):
    """Get all scans with optional filters"""
    query = db.query(Scan)

    if user_id:
        query = query.filter(Scan.userId == user_id)

    if status:
        query = query.filter(Scan.status == status)

    return query.order_by(Scan.createdAt.desc()).all()


# ============================================================================
# ENDPOINT MANAGEMENT - New feature for saving target endpoints
# ============================================================================

class EndpointType(str, Enum):
    URL = "URL"
    DOMAIN = "DOMAIN"
    IP = "IP"


class ScheduledScanStatus(str, Enum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class Endpoint(Base):
    """Saved endpoints for scanning"""
    __tablename__ = "Endpoint"

    id = Column(String(191), primary_key=True)
    userId = Column(String(191), nullable=False)  # No FK - compatible with Prisma User table
    
    # Endpoint details
    name = Column(String(100), nullable=False)  # Friendly name like "SIJEC", "Portal Cajamag"
    url = Column(String(500), nullable=False)   # Full URL or IP
    type = Column(String(20), nullable=False, default=EndpointType.URL.value)
    
    # Scan configuration defaults
    targetType = Column(String(50), nullable=True, default="web")
    technologies = Column(Text, nullable=True)  # JSON array
    database = Column(String(50), nullable=True)
    
    # Status
    isActive = Column(Boolean, nullable=False, default=True)
    lastScannedAt = Column(DateTime, nullable=True)
    totalScans = Column(Integer, nullable=False, default=0)
    
    # Timestamps
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    updatedAt = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    scheduled_scans = relationship("ScheduledScan", back_populates="endpoint", cascade="all, delete-orphan")

    __table_args__ = (
        Index('Endpoint_userId_idx', 'userId'),
        Index('Endpoint_name_idx', 'name'),
        Index('Endpoint_isActive_idx', 'isActive'),
    )


class ScheduledScan(Base):
    """Scheduled scans for endpoints"""
    __tablename__ = "ScheduledScan"

    id = Column(String(191), primary_key=True)
    userId = Column(String(191), nullable=False)  # No FK - compatible with Prisma User table
    endpointId = Column(String(191), ForeignKey("Endpoint.id", ondelete="CASCADE"), nullable=False)
    
    # Schedule configuration
    scheduledAt = Column(DateTime, nullable=False)  # When to execute
    timezone = Column(String(50), nullable=False, default="UTC")
    
    # Scan configuration
    targetType = Column(String(50), nullable=True)
    technologies = Column(Text, nullable=True)
    database = Column(String(50), nullable=True)
    useAI = Column(Boolean, nullable=False, default=False)
    aiProvider = Column(String(20), nullable=True)
    aiModel = Column(String(100), nullable=True)
    
    # Celery task tracking
    celeryTaskId = Column(String(191), nullable=True)  # To cancel if needed
    scanId = Column(String(191), nullable=True)  # Link to actual Scan when created
    
    # Status
    status = Column(String(20), nullable=False, default=ScheduledScanStatus.PENDING.value)
    error = Column(Text, nullable=True)
    
    # Timestamps
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    updatedAt = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    executedAt = Column(DateTime, nullable=True)

    # Relationships
    endpoint = relationship("Endpoint", back_populates="scheduled_scans")

    __table_args__ = (
        Index('ScheduledScan_userId_idx', 'userId'),
        Index('ScheduledScan_endpointId_idx', 'endpointId'),
        Index('ScheduledScan_scheduledAt_idx', 'scheduledAt'),
        Index('ScheduledScan_status_idx', 'status'),
    )


# Endpoint CRUD functions
def create_endpoint(db, endpoint_data: dict) -> Endpoint:
    """Create a new endpoint"""
    import uuid
    endpoint_data['id'] = str(uuid.uuid4())
    endpoint = Endpoint(**endpoint_data)
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)
    return endpoint


def get_endpoint_by_id(db, endpoint_id: str) -> Optional[Endpoint]:
    """Get endpoint by ID"""
    return db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()


def get_endpoints_by_user(db, user_id: str, active_only: bool = True):
    """Get all endpoints for a user"""
    query = db.query(Endpoint).filter(Endpoint.userId == user_id)
    if active_only:
        query = query.filter(Endpoint.isActive == True)
    return query.order_by(Endpoint.name).all()


def update_endpoint(db, endpoint_id: str, update_data: dict) -> Optional[Endpoint]:
    """Update an endpoint"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if endpoint:
        for key, value in update_data.items():
            setattr(endpoint, key, value)
        endpoint.updatedAt = datetime.utcnow()
        db.commit()
        db.refresh(endpoint)
    return endpoint


def delete_endpoint(db, endpoint_id: str) -> bool:
    """Soft delete an endpoint"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if endpoint:
        endpoint.isActive = False
        endpoint.updatedAt = datetime.utcnow()
        db.commit()
        return True
    return False


# Scheduled Scan CRUD functions
def create_scheduled_scan(db, scheduled_data: dict) -> ScheduledScan:
    """Create a new scheduled scan"""
    import uuid
    scheduled_data['id'] = str(uuid.uuid4())
    scheduled_scan = ScheduledScan(**scheduled_data)
    db.add(scheduled_scan)
    db.commit()
    db.refresh(scheduled_scan)
    return scheduled_scan


def get_scheduled_scan_by_id(db, scheduled_id: str) -> Optional[ScheduledScan]:
    """Get scheduled scan by ID"""
    return db.query(ScheduledScan).filter(ScheduledScan.id == scheduled_id).first()


def get_scheduled_scans_by_user(db, user_id: str, include_completed: bool = False):
    """Get all scheduled scans for a user"""
    query = db.query(ScheduledScan).filter(ScheduledScan.userId == user_id)
    if not include_completed:
        query = query.filter(ScheduledScan.status.in_([
            ScheduledScanStatus.PENDING.value,
            ScheduledScanStatus.QUEUED.value
        ]))
    return query.order_by(ScheduledScan.scheduledAt).all()


def update_scheduled_scan(db, scheduled_id: str, update_data: dict) -> Optional[ScheduledScan]:
    """Update a scheduled scan"""
    scheduled = get_scheduled_scan_by_id(db, scheduled_id)
    if scheduled:
        for key, value in update_data.items():
            setattr(scheduled, key, value)
        scheduled.updatedAt = datetime.utcnow()
        db.commit()
        db.refresh(scheduled)
    return scheduled


def cancel_scheduled_scan(db, scheduled_id: str) -> bool:
    """Cancel a scheduled scan"""
    scheduled = get_scheduled_scan_by_id(db, scheduled_id)
    if scheduled and scheduled.status in [ScheduledScanStatus.PENDING.value, ScheduledScanStatus.QUEUED.value]:
        scheduled.status = ScheduledScanStatus.CANCELLED.value
        scheduled.updatedAt = datetime.utcnow()
        db.commit()
        return True
    return False


def delete_scheduled_scan(db, scheduled_id: str) -> bool:
    """Delete a scheduled scan from database"""
    scheduled = get_scheduled_scan_by_id(db, scheduled_id)
    if scheduled:
        db.delete(scheduled)
        db.commit()
        return True
    return False


def get_scheduled_scans_by_status(db, user_id: str, statuses: List[str]):
    """Fetch scheduled scans for a user filtered by status list"""
    return db.query(ScheduledScan).filter(
        ScheduledScan.userId == user_id,
        ScheduledScan.status.in_(statuses)
    ).all()


def get_db_connection():
    """
    Get a raw MySQL connection for operations that need direct database access
    (like audit logs with raw SQL queries)
    """
    import pymysql
    
    # Extract connection parameters from DATABASE_URL
    db_user = os.getenv("DB_USER", "openpentest")
    db_password = os.getenv("DB_PASSWORD", "S1st3m4s018*+")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = int(os.getenv("DB_PORT", "3306"))
    db_name = os.getenv("DB_NAME", "openpentest")
    
    return pymysql.connect(
        host=db_host,
        port=db_port,
        user=db_user,
        password=db_password,
        database=db_name,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

def delete_scheduled_scans_by_status(db, user_id: str, statuses: List[str]) -> int:
    """Bulk delete scheduled scans for a user by status"""
    result = db.query(ScheduledScan).filter(
        ScheduledScan.userId == user_id,
        ScheduledScan.status.in_(statuses)
    ).delete(synchronize_session=False)
    db.commit()
    return result
