#!/usr/bin/env python3
"""
Database models and connection for OPT - OpenPenTest
Uses SQLAlchemy to connect to shared MySQL database with frontend
"""

import os
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://openpentest:S1st3m4s018*+@localhost:3306/openpentest")

# Create engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Verify connections before using
    pool_recycle=3600,   # Recycle connections after 1 hour
    echo=False           # Set to True for SQL query logging
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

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
    email = Column(String(191), unique=True, nullable=True)
    emailVerified = Column(DateTime, nullable=True)
    password = Column(String(191), nullable=True)
    image = Column(String(191), nullable=True)

    # Role & Permissions
    role = Column(String(20), nullable=False, default=UserRole.USER.value)
    organization = Column(String(191), nullable=True)
    isActive = Column(Boolean, nullable=False, default=True)

    # Limits
    maxScansPerDay = Column(Integer, nullable=True, default=10)
    canUseAI = Column(Boolean, nullable=False, default=True)

    # Timestamps
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    updatedAt = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    scans = relationship("Scan", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index('User_role_idx', 'role'),
        Index('User_organization_idx', 'organization'),
        Index('User_isActive_idx', 'isActive'),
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

    # Results
    totalVulnerabilities = Column(Integer, nullable=True)
    criticalCount = Column(Integer, nullable=True)
    highCount = Column(Integer, nullable=True)
    mediumCount = Column(Integer, nullable=True)
    lowCount = Column(Integer, nullable=True)
    infoCount = Column(Integer, nullable=True)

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
    )


# Database utilities
def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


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


def update_scan(db, scan_id: str, update_data: dict) -> Optional[Scan]:
    """Update scan record"""
    scan = get_scan_by_id(db, scan_id)
    if scan:
        for key, value in update_data.items():
            setattr(scan, key, value)
        scan.updatedAt = datetime.utcnow()
        db.commit()
        db.refresh(scan)
    return scan


def get_all_scans(db, user_id: Optional[str] = None, status: Optional[str] = None):
    """Get all scans with optional filters"""
    query = db.query(Scan)

    if user_id:
        query = query.filter(Scan.userId == user_id)

    if status:
        query = query.filter(Scan.status == status)

    return query.order_by(Scan.createdAt.desc()).all()
