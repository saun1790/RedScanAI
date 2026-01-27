#!/usr/bin/env python3
"""
RedScanAI - FastAPI Backend Server
Provides REST API for frontend to interact with security scanners
"""

import os
import sys
import json
import asyncio
import uuid
import subprocess
import signal
import re
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum

from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, HttpUrl, validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import uvicorn
from sqlalchemy.orm import Session

# Import our scanners
from owasp_auditor import OWASPAuditor
from ai_vulnerability_analyzer import AIVulnerabilityAnalyzer

# Import Celery app
from celery_app import celery_app, run_scan, cancel_scan, kill_registered_process_groups

# Import database
from database import (
    get_db, init_db, Scan as DBScan, User as DBUser,
    ScanStatus as DBScanStatus, ScheduledScan, ScheduledScanStatus,
    get_scan_by_id, create_scan as db_create_scan,
    update_scan as db_update_scan, get_all_scans,
    get_scheduled_scan_by_id, get_scheduled_scans_by_user, get_scheduled_scans_by_status,
    create_scheduled_scan, update_scheduled_scan,
    cancel_scheduled_scan, delete_scheduled_scan, delete_scheduled_scans_by_status,
    AIModelConfig, SecurityTool, get_db_connection
)
from encryption import encrypt_api_key, decrypt_api_key
from auth_jwt import get_current_user_from_token, require_admin, require_super_admin
from two_factor_auth import (
    generate_2fa_secret, generate_qr_code, verify_totp_code,
    encrypt_2fa_secret, decrypt_2fa_secret, validate_totp_code_format
)
import bcrypt

# ============================================================================
# CONFIGURATION
# ============================================================================

API_VERSION = "4.0"
API_TITLE = "RedScanAI API"
API_DESCRIPTION = "REST API for comprehensive web security auditing with AI analysis"

# Get configuration from environment
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
# Use absolute path based on the location of this file
BACKEND_DIR = Path(__file__).parent.absolute()
# Use storage/scans directory like Laravel structure
STORAGE_DIR = BACKEND_DIR.parent / "storage"
SCAN_RESULTS_DIR = Path(os.getenv("SCAN_RESULTS_DIR", str(STORAGE_DIR / "scans")))
MAX_CONCURRENT_SCANS = int(os.getenv("MAX_CONCURRENT_SCANS", "3"))
USER_MAX_ACTIVE_SCANS = int(os.getenv("USER_MAX_ACTIVE_SCANS", "5"))
# Timezone configuration (e.g., America/Bogota, UTC)
SYSTEM_TIMEZONE = os.getenv("TIMEZONE", "America/Bogota")

# Create scan results directory (with parent directories if needed)
SCAN_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Time helpers
def iso_utc(dt: Optional[datetime]):
    if not dt:
        return None
    # Treat naive datetimes as UTC (current server behavior)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat()

# ============================================================================
# AUDIT LOGGING HELPER
# ============================================================================

def log_audit(
    user_id: str,
    action_type: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    action_details: Optional[dict] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    execution_time: Optional[float] = None
):
    """
    Helper function to log audit events
    This will not raise exceptions to avoid breaking the main operation
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_logs 
            (user_id, action_type, entity_type, entity_id, action_details, success, 
             error_message, ip_address, user_agent, execution_time, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
        """, (
            user_id,
            action_type,
            entity_type,
            entity_id,
            json.dumps(action_details) if action_details else None,
            success,
            error_message,
            ip_address,
            user_agent,
            execution_time
        ))
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[WARNING] Failed to log audit event: {e}")

# ============================================================================
# MODELS
# ============================================================================

class ScanStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class AIProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    NONE = "none"

class ScanPhase(str, Enum):
    PHASE_00 = "phase_00_intelligent_detection"
    PHASE_01 = "phase_01_reconnaissance"
    PHASE_02 = "phase_02_vulnerability_scanning"
    PHASE_03 = "phase_03_injection_testing"
    PHASE_04 = "phase_04_authentication_testing"
    PHASE_05 = "phase_05_directory_enumeration"
    PHASE_06 = "phase_06_cms_detection"
    PHASE_07 = "phase_07_api_testing"
    PHASE_08 = "phase_08_advanced_tools"
    PHASE_09 = "phase_09_nuclei_scanning"
    PHASE_10 = "phase_10_ai_analysis"

class ScanRequest(BaseModel):
    target: str = Field(..., description="Target URL, domain, or IP to scan")
    phases: Optional[List[ScanPhase]] = Field(None, description="Specific phases to run (all if not specified)")
    use_ai: bool = Field(False, description="Enable AI-powered analysis")
    ai_provider: AIProvider = Field(AIProvider.NONE, description="AI provider to use")
    ai_model: Optional[str] = Field(None, description="AI model to use (e.g., gpt-4o, claude-3-opus)")
    ai_agent_id: Optional[str] = Field("passive-recon-v1", description="AI agent to use (e.g., passive-recon-v1, active-exploit-v1)")
    ai_api_key: Optional[str] = Field(None, description="API key for AI provider")
    use_exploit_agent: bool = Field(False, description="Enable AI Exploit Agent that EXECUTES real commands")
    agent_max_iterations: int = Field(5, description="Max iterations per vulnerability for exploit agent")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional scan options")
    
    @validator('target')
    def validate_target(cls, v):
        """Validate and sanitize target URL/domain/IP to prevent injection attacks"""
        if not v or not v.strip():
            raise ValueError('Target cannot be empty')
        
        v = v.strip()
        
        # Remove dangerous characters that could be used for injection
        dangerous_chars = [';', '|', '&', '`', '$', '(', ')', '<', '>', '\n', '\r']
        for char in dangerous_chars:
            if char in v:
                raise ValueError(f'Target contains invalid character: {char}')
        
        # Validate format: should be URL, domain, or IP
        # Allow http://, https://, or just domain/IP
        if v.startswith(('http://', 'https://')):
            # Validate URL format
            try:
                parsed = urlparse(v)
                if not parsed.netloc:
                    raise ValueError('Invalid URL format')
                # Note: localhost/private IP check disabled for local development
                # In production, uncomment this to prevent SSRF attacks
                # netloc = parsed.netloc.split(':')[0]
                # if netloc in ['localhost', '127.0.0.1', '0.0.0.0'] or netloc.startswith('192.168.') or netloc.startswith('10.') or netloc.startswith('172.'):
                #     raise ValueError('Scanning localhost or private IPs is not allowed for security reasons')
            except Exception as e:
                raise ValueError(f'Invalid URL format: {str(e)}')
        else:
            # Validate domain or IP format
            # Domain: letters, numbers, dots, hyphens
            # IP: numbers and dots
            if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9\-\.]+)?[a-zA-Z0-9]$', v):
                raise ValueError('Invalid domain or IP format')
            # Note: localhost/private IP check disabled for local development
            # if v in ['localhost', '127.0.0.1', '0.0.0.0'] or v.startswith('192.168.') or v.startswith('10.') or v.startswith('172.'):
            #     raise ValueError('Scanning localhost or private IPs is not allowed for security reasons')
        
        # Max length check
        if len(v) > 255:
            raise ValueError('Target exceeds maximum length of 255 characters')
        
        return v
    
    @validator('agent_max_iterations')
    def validate_iterations(cls, v):
        """Limit max iterations to prevent resource exhaustion"""
        if v < 1 or v > 20:
            raise ValueError('agent_max_iterations must be between 1 and 20')
        return v

class ScanResponse(BaseModel):
    scan_id: str
    status: ScanStatus
    target: str
    created_at: datetime
    message: str

class ScanStatusResponse(BaseModel):
    scan_id: str
    status: ScanStatus
    target: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    current_phase: Optional[str]
    progress: int  # 0-100
    total_vulnerabilities: Optional[int]
    severity_counts: Optional[dict] = None  # {critical, high, medium, low, info}
    error: Optional[str]
    is_archived: bool = False

    # Risk Scores (Dual Scoring System)
    scanner_raw_score: Optional[int] = None  # Score based on all raw scanner findings (ungrouped)
    ai_validated_score: Optional[int] = None  # Score based on AI-validated findings (only if use_ai=true)

    # Raw counts (ungrouped, from scanners)
    raw_severity_counts: Optional[dict] = None  # {critical, high, medium, low, info} - ungrouped

    # AI Validation Stats (only if use_ai=true)
    ai_validation_stats: Optional[dict] = None  # {validated_count, unvalidated_count, confirmed_counts}

    # AI fields
    use_ai: Optional[bool] = None
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    ai_agent_id: Optional[str] = None
    ai_tokens_used: Optional[int] = None
    ai_cost_usd: Optional[float] = None
    # Exploit Agent fields
    use_exploit_agent: Optional[bool] = None
    agent_max_iterations: Optional[int] = None

class VulnerabilitySummary(BaseModel):
    total: int
    critical: int
    high: int
    medium: int
    low: int
    info: int

class ScanResult(BaseModel):
    scan_id: str
    status: ScanStatus
    target: str
    created_at: datetime
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    summary: Optional[VulnerabilitySummary]
    ai_analysis_available: bool
    ai_error: Optional[dict] = None  # AI quota/billing errors
    output_dir: str

class ScheduledScanRequest(BaseModel):
    endpointId: str = Field(..., description="ID of the endpoint to scan")
    scheduledAt: datetime = Field(..., description="When to execute the scan (ISO 8601 with timezone)")
    timezone: str = Field(None, description="Timezone for the scheduled time (defaults to TIMEZONE env var)")
    targetType: Optional[str] = Field(None, description="Override endpoint target type")
    technologies: Optional[List[str]] = Field(None, description="Override endpoint technologies")
    database: Optional[str] = Field(None, description="Override endpoint database")
    deepScan: bool = Field(False, description="Enable deep scan mode with more aggressive settings")
    useAI: bool = Field(False, description="Enable AI analysis")
    aiProvider: Optional[str] = Field(None, description="AI provider to use")
    aiModel: Optional[str] = Field(None, description="AI model to use")
    aiApiKey: Optional[str] = Field(None, description="API key for AI provider")

class ScheduledScanResponse(BaseModel):
    id: str
    endpointId: str
    endpointName: Optional[str]
    endpointUrl: Optional[str]
    scheduledAt: datetime
    timezone: str
    status: str
    celeryTaskId: Optional[str]
    scanId: Optional[str]
    createdAt: datetime

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security scheme for Swagger UI
security = HTTPBearer()

# Configure OpenAPI schema to show Bearer token authentication
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=API_TITLE,
        version=API_VERSION,
        description=API_DESCRIPTION,
        routes=app.routes,
    )
    
    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your JWT token in the format: Bearer <token>"
        }
    }
    
    # Apply security globally to all endpoints
    openapi_schema["security"] = [{"bearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()
    print("✓ Database initialized and connected")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_scan_job(scan_id: str, db: Session = None) -> Dict:
    """Get scan job by ID from database"""
    # Get a database session if not provided
    if db is None:
        db = next(get_db())

    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")

    # Convert SQLAlchemy model to dict matching the old format
    return {
        "scan_id": scan.backendScanId or scan.id,
        "id": scan.id,
        "status": scan.status.lower() if hasattr(scan.status, 'lower') else scan.status,
        "target": scan.target,
        "progress": scan.progress,
        "created_at": scan.createdAt,
        "started_at": scan.startedAt,
        "completed_at": scan.completedAt,
        "current_phase": scan.currentPhase,
        "total_vulnerabilities": scan.totalVulnerabilities,
        "severity_counts": {
            "critical": scan.criticalCount or 0,
            "high": scan.highCount or 0,
            "medium": scan.mediumCount or 0,
            "low": scan.lowCount or 0,
            "info": scan.infoCount or 0,
        } if scan.totalVulnerabilities else None,
        "error": scan.error,
        "output_dir": scan.outputDir,
        "duration_seconds": scan.duration,
        "ai_analysis_available": scan.useAI and scan.status.upper() == "COMPLETED",
        "use_ai": scan.useAI,
        "ai_provider": scan.aiProvider,
        "ai_model": scan.aiModel,
        "ai_tokens_used": scan.aiTokensUsed,
        "ai_cost_usd": scan.aiCostUsd,
    }

# ============================================================================
# API ENDPOINTS
# ============================================================================
# Note: Scan execution logic has been moved to celery_app.py for better
# task management, retry logic, and distributed processing.

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": API_TITLE,
        "version": API_VERSION,
        "status": "online",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "scans": "/scans",
            "create_scan": "/scans (POST)",
            "scan_status": "/scans/{scan_id}",
            "scan_results": "/scans/{scan_id}/results"
        }
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    # Check database connection explicitly
    database_connected = False
    total_scans = 0
    active_scans_count = 0
    
    try:
        total_scans = db.query(DBScan).count()
        active_scans_count = db.query(DBScan).filter(
            DBScan.status.in_(['RUNNING', 'QUEUED'])
        ).count()
        database_connected = True
    except Exception:
        pass

    # Check Redis connection via Celery
    redis_connected = False
    active_workers = 0
    try:
        celery_stats = celery_app.control.inspect().stats()
        active_workers = len(celery_stats) if celery_stats else 0
        redis_connected = True  # If inspect() works, Redis is connected
    except Exception:
        pass

    return {
        "status": "healthy" if database_connected and redis_connected else "degraded",
        "timestamp": datetime.now().isoformat(),
        "database_connected": database_connected,
        "redis_connected": redis_connected,
        "active_scans": active_scans_count,
        "total_scans": total_scans,
        "celery_workers": active_workers
    }


@app.get("/health/metrics")
async def health_metrics():
    """Metrics focused health endpoint with Celery task insights."""
    insp = celery_app.control.inspect()

    stats = insp.stats() or {}
    active = insp.active() or {}
    reserved = insp.reserved() or {}
    scheduled = insp.scheduled() or {}

    def total_tasks(mapping):
        return sum(len(tasks) for tasks in mapping.values()) if mapping else 0

    return {
        "workers": list(stats.keys()) if stats else [],
        "active_tasks": total_tasks(active),
        "reserved_tasks": total_tasks(reserved),
        "scheduled_tasks": total_tasks(scheduled),
    }


# ============================================================================
# AI MODELS ENDPOINTS
# ============================================================================

class AIModelRequest(BaseModel):
    """Request model for creating/updating AI models"""
    providerId: str
    modelId: str
    name: str
    description: Optional[str] = None
    contextWindow: int = 128000
    costPer1kInput: float = 0
    costPer1kOutput: float = 0
    features: Optional[List[str]] = None
    isActive: bool = True
    isRecommended: bool = False


class AIModelResponse(BaseModel):
    """Response model for AI models"""
    id: str
    providerId: str
    modelId: str
    name: str
    description: Optional[str]
    contextWindow: int
    costPer1kInput: float
    costPer1kOutput: float
    features: Optional[List[str]]
    isActive: bool
    isRecommended: bool
    isBuiltIn: bool
    displayOrder: int


@app.get("/ai-models")
async def get_ai_models(
    provider_id: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    """Get all AI models, optionally filtered by provider and API key availability"""
    query = db.query(AIModelConfig)
    
    if provider_id:
        query = query.filter(AIModelConfig.providerId == provider_id)
    
    if active_only:
        query = query.filter(AIModelConfig.isActive == True)
    
    models = query.order_by(AIModelConfig.providerId, AIModelConfig.displayOrder).all()
    
    # Check which providers have API keys configured
    provider_has_key = {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "gemini": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    }
    
    # Group by provider
    providers = {}
    for model in models:
        # Skip providers without API keys when active_only is True
        if active_only and not provider_has_key.get(model.providerId, False):
            continue
            
        if model.providerId not in providers:
            providers[model.providerId] = {
                "id": model.providerId,
                "name": {
                    "openai": "OpenAI",
                    "anthropic": "Anthropic Claude",
                    "gemini": "Google Gemini"
                }.get(model.providerId, model.providerId),
                "hasApiKey": provider_has_key.get(model.providerId, False),
                "models": []
            }
        
        # Parse features from JSON string
        features = []
        if model.features:
            try:
                features = json.loads(model.features)
            except:
                features = []
        
        providers[model.providerId]["models"].append({
            "id": model.id,
            "providerId": model.providerId,
            "modelId": model.modelId,
            "name": model.name,
            "description": model.description,
            "contextWindow": model.contextWindow,
            "costPer1kInput": float(model.costPer1kInput) if model.costPer1kInput else 0,
            "costPer1kOutput": float(model.costPer1kOutput) if model.costPer1kOutput else 0,
            "features": features,
            "isActive": model.isActive,
            "isRecommended": model.isRecommended,
            "isBuiltIn": model.isBuiltIn,
            "displayOrder": model.displayOrder
        })
    
    return {
        "providers": list(providers.values()),
        "total": len(models)
    }


@app.post("/ai-models")
async def create_ai_model(
    request: AIModelRequest,
    db: Session = Depends(get_db)
):
    """Add a new AI model"""
    # Check if model already exists for this provider
    existing = db.query(AIModelConfig).filter(
        AIModelConfig.providerId == request.providerId,
        AIModelConfig.modelId == request.modelId
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Model {request.modelId} already exists for provider {request.providerId}"
        )
    
    # Get max display order for this provider
    max_order = db.query(AIModelConfig).filter(
        AIModelConfig.providerId == request.providerId
    ).count()
    
    model = AIModelConfig(
        id=str(uuid.uuid4()),
        providerId=request.providerId,
        modelId=request.modelId,
        name=request.name,
        description=request.description,
        contextWindow=request.contextWindow,
        costPer1kInput=request.costPer1kInput,
        costPer1kOutput=request.costPer1kOutput,
        features=json.dumps(request.features) if request.features else None,
        isActive=request.isActive,
        isRecommended=request.isRecommended,
        isBuiltIn=False,  # User-added models are not built-in
        displayOrder=max_order + 1
    )
    
    db.add(model)
    db.commit()
    db.refresh(model)
    
    return {
        "success": True,
        "message": f"Model {request.name} added successfully",
        "model": {
            "id": model.id,
            "providerId": model.providerId,
            "modelId": model.modelId,
            "name": model.name
        }
    }


@app.put("/ai-models/{model_id}")
async def update_ai_model(
    model_id: str,
    request: AIModelRequest,
    db: Session = Depends(get_db)
):
    """Update an AI model"""
    model = db.query(AIModelConfig).filter(AIModelConfig.id == model_id).first()
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model.name = request.name
    model.description = request.description
    model.contextWindow = request.contextWindow
    model.costPer1kInput = request.costPer1kInput
    model.costPer1kOutput = request.costPer1kOutput
    model.features = json.dumps(request.features) if request.features else None
    model.isActive = request.isActive
    model.isRecommended = request.isRecommended
    
    db.commit()
    
    return {"success": True, "message": f"Model {model.name} updated"}


@app.delete("/ai-models/{model_id}")
async def delete_ai_model(
    model_id: str,
    db: Session = Depends(get_db)
):
    """Delete an AI model (or deactivate if built-in)"""
    model = db.query(AIModelConfig).filter(AIModelConfig.id == model_id).first()
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    if model.isBuiltIn:
        # Don't delete built-in models, just deactivate
        model.isActive = False
        db.commit()
        return {"success": True, "message": f"Model {model.name} deactivated (built-in models cannot be deleted)"}
    else:
        # Delete user-added models
        db.delete(model)
        db.commit()
        return {"success": True, "message": f"Model {model.name} deleted"}


@app.post("/ai-models/{model_id}/activate")
async def activate_ai_model(
    model_id: str,
    db: Session = Depends(get_db)
):
    """Reactivate a deactivated model"""
    model = db.query(AIModelConfig).filter(AIModelConfig.id == model_id).first()
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model.isActive = True
    db.commit()
    
    return {"success": True, "message": f"Model {model.name} activated"}


@app.put("/ai-models/{model_id}/order")
async def update_model_order(
    model_id: str,
    new_order: int,
    db: Session = Depends(get_db)
):
    """Update display order of a model"""
    model = db.query(AIModelConfig).filter(AIModelConfig.id == model_id).first()
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model.displayOrder = new_order
    db.commit()
    
    return {"success": True, "message": f"Model {model.name} order updated to {new_order}"}

@app.post("/scans", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")  # Limit: 10 scan creations per minute per IP
async def create_scan(
    scan_request: ScanRequest,
    request: Request,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create and start a new security scan using Celery"""

    # Capture IP address and User-Agent for audit
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)

    # Generate scan ID (backend scan ID - UUID format)
    backend_scan_id = str(uuid.uuid4())

    # Get user from database (prefer ID, fallback to email)
    user: Optional[DBUser] = None
    if user_id:
        user = db.query(DBUser).filter(DBUser.id == user_id).first()

    if not user and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()

    if not user:
        if user_id or user_email:
            raise HTTPException(status_code=404, detail="User not found")
        # Get or create system user (for backend-initiated scans without user info)
        user = db.query(DBUser).filter(DBUser.email == "system@backend").first()
        if not user:
            from database import UserRole
            user = DBUser(
                id=str(uuid.uuid4()),
                email="system@backend",
                name="Backend System",
                role=UserRole.SUPER_ADMIN.value,
                isActive=False,  # Require admin approval
                canUseAI=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    # Get AI API key based on user's aiKeySource setting
    ai_api_key = scan_request.ai_api_key  # Use provided key if given (backward compatibility)
    if scan_request.use_ai and scan_request.ai_provider and scan_request.ai_provider != AIProvider.NONE:
        # Check if user has AI access permissions
        if not user.canUseAI:
            raise HTTPException(
                status_code=403, 
                detail="AI analysis is not permitted for this user. Contact your administrator."
            )
        
        if not user.aiAnalysisEnabled:
            raise HTTPException(
                status_code=403, 
                detail="AI analysis is disabled for this user. Contact your administrator."
            )
        
        if not ai_api_key:
            # Determine key source: 'organization' (global .env) or 'own' (user's encrypted keys)
            user_key_source = getattr(user, 'aiKeySource', 'organization')
            
            if user_key_source == 'own':
                # Use user's own encrypted keys
                encrypted_key = None
                if scan_request.ai_provider == AIProvider.OPENAI:
                    encrypted_key = getattr(user, 'ownOpenaiKey', None)
                elif scan_request.ai_provider == AIProvider.ANTHROPIC:
                    encrypted_key = getattr(user, 'ownAnthropicKey', None)
                elif scan_request.ai_provider == AIProvider.GEMINI:
                    encrypted_key = getattr(user, 'ownGeminiKey', None)
                
                if encrypted_key:
                    ai_api_key = decrypt_api_key(encrypted_key)
                
                if not ai_api_key:
                    raise HTTPException(
                        status_code=400, 
                        detail=f"You need to configure your own {scan_request.ai_provider.value} API key in Settings. Your account is set to use your own keys."
                    )
            else:
                # Use global API key from environment (organization)
                if scan_request.ai_provider == AIProvider.OPENAI:
                    ai_api_key = os.getenv("OPENAI_API_KEY")
                elif scan_request.ai_provider == AIProvider.ANTHROPIC:
                    ai_api_key = os.getenv("ANTHROPIC_API_KEY")
                elif scan_request.ai_provider == AIProvider.GEMINI:
                    ai_api_key = os.getenv("GEMINI_API_KEY")
                
                if not ai_api_key:
                    raise HTTPException(
                        status_code=400, 
                        detail=f"Global API key for {scan_request.ai_provider.value} is not configured. Contact your administrator."
                    )

    # Parse AI provider to match DB enum format
    ai_provider_db = None
    if scan_request.ai_provider and scan_request.ai_provider != AIProvider.NONE:
        ai_provider_db = scan_request.ai_provider.value.upper()

    # Limit per-user active scans (QUEUED + RUNNING)
    active_user_scans = db.query(DBScan).filter(
        DBScan.userId == user.id,
        DBScan.status.in_(['RUNNING', 'QUEUED'])
    ).count()

    if active_user_scans >= USER_MAX_ACTIVE_SCANS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Scan limit reached ({USER_MAX_ACTIVE_SCANS} active scans per user). Cancel or wait for them to complete."
        )

    # Validate monthly scan limit (maxScansPerDay is used as monthly limit)
    # -1 or None means unlimited, 0 means no scans allowed
    max_monthly = user.maxScansPerDay  # Field name is legacy, but used as monthly limit
    if max_monthly is not None and max_monthly >= 0:
        from sqlalchemy import func
        # Get first day of current month
        now = datetime.now(timezone.utc)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        scans_this_month = db.query(DBScan).filter(
            DBScan.userId == user.id,
            DBScan.createdAt >= month_start
        ).count()
        
        if scans_this_month >= max_monthly:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Monthly limit reached. You have used {scans_this_month} scans but your limit is {max_monthly}. Try next month or contact your administrator."
            )

    # Create scan in database
    scan_data = {
        "id": str(uuid.uuid4()),  # Prisma ID
        "userId": user.id,
        "backendScanId": backend_scan_id,
        "target": str(scan_request.target),
        "status": "QUEUED",
        "progress": 0,
        "useAI": scan_request.use_ai,
        "aiProvider": ai_provider_db,
        "aiModel": scan_request.ai_model,  # Set from request if provided
        "aiAgentId": scan_request.ai_agent_id or "passive-recon-v1",
        "useExploitAgent": scan_request.use_exploit_agent,
        "agentMaxIterations": scan_request.agent_max_iterations,
        # Store timestamps as UTC-aware so frontend can shift to display TZ
        "createdAt": datetime.now(timezone.utc)
    }

    # Add scan configuration from options
    if scan_request.options:
        if "target_type" in scan_request.options:
            scan_data["targetType"] = scan_request.options["target_type"]
        if "technologies" in scan_request.options:
            import json
            scan_data["technologies"] = json.dumps(scan_request.options["technologies"])
        if "database_type" in scan_request.options:
            scan_data["database"] = scan_request.options["database_type"]

    scan = db_create_scan(db, scan_data)
    # Decide whether to dispatch immediately or leave queued (1 a la vez por usuario)
    running_user_scans = db.query(DBScan).filter(
        DBScan.userId == user.id,
        DBScan.status == 'RUNNING'
    ).count()

    dispatched = False
    if running_user_scans == 0:
        # Build options with exploit agent settings
        scan_options = scan_request.options or {}
        scan_options["use_exploit_agent"] = scan_request.use_exploit_agent
        scan_options["agent_max_iterations"] = scan_request.agent_max_iterations
        scan_options["ai_model"] = scan_request.ai_model  # Pass AI model to Celery
        scan_options["ai_agent_id"] = scan_request.ai_agent_id or "passive-recon-v1"  # Pass AI agent to Celery
        
        task = run_scan.apply_async(
            args=[
                backend_scan_id,
                str(scan_request.target),
                scan_request.use_ai,
                scan_request.ai_provider.value if scan_request.ai_provider else "none",
                ai_api_key,
                scan_options
            ],
            task_id=backend_scan_id,
            queue='scans'
        )
        dispatched = True
        agent_msg = " (🤖 Exploit Agent ENABLED)" if scan_request.use_exploit_agent else ""
        print(f"[API] Scan {backend_scan_id} enqueued in Celery{agent_msg} (task_id: {task.id})")
    else:
        print(f"[API] Scan {backend_scan_id} remains queued (usuario ya tiene un scan RUNNING)")

    # AUDIT LOG: Scan created
    log_audit(
        user_id=user.id,
        action_type='scan_create',
        entity_type='scan',
        entity_id=backend_scan_id,
        action_details={
            'target': str(scan_request.target),
            'use_ai': scan_request.use_ai,
            'ai_provider': ai_provider_db,
            'use_exploit_agent': scan_request.use_exploit_agent,
            'dispatched': dispatched
        },
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )

    return ScanResponse(
        scan_id=backend_scan_id,
        status=ScanStatus.QUEUED,
        target=str(scan_request.target),
        created_at=scan.createdAt,
        message=(
            f"Scan queued y {'enviado a ejecución' if dispatched else 'esperando turno del usuario'}. "
            f"Track progress at /scans/{backend_scan_id}"
        )
    )

# Scheduled scans routes - must be BEFORE /scans/{scan_id} to avoid path parameter collision
@app.get("/scans/scheduled", response_model=List[ScheduledScanResponse])
async def list_scheduled_scans(
    user_id: Optional[str] = None,
    include_completed: bool = False,
    db: Session = Depends(get_db)
):
    """List all scheduled scans for the current user - requires user_id"""
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    scheduled_scans = get_scheduled_scans_by_user(db, user_id, include_completed)
    
    result = []
    for ss in scheduled_scans:
        endpoint = get_endpoint_by_id(db, ss.endpointId)
        result.append(ScheduledScanResponse(
            id=ss.id,
            endpointId=ss.endpointId,
            endpointName=endpoint.name if endpoint else None,
            endpointUrl=endpoint.url if endpoint else None,
            scheduledAt=ss.scheduledAt,
            timezone=ss.timezone,
            status=ss.status,
            celeryTaskId=ss.celeryTaskId,
            scanId=ss.scanId,
            createdAt=ss.createdAt
        ))
    
    return result


@app.delete("/scans/scheduled/{scheduled_id}")
async def cancel_scheduled_scan_endpoint(
    scheduled_id: str,
    request: Request,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Cancel or delete a scheduled scan - optionally filter by user_id for authorization"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    scheduled = get_scheduled_scan_by_id(db, scheduled_id)
    if not scheduled:
        raise HTTPException(status_code=404, detail="Scheduled scan not found")
    
    # Authorization check: if user_id provided, verify ownership
    if user_id and scheduled.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only manage your own scheduled scans")
    
    # If scan is completed, cancelled, or failed - delete from database
    if scheduled.status in [ScheduledScanStatus.COMPLETED.value, ScheduledScanStatus.CANCELLED.value, ScheduledScanStatus.FAILED.value]:
        from database import delete_scheduled_scan
        delete_scheduled_scan(db, scheduled_id)
        
        # AUDIT LOG: Schedule deleted
        log_audit(
            user_id=scheduled.userId,
            action_type='schedule_delete',
            entity_type='scheduled_scan',
            entity_id=scheduled_id,
            action_details={'endpoint_id': scheduled.endpointId, 'status': scheduled.status},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return {"message": "Scheduled scan deleted successfully", "deleted": True}
    
    # If scan is pending or queued - cancel it
    if scheduled.status not in [ScheduledScanStatus.PENDING.value, ScheduledScanStatus.QUEUED.value]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel scan with status: {scheduled.status}"
        )
    
    # Revoke the Celery task
    if scheduled.celeryTaskId:
        celery_app.control.revoke(scheduled.celeryTaskId, terminate=True)
    
    # Update status to cancelled
    cancel_scheduled_scan(db, scheduled_id)
    
    # AUDIT LOG: Schedule cancelled
    log_audit(
        user_id=scheduled.userId,
        action_type='schedule_cancel',
        entity_type='scheduled_scan',
        entity_id=scheduled_id,
        action_details={'endpoint_id': scheduled.endpointId, 'celery_task_id': scheduled.celeryTaskId},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {"message": "Scheduled scan cancelled successfully", "deleted": False}


@app.delete("/scans/scheduled")
async def bulk_delete_scheduled_scans(
    status: Optional[str] = None,
    force: bool = False,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Bulk delete scheduled scans by status. Defaults to terminal states if not provided."""
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    allowed_statuses = {s.value for s in ScheduledScanStatus}
    default_statuses = [
        ScheduledScanStatus.COMPLETED.value,
        ScheduledScanStatus.CANCELLED.value,
        ScheduledScanStatus.FAILED.value,
    ]

    statuses_list = [s.strip().upper() for s in status.split(",")] if status else default_statuses
    statuses_list = [s for s in statuses_list if s]

    if not statuses_list:
        statuses_list = default_statuses

    invalid = [s for s in statuses_list if s not in allowed_statuses]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status values: {', '.join(invalid)}"
        )

    non_terminal = {
        ScheduledScanStatus.PENDING.value,
        ScheduledScanStatus.QUEUED.value,
        ScheduledScanStatus.RUNNING.value,
    }

    if not force and any(s in non_terminal for s in statuses_list):
        raise HTTPException(
            status_code=400,
            detail="Force=true is required to delete PENDING/QUEUED/RUNNING items"
        )

    scheduled_items = get_scheduled_scans_by_status(db, user_id, statuses_list)
    if not scheduled_items:
        return {
            "deleted": 0,
            "revoked": 0,
            "cancelled": 0,
            "force": force,
            "statuses": statuses_list
        }

    revoked = 0
    cancelled = 0

    for ss in scheduled_items:
        # Revoke pending/queued celery tasks
        if ss.status in [ScheduledScanStatus.PENDING.value, ScheduledScanStatus.QUEUED.value] and ss.celeryTaskId:
            try:
                celery_app.control.revoke(ss.celeryTaskId, terminate=True)
                revoked += 1
            except Exception:
                pass

        # If force and running, attempt to cancel underlying scan
        if force and ss.status == ScheduledScanStatus.RUNNING.value and ss.scanId:
            try:
                cancel_scan.apply_async(args=[ss.scanId])
                cancelled += 1
            except Exception:
                pass

    deleted = delete_scheduled_scans_by_status(db, user_id, statuses_list)

    return {
        "deleted": deleted,
        "revoked": revoked,
        "cancelled": cancelled,
        "force": force,
        "statuses": statuses_list
    }


@app.get("/scans/{scan_id}/progress")
async def get_scan_progress(scan_id: str, db: Session = Depends(get_db)):
    """Get real-time progress information for a running scan"""
    import os
    import glob
    
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    # Use output dir from scan or fallback to storage/scans
    output_dir = Path(scan.outputDir) if scan.outputDir else SCAN_RESULTS_DIR / scan_id
    progress_info = {
        "scan_id": scan_id,
        "status": scan.status.value if hasattr(scan.status, 'value') else str(scan.status),
        "progress": scan.progress or 0,
        "current_phase": scan.currentPhase or "",
        "technologies": [],
        "findings_summary": {
            "generic_web": 0,
            "laravel": 0,
            "nodejs": 0,
            "wordpress": 0,
            "ssl_tls": 0,
            "total": 0
        },
        "critical_findings": [],
        "files_generated": [],

        "apis_discovered": [],
    }
    
    if not output_dir.exists():
        return progress_info
    
    # List files generated
    files = list(output_dir.glob("*.json")) + list(output_dir.glob("*.txt"))
    progress_info["files_generated"] = [f.name for f in files]
    
    # Read technology detection
    tech_file = output_dir / "technology_detection.json"
    if tech_file.exists():
        try:
            with open(tech_file, 'r') as f:
                tech_data = json.load(f)
                techs_dict = {}  # Use dict to deduplicate by normalized name
                for category, items in tech_data.get("technologies", {}).items():
                    for item in items:
                        name = item.get("name", "Unknown")
                        version = item.get("version", "")
                        
                        # Normalize: extract version from name if present (e.g., "nginx/1.20.1")
                        if "/" in name:
                            parts = name.split("/")
                            name = parts[0]
                            if not version and len(parts) > 1:
                                version = parts[1]
                        
                        # Create normalized key for deduplication (lowercase, stripped)
                        normalized_key = name.lower().strip()
                        
                        # Keep the entry with version, or first one if no version
                        if normalized_key not in techs_dict or (version and version not in techs_dict.get(normalized_key, "")):
                            if version:
                                techs_dict[normalized_key] = f"{name.capitalize()} {version}"
                            else:
                                techs_dict[normalized_key] = name.capitalize()
                
                progress_info["technologies"] = list(techs_dict.values())[:10]  # Limit to 10
        except:
            pass
    
    # Read generic web scan
    generic_file = output_dir / "generic_web_scan.json"
    if generic_file.exists():
        try:
            with open(generic_file, 'r') as f:
                data = json.load(f)
                vulns = data.get("vulnerabilities", [])
                progress_info["findings_summary"]["generic_web"] = len(vulns)
                # Get critical/high findings
                for v in vulns:
                    sev = v.get("severity", "").lower()
                    if sev in ["critical", "high"]:
                        progress_info["critical_findings"].append({
                            "title": v.get("title", v.get("type", "Unknown")),
                            "severity": sev,
                            "url": v.get("url", "")
                        })
        except:
            pass
    
    # Read Laravel scan
    laravel_file = output_dir / "laravel_scan.json"
    if laravel_file.exists():
        try:
            with open(laravel_file, 'r') as f:
                data = json.load(f)
                vulns = data.get("vulnerabilities", [])
                progress_info["findings_summary"]["laravel"] = len(vulns)
                for v in vulns:
                    sev = v.get("severity", "").lower()
                    if sev in ["critical", "high"]:
                        progress_info["critical_findings"].append({
                            "title": v.get("title", v.get("type", "Unknown")),
                            "severity": sev,
                            "url": v.get("url", "")
                        })
        except:
            pass
    
    # Read Node.js scan
    nodejs_file = output_dir / "nodejs_scan.json"
    if nodejs_file.exists():
        try:
            with open(nodejs_file, 'r') as f:
                data = json.load(f)
                vulns = data.get("vulnerabilities", [])
                progress_info["findings_summary"]["nodejs"] = len(vulns)
                for v in vulns:
                    sev = v.get("severity", "").lower()
                    if sev in ["critical", "high"]:
                        progress_info["critical_findings"].append({
                            "title": v.get("title", v.get("type", "Unknown")),
                            "severity": sev,
                            "url": v.get("url", "")
                        })
        except:
            pass
    
    # Subdomains discovery disabled - not part of current workflow
    # Enable when implementing wildcard domain scanning
    
    # Calculate total
    progress_info["findings_summary"]["total"] = sum([
        progress_info["findings_summary"]["generic_web"],
        progress_info["findings_summary"]["laravel"],
        progress_info["findings_summary"]["nodejs"],
        progress_info["findings_summary"]["wordpress"],
        progress_info["findings_summary"]["ssl_tls"],
    ])
    
    # Read active testing results
    active_testing_file = output_dir / "active_testing.json"
    active_testing_info = None
    if active_testing_file.exists():
        try:
            with open(active_testing_file, 'r') as f:
                data = json.load(f)
                active_testing_info = {
                    "forms_detected": data.get("summary", {}).get("forms_detected", 0),
                    "tests_run": data.get("summary", {}).get("tests_run", 0),
                    "vulnerabilities_found": data.get("summary", {}).get("vulnerabilities_found", 0),
                    "by_severity": data.get("summary", {}).get("by_severity", {}),
                }
                # Add active testing vulns to critical findings
                for v in data.get("results", {}).get("vulnerabilities", []):
                    sev = v.get("severity", "").lower()
                    if sev in ["critical", "high"]:
                        progress_info["critical_findings"].append({
                            "title": v.get("title", "Active Test Finding"),
                            "severity": sev,
                            "url": v.get("evidence", {}).get("url", "")
                        })
        except:
            pass
    
    progress_info["active_testing"] = active_testing_info
    
    # Limit critical findings to 10
    progress_info["critical_findings"] = progress_info["critical_findings"][:10]
    
    return progress_info


@app.get("/scans/{scan_id}", response_model=ScanStatusResponse)
async def get_scan_status(
    scan_id: str,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get status of a specific scan - optionally filter by user_id for authorization"""
    # Resolve user id from email when needed for authorization
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id

    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if resolved_user_id and scan.userId != resolved_user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only view your own scans")

    # For completed scans, recalculate severity counts from actual vulnerabilities
    severity_counts = {
        "critical": scan.criticalCount or 0,
        "high": scan.highCount or 0,
        "medium": scan.mediumCount or 0,
        "low": scan.lowCount or 0,
        "info": scan.infoCount or 0
    }
    total_vulnerabilities = scan.totalVulnerabilities

    if scan.status and scan.status.upper() == "COMPLETED":
        try:
            from vulnerability_enhancer import enhance_vulnerability_list
            from pathlib import Path
            import json

            # Load vulnerabilities from scan output directory
            output_dir = Path(scan.outputDir) if scan.outputDir else Path("scans") / scan_id
            if output_dir.exists():
                all_vulns = []
                # Only read the final_vulnerabilities.json file to avoid counting duplicates
                final_vulns_file = output_dir / "final_vulnerabilities.json"
                if final_vulns_file.exists():
                    try:
                        with open(final_vulns_file, 'r') as f:
                            data = json.load(f)
                            if "vulnerabilities" in data:
                                all_vulns = data["vulnerabilities"]
                            elif isinstance(data, list):
                                all_vulns = data
                    except:
                        pass

                # Enhance, group, and count
                if all_vulns:
                    from vulnerability_deduplicator import group_by_type
                    all_vulns = enhance_vulnerability_list(all_vulns, scan.target)
                    # Group similar vulnerabilities to avoid duplicates
                    all_vulns = group_by_type(all_vulns)
                    severity_counts = {
                        "critical": len([v for v in all_vulns if v.get('severity', '').upper() == 'CRITICAL']),
                        "high": len([v for v in all_vulns if v.get('severity', '').upper() == 'HIGH']),
                        "medium": len([v for v in all_vulns if v.get('severity', '').upper() == 'MEDIUM']),
                        "low": len([v for v in all_vulns if v.get('severity', '').upper() == 'LOW']),
                        "info": len([v for v in all_vulns if v.get('severity', '').upper() == 'INFO']),
                    }
                    total_vulnerabilities = len(all_vulns)
        except Exception as e:
            # Fallback to database counts if recalculation fails
            print(f"Warning: Failed to recalculate severity counts: {e}")
            pass

    # Prepare raw severity counts (ungrouped)
    # Backward compatibility: use getattr to safely access new fields
    raw_severity_counts = None
    if hasattr(scan, 'rawCriticalCount') and (scan.rawCriticalCount is not None or getattr(scan, 'rawHighCount', None) is not None):
        raw_severity_counts = {
            "critical": getattr(scan, 'rawCriticalCount', 0) or 0,
            "high": getattr(scan, 'rawHighCount', 0) or 0,
            "medium": getattr(scan, 'rawMediumCount', 0) or 0,
            "low": getattr(scan, 'rawLowCount', 0) or 0,
            "info": getattr(scan, 'rawInfoCount', 0) or 0
        }

    # Prepare AI validation stats (only if AI was used)
    # Backward compatibility: use getattr to safely access new fields
    ai_validation_stats = None
    if scan.useAI and hasattr(scan, 'aiValidatedCount') and scan.aiValidatedCount is not None:
        ai_validation_stats = {
            "validated_count": getattr(scan, 'aiValidatedCount', 0) or 0,
            "unvalidated_count": getattr(scan, 'aiUnvalidatedCount', 0) or 0,
            "confirmed_counts": {
                "critical": getattr(scan, 'aiConfirmedCritical', 0) or 0,
                "high": getattr(scan, 'aiConfirmedHigh', 0) or 0,
                "medium": getattr(scan, 'aiConfirmedMedium', 0) or 0,
                "low": getattr(scan, 'aiConfirmedLow', 0) or 0
            }
        }

    return ScanStatusResponse(
        scan_id=scan.backendScanId or scan.id,
        status=scan.status.lower() if hasattr(scan.status, 'lower') else scan.status,
        target=scan.target,
        created_at=scan.createdAt,
        started_at=scan.startedAt,
        completed_at=scan.completedAt,
        current_phase=scan.currentPhase,
        progress=scan.progress,
        total_vulnerabilities=total_vulnerabilities,
        severity_counts=severity_counts,
        error=scan.error,
        is_archived=bool(scan.isArchived),

        # Risk Scores (backward compatible)
        scanner_raw_score=getattr(scan, 'scannerRawScore', None),
        ai_validated_score=getattr(scan, 'aiValidatedScore', None) if scan.useAI else None,
        raw_severity_counts=raw_severity_counts,
        ai_validation_stats=ai_validation_stats,

        # AI fields
        use_ai=scan.useAI,
        ai_provider=scan.aiProvider,
        ai_model=scan.aiModel,
        ai_agent_id=scan.aiAgentId,
        ai_tokens_used=scan.aiTokensUsed,
        ai_cost_usd=scan.aiCostUsd,
        use_exploit_agent=scan.useExploitAgent,
        agent_max_iterations=scan.agentMaxIterations
    )

@app.get("/scans/{scan_id}/results")
async def get_scan_results(
    scan_id: str,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get detailed results of a completed scan - optionally filter by user_id/email for authorization"""
    from vulnerability_enhancer import enhance_vulnerability_list

    # Resolve user id from email when needed for authorization
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id

    # Get scan from database or check disk
    scan = get_scan_by_id(db, scan_id)
    
    # Authorization check: if user_id provided and scan exists, verify ownership
    if scan and resolved_user_id and scan.userId != resolved_user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only view your own scan results")

    # Determine output directory
    if scan:
        # Check status if we have the scan
        current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
        if current_status not in ["COMPLETED", "FAILED"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Scan is {current_status}. Results only available for completed scans."
            )
        # Handle relative paths by prepending BACKEND_DIR
        if scan.outputDir:
            output_path = Path(scan.outputDir)
            output_dir = output_path if output_path.is_absolute() else BACKEND_DIR / output_path
        else:
            output_dir = SCAN_RESULTS_DIR / (scan.backendScanId or scan.id)
    else:
        # Scan not in database, try to find it on disk (old scans)
        output_dir = SCAN_RESULTS_DIR / scan_id

    # Check if scan results exist on disk
    if not output_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan results not found for scan ID: {scan_id}"
        )

    # Collect all JSON results
    results = {
        "scan_id": scan_id,
        "status": (scan.status.lower() if hasattr(scan.status, 'lower') else scan.status) if scan else "completed",
        "target": scan.target if scan else "Unknown",
        "created_at": iso_utc(scan.createdAt) if scan else None,
        "completed_at": iso_utc(scan.completedAt) if scan else None,
        "duration_seconds": scan.duration if scan and scan.duration else None,
        "summary": {
            "total": scan.totalVulnerabilities or 0,
            "critical": scan.criticalCount or 0,
            "high": scan.highCount or 0,
            "medium": scan.mediumCount or 0,
            "low": scan.lowCount or 0,
            "info": scan.infoCount or 0
        } if scan else None,
        "ai_analysis_available": scan.useAI if scan else False,
        "vulnerabilities": [],
        "ai_analysis": None
    }

    # Load AI analysis if available (check both old and new file names)
    ai_files = [
        output_dir / "ai_analysis.json",  # New enhanced AI analyzer
        output_dir / "ai_vulnerability_analysis.json"  # Legacy analyzer
    ]
    for ai_file in ai_files:
        if ai_file.exists():
            try:
                with open(ai_file, 'r') as f:
                    ai_data = json.load(f)
                    results["ai_analysis"] = ai_data
                    results["ai_analysis_available"] = True
                    break  # Use first found
            except:
                pass

    final_report = output_dir / "final_vulnerabilities.json"
    if final_report.exists():
        try:
            with open(final_report, "r") as f:
                data = json.load(f)
                results["vulnerabilities"].extend(data.get("vulnerabilities", []))
                # Check for AI error in the report
                if "ai_error" in data:
                    results["ai_error"] = data["ai_error"]
        except Exception:
            pass
    else:
        # Legacy path: load vulnerabilities from individual scanner JSON outputs
        json_files = list(output_dir.glob("*.json"))
        for json_file in json_files:
            if json_file.name == "ai_vulnerability_analysis.json":
                continue

            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                    if "vulnerabilities" in data:
                        results["vulnerabilities"].extend(data["vulnerabilities"])
            except:
                continue

    # Enhance all vulnerabilities with recommendations and testing commands
    if results["vulnerabilities"]:
        target_url = results.get("target", "")
        results["vulnerabilities"] = enhance_vulnerability_list(results["vulnerabilities"], target_url)

        # Group similar vulnerabilities together (e.g., multiple "exposed backup file" findings)
        from vulnerability_deduplicator import group_by_type
        results["vulnerabilities"] = group_by_type(results["vulnerabilities"])

        # Sort by severity (CRITICAL > HIGH > MEDIUM > LOW > INFO)
        # Note: group_by_type already sorts, but we keep this for consistency
        severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3, 'INFO': 4}
        results["vulnerabilities"] = sorted(
            results["vulnerabilities"],
            key=lambda v: severity_order.get(v.get('severity', 'INFO').upper(), 5)
        )

        # Recalculate summary counts from actual vulnerabilities (database may be stale)
        recalculated_counts = {
            'critical': len([v for v in results["vulnerabilities"] if v.get('severity', '').upper() == 'CRITICAL']),
            'high': len([v for v in results["vulnerabilities"] if v.get('severity', '').upper() == 'HIGH']),
            'medium': len([v for v in results["vulnerabilities"] if v.get('severity', '').upper() == 'MEDIUM']),
            'low': len([v for v in results["vulnerabilities"] if v.get('severity', '').upper() == 'LOW']),
            'info': len([v for v in results["vulnerabilities"] if v.get('severity', '').upper() == 'INFO']),
        }

        results["summary"] = {
            "total": len(results["vulnerabilities"]),
            "critical": recalculated_counts['critical'],
            "high": recalculated_counts['high'],
            "medium": recalculated_counts['medium'],
            "low": recalculated_counts['low'],
            "info": recalculated_counts['info']
        }

    return results

@app.get("/scans")
async def list_scans(
    limit: int = 50, 
    status: Optional[ScanStatus] = None, 
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    include_archived: bool = False,
    db: Session = Depends(get_db)
):
    """List scans with optional filtering by status and user info"""
    # Build query
    query = db.query(DBScan)

    # Resolve user by email when id is missing or invalid
    if user_email:
        # If user_id was provided but does not exist, fallback to email
        if user_id:
            exists = db.query(DBUser.id).filter(DBUser.id == user_id).first()
            if not exists:
                user_id = None
        if not user_id:
            user = db.query(DBUser).filter(DBUser.email == user_email).first()
            if user:
                user_id = user.id

    # Filter by user_id if provided (for regular users)
    # SUPER_ADMIN can see all scans by not providing user_id
    if user_id:
        query = query.filter(DBScan.userId == user_id)

    # Filter by status if provided
    if status:
        query = query.filter(DBScan.status == status.value.upper())

    # Hide archived items unless explicitly requested
    if not include_archived:
        query = query.filter(DBScan.isArchived == False)

    # Get total before limiting
    total = query.count()

    # Sort by created_at descending and limit
    scans = query.order_by(DBScan.createdAt.desc()).limit(limit).all()

    # Return simplified view
    return {
        "total": total,
        "filtered": len(scans),
        "scans": [
            {
                "scan_id": s.backendScanId or s.id,
                "target": s.target,
                "status": s.status.lower() if hasattr(s.status, 'lower') else s.status,
                "created_at": iso_utc(s.createdAt),
                "started_at": iso_utc(s.startedAt),
                "completed_at": iso_utc(s.completedAt),
                "current_phase": s.currentPhase,
                "progress": s.progress,
                "total_vulnerabilities": s.totalVulnerabilities,
                "severity_counts": {
                    "critical": s.criticalCount or 0,
                    "high": s.highCount or 0,
                    "medium": s.mediumCount or 0,
                    "low": s.lowCount or 0,
                    "info": s.infoCount or 0,
                },
                "duration_seconds": s.duration,
                "error": s.error,
                "output_dir": s.outputDir,
                "use_ai": s.useAI or False,
                "ai_provider": s.aiProvider,
                "ai_model": s.aiModel,
                "is_archived": bool(s.isArchived),
            }
            for s in scans
        ]
    }

@app.delete("/scans/{scan_id}")
async def delete_scan(
    scan_id: str,
    request: Request,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Delete a scan and its results - optionally filter by user_id/email for authorization"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    # Resolve user id from email when needed for authorization
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id
    
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if resolved_user_id and scan.userId != resolved_user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only delete your own scans")

    # Can't delete running scans
    if scan.status.upper() == "RUNNING":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a running scan. Cancel it first."
        )

    # Delete output directory (handle relative paths)
    if scan.outputDir:
        output_path = Path(scan.outputDir)
        output_dir = output_path if output_path.is_absolute() else BACKEND_DIR / output_path
    else:
        output_dir = SCAN_RESULTS_DIR / (scan.backendScanId or scan.id)
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)

    # Delete from database
    db.delete(scan)
    db.commit()

    # AUDIT LOG: Scan deleted
    log_audit(
        user_id=scan.userId,
        action_type='scan_delete',
        entity_type='scan',
        entity_id=scan_id,
        action_details={'target': scan.target, 'output_dir': str(output_dir)},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )

    return {"message": f"Scan {scan_id} deleted successfully"}


@app.post("/scans/{scan_id}/archive")
async def archive_scan(
    scan_id: str,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Soft-archive a scan so it disappears from listings without removing data"""
    # Resolve user id from email when provided
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id

    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")

    # Authorization check
    if resolved_user_id and scan.userId != resolved_user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only archive your own scans")

    current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
    if current_status in ["RUNNING", "QUEUED"]:
        raise HTTPException(status_code=400, detail="Cannot archive an active scan. Cancel it first.")

    if scan.isArchived:
        return {"message": "Scan already archived", "scan_id": scan.backendScanId or scan.id, "archived": True}

    scan.isArchived = True
    db.commit()

    return {"message": "Scan archived", "scan_id": scan.backendScanId or scan.id, "archived": True}


@app.post("/scans/{scan_id}/restore")
async def restore_scan(
    scan_id: str,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Unarchive a scan so it becomes visible again"""
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id

    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")

    if resolved_user_id and scan.userId != resolved_user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only restore your own scans")

    if not scan.isArchived:
        return {"message": "Scan is already active", "scan_id": scan.backendScanId or scan.id, "archived": False}

    scan.isArchived = False
    db.commit()

    return {"message": "Scan restored", "scan_id": scan.backendScanId or scan.id, "archived": False}

@app.post("/scans/{scan_id}/cancel")
async def cancel_scan_endpoint(
    scan_id: str, 
    request: Request,
    user_id: Optional[str] = None, 
    db: Session = Depends(get_db)
):
    """Cancel a running or queued scan using Celery revoke - optionally filter by user_id for authorization"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if user_id and scan.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only cancel your own scans")

    backend_id = scan.backendScanId or scan.id

    # Can only cancel running or queued scans; make idempotent for terminal states
    current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
    if current_status in ["CANCELLED", "FAILED", "COMPLETED"]:
        return {
            "message": f"Scan {scan_id} already in terminal status {current_status}",
            "scan_id": backend_id,
            "status": current_status,
        }

    if current_status not in ["RUNNING", "QUEUED"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel a scan with status: {current_status}"
        )

    # Best effort: kill any registered child process groups even if worker died
    killed = kill_registered_process_groups(backend_id, reason="api_cancel", sig=signal.SIGTERM, force_after=1.5)

    # Revoke the Celery task (terminate=True will kill the worker if already running)
    celery_app.control.revoke(
        backend_id,
        terminate=True,
        signal='SIGTERM'  # Graceful termination
    )

    print(f"[!] Revoked Celery task {backend_id}", flush=True)

    # Mark as cancelled in database
    db_update_scan(db, scan_id, {
        "status": "CANCELLED",
        "completedAt": datetime.now(),
        "error": "Scan cancelled by user"
    })

    # If this scan was created from a scheduled scan, also mark the scheduled item as cancelled
    try:
        scheduled = db.query(ScheduledScan).filter(ScheduledScan.scanId == scan_id).first()
        if scheduled:
            update_scheduled_scan(db, scheduled.id, {
                "status": ScheduledScanStatus.CANCELLED.value,
                "error": "Scan cancelled by user"
            })
    except Exception:
        # Best-effort: avoid blocking cancellation if scheduled lookup fails
        pass

    # AUDIT LOG: Scan cancelled
    log_audit(
        user_id=scan.userId,
        action_type='scan_cancel',
        entity_type='scan',
        entity_id=scan_id,
        action_details={'target': scan.target, 'backend_id': backend_id},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )

    print(f"[!] Scan {scan_id} cancelled by user", flush=True)

    return {
        "message": f"Scan {scan_id} cancelled successfully",
        "scan_id": backend_id,
        "status": "CANCELLED",
        "killed_process_groups": killed
    }

@app.get("/scans/{scan_id}/download/{file_type}")
async def download_scan_report(scan_id: str, file_type: str, request: Request, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Download scan report in specified format - optionally filter by user_id for authorization"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if user_id and scan.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only download your own scan reports")

    current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
    if current_status != "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scan must be completed before downloading reports"
        )

    # Handle relative paths by prepending BACKEND_DIR
    if scan.outputDir:
        output_path = Path(scan.outputDir)
        output_dir = output_path if output_path.is_absolute() else BACKEND_DIR / output_path
    else:
        output_dir = SCAN_RESULTS_DIR / (scan.backendScanId or scan.id)

    # Map file types to actual files
    file_map = {
        "json": "ai_vulnerability_analysis.json",
        "summary": "AI_ANALYSIS_SUMMARY.txt",
        "html": "audit_summary.html",
    }

    if file_type not in file_map:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Choose from: {list(file_map.keys())}")

    file_path = output_dir / file_map[file_type]

    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Report file not found: {file_map[file_type]}")

    # AUDIT LOG: Report downloaded
    log_audit(
        user_id=scan.userId,
        action_type='report_download',
        entity_type='scan',
        entity_id=scan_id,
        action_details={'file_type': file_type, 'target': scan.target},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )

    return FileResponse(
        path=file_path,
        filename=f"scan_{scan_id}_{file_type}.{file_path.suffix.lstrip('.')}",
        media_type="application/octet-stream"
    )

@app.post("/scans/{scan_id}/export-pdf")
async def export_scan_pdf(scan_id: str, request: Request, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Generate and download PDF report for a completed scan - optionally filter by user_id for authorization"""
    from pdf_report_generator import generate_pdf_report
    from vulnerability_enhancer import enhance_vulnerability_list
    from fastapi.responses import StreamingResponse

    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)

    # Get scan from database or check disk
    scan = get_scan_by_id(db, scan_id)
    
    # Authorization check: if user_id provided and scan exists, verify ownership
    if scan and user_id and scan.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only export your own scan reports")

    # Check status if we have the scan in database
    if scan:
        current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
        if current_status != "COMPLETED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Scan must be completed before exporting PDF"
            )
        # Handle relative paths by prepending BACKEND_DIR
        if scan.outputDir:
            output_path = Path(scan.outputDir)
            output_dir = output_path if output_path.is_absolute() else BACKEND_DIR / output_path
        else:
            output_dir = SCAN_RESULTS_DIR / (scan.backendScanId or scan.id)
    else:
        # Scan not in database, try to find it on disk (old scans)
        output_dir = SCAN_RESULTS_DIR / scan_id

    # Load scan results
    if not output_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scan results not found for scan ID: {scan_id}"
        )

    # Collect all vulnerabilities from all JSON files
    all_vulnerabilities = []

    # Load AI analysis if available
    ai_file = output_dir / "ai_vulnerability_analysis.json"
    if ai_file.exists():
        try:
            with open(ai_file, 'r') as f:
                ai_data = json.load(f)
                if "vulnerabilities" in ai_data:
                    all_vulnerabilities.extend(ai_data["vulnerabilities"])
        except:
            pass

    # Load other vulnerability files
    json_files = list(output_dir.glob("*.json"))
    for json_file in json_files:
        if json_file.name == "ai_vulnerability_analysis.json":
            continue
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
                if "vulnerabilities" in data:
                    all_vulnerabilities.extend(data["vulnerabilities"])
        except:
            continue

    # If no vulnerabilities found, try to get from results file
    if not all_vulnerabilities:
        results_file = output_dir / "ai_vulnerability_analysis.json"
        if not results_file.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scan results not found"
            )
        try:
            with open(results_file, 'r') as f:
                scan_results = json.load(f)
                all_vulnerabilities = scan_results.get('vulnerabilities', [])
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to load scan results: {str(e)}"
            )

    # Enhance vulnerabilities with recommendations and testing commands
    # Pass the target URL so testing commands use the actual domain
    target_url = scan.target if scan else None
    enhanced_vulnerabilities = enhance_vulnerability_list(all_vulnerabilities, target_url)

    # Prepare scan data for PDF generation
    scan_data = {
        'scan_id': scan_id,
        'target': target_url or 'N/A',
        'status': scan.status if scan else 'completed',
        'created_at': iso_utc(scan.createdAt) if scan and scan.createdAt else iso_utc(datetime.now(timezone.utc)),
        'completed_at': iso_utc(scan.completedAt) if scan and scan.completedAt else None,
        'vulnerabilities': enhanced_vulnerabilities,
        'metadata': {}
    }

    try:
        # Generate PDF
        pdf_buffer = generate_pdf_report(scan_data)

        # AUDIT LOG: PDF exported
        log_audit(
            user_id=scan.userId if scan else 'unknown',
            action_type='report_export_pdf',
            entity_type='scan',
            entity_id=scan_id,
            action_details={'target': scan.target if scan else 'unknown'},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )

        # Return as streaming response
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=security-report-{scan_id}.pdf"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}"
        )

@app.post("/reports/export-consolidated-pdf")
async def export_consolidated_report_pdf(report_data: dict):
    """Generate and download consolidated PDF report with summary statistics"""
    from pdf_report_generator import generate_consolidated_pdf_report
    from fastapi.responses import StreamingResponse

    try:
        # Generate consolidated PDF from summary data
        pdf_buffer = generate_consolidated_pdf_report(report_data)

        # Get time range for filename
        time_range = report_data.get('time_range', 'all')
        filename = f"consolidated-security-report-{time_range}.pdf"

        # Return as streaming response
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate consolidated PDF: {str(e)}"
        )

@app.get("/tools/status")
async def get_tools_status(db = Depends(get_db)):
    """Get status of installed security tools from database"""
    import shutil
    import os
    
    # Get venv bin path for Python tools
    script_dir = os.path.dirname(os.path.abspath(__file__))
    venv_bin = os.path.join(script_dir, 'venv', 'bin')
    
    try:
        tools = db.query(SecurityTool).filter(SecurityTool.isActive == True).all()
        
        status = {}
        for tool in tools:
            cmd = tool.command
            tool_path = shutil.which(cmd)
            
            # Check venv if not found in system and it's a venv tool
            if not tool_path and tool.installLocation == 'venv':
                venv_tool_path = os.path.join(venv_bin, cmd)
                if os.path.isfile(venv_tool_path) and os.access(venv_tool_path, os.X_OK):
                    tool_path = venv_tool_path
            
            status[cmd] = tool_path is not None
        
        return {
            "tools": status,
            "total": len(tools),
            "installed": sum(status.values()),
            "missing": len(tools) - sum(status.values())
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/tools/versions")
async def get_tools_versions(db = Depends(get_db)):
    """Get installed security tools with their versions from database"""
    import shutil
    import re
    import os
    from datetime import datetime

    # Get venv bin path
    script_dir = os.path.dirname(os.path.abspath(__file__))
    venv_bin = os.path.join(script_dir, 'venv', 'bin')
    
    # Additional paths to search for tools
    EXTRA_PATHS = ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/go/bin")]
    
    def find_tool(cmd: str, install_location: str) -> str | None:
        """Find tool in PATH, venv, or common install locations"""
        # First try shutil.which
        tool_path = shutil.which(cmd)
        if tool_path:
            return tool_path
        
        # Check venv for Python tools
        if install_location == 'venv':
            venv_path = os.path.join(venv_bin, cmd)
            if os.path.isfile(venv_path) and os.access(venv_path, os.X_OK):
                return venv_path
        
        # Check extra paths
        for path in EXTRA_PATHS:
            full_path = os.path.join(path, cmd)
            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                return full_path
        
        return None

    try:
        tools = db.query(SecurityTool).filter(SecurityTool.isActive == True).order_by(SecurityTool.displayOrder).all()
        
        results = []
        
        for tool in tools:
            tool_path = find_tool(tool.command, tool.installLocation)
            installed = tool_path is not None
            version = None
            
            if installed and tool.versionArgs and tool.versionPattern:
                try:
                    # Parse version args (handle space-separated args)
                    version_args = tool.versionArgs.split() if tool.versionArgs else ['--version']
                    result = subprocess.run(
                        [tool_path] + version_args,
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    output = result.stdout + result.stderr
                    match = re.search(tool.versionPattern, output)
                    if match:
                        version = match.group(1)
                except Exception:
                    pass
            
            # Update database with current status
            tool.isInstalled = installed
            tool.installedVersion = version
            tool.lastChecked = datetime.utcnow()
            
            # Parse OWASP categories from JSON
            owasp = []
            if tool.owaspCategories:
                try:
                    owasp = json.loads(tool.owaspCategories) if isinstance(tool.owaspCategories, str) else tool.owaspCategories
                except:
                    owasp = []
            
            results.append({
                "name": tool.name,
                "command": tool.command,
                "description": tool.description,
                "category": tool.category,
                "website": tool.website,
                "purpose": tool.purpose,
                "installed": installed,
                "version": version,
                "github": tool.githubRepo,
                "isRequired": tool.isRequired,
                "installLocation": tool.installLocation if installed else None,
                "owaspCategories": owasp
            })
        
        db.commit()
        
        return {"tools": results}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/tools/check-updates")
async def check_tools_updates(db = Depends(get_db)):
    """Check GitHub for latest versions of security tools from database"""
    import httpx
    import re
    from datetime import datetime
    
    # Get tools from database that have GitHub repos
    tools = db.query(SecurityTool).filter(
        SecurityTool.isActive == True,
        SecurityTool.githubRepo != None,
        SecurityTool.githubRepo != ''
    ).all()
    
    results = {}
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        for tool in tools:
            if not tool.githubRepo:
                continue
                
            try:
                # Get latest release from GitHub API
                url = f"https://api.github.com/repos/{tool.githubRepo}/releases/latest"
                response = await client.get(url, headers={"Accept": "application/vnd.github.v3+json"})
                
                pattern = tool.versionPattern or r"v?(\d+\.\d+(?:\.\d+)?)"
                
                if response.status_code == 200:
                    data = response.json()
                    tag_name = data.get("tag_name", "")
                    match = re.search(pattern, tag_name)
                    latest_version = match.group(1) if match else tag_name.lstrip("v")
                    
                    # Update latestVersion in database
                    tool.latestVersion = latest_version
                    tool.lastChecked = datetime.utcnow()
                    
                    results[tool.name] = {
                        "latest_version": latest_version,
                        "installed_version": tool.installedVersion,
                        "tag": tag_name,
                        "url": data.get("html_url", ""),
                        "published_at": data.get("published_at", ""),
                        "update_available": (
                            tool.installedVersion and 
                            latest_version != tool.installedVersion
                        )
                    }
                elif response.status_code == 404:
                    # Try tags instead of releases (some repos don't use releases)
                    tags_url = f"https://api.github.com/repos/{tool.githubRepo}/tags"
                    tags_response = await client.get(tags_url, headers={"Accept": "application/vnd.github.v3+json"})
                    if tags_response.status_code == 200:
                        tags = tags_response.json()
                        if tags:
                            tag_name = tags[0].get("name", "")
                            match = re.search(pattern, tag_name)
                            latest_version = match.group(1) if match else tag_name.lstrip("v")
                            
                            tool.latestVersion = latest_version
                            tool.lastChecked = datetime.utcnow()
                            
                            results[tool.name] = {
                                "latest_version": latest_version,
                                "installed_version": tool.installedVersion,
                                "tag": tag_name,
                                "url": f"https://github.com/{tool.githubRepo}/releases/tag/{tag_name}",
                                "published_at": None,
                                "update_available": (
                                    tool.installedVersion and 
                                    latest_version != tool.installedVersion
                                )
                            }
                else:
                    results[tool.name] = {"error": f"GitHub API returned {response.status_code}"}
            except Exception as e:
                results[tool.name] = {"error": str(e)}
    
    db.commit()
    
    return {"updates": results}


@app.get("/ai/versions")
async def get_ai_versions():
    """Get AI model versions - current configured vs latest available"""
    import httpx
    
    results = []
    
    # OpenAI - Check configured model and latest available
    openai_key = os.getenv("OPENAI_API_KEY")
    openai_model = os.getenv("OPENAI_MODEL", "gpt-5.2")
    if openai_key:
        ai_info = {
            "name": "OpenAI",
            "installed": True,
            "version": openai_model,
            "website": "https://platform.openai.com/docs/models",
            "latest_models": []
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {openai_key}"}
                )
                if response.status_code == 200:
                    data = response.json()
                    all_models = [m["id"] for m in data.get("data", [])]
                    # Get latest GPT models
                    gpt5 = sorted([m for m in all_models if 'gpt-5' in m.lower()], reverse=True)
                    gpt4 = sorted([m for m in all_models if 'gpt-4o' in m.lower() and 'mini' not in m.lower()], reverse=True)
                    o_models = sorted([m for m in all_models if m.startswith('o1') or m.startswith('o3')], reverse=True)
                    
                    ai_info["latest_models"] = (gpt5[:2] + gpt4[:2] + o_models[:2])[:5]
                    # Determine if there's a newer model
                    if gpt5 and openai_model in gpt5:
                        idx = gpt5.index(openai_model)
                        if idx > 0:
                            ai_info["latest_version"] = gpt5[0]
                    elif gpt5:
                        ai_info["latest_version"] = gpt5[0]
        except Exception:
            pass
        results.append(ai_info)
    else:
        results.append({"name": "OpenAI", "installed": False, "version": None})
    
    # Anthropic - Check configured model and latest
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    # Known Anthropic models in order (newest first) - Anthropic doesn't have a models API
    anthropic_models = [
        "claude-sonnet-4-20250514",
        "claude-3.5-sonnet-20241022", 
        "claude-3-opus-20240229",
        "claude-3-sonnet-20240229",
        "claude-3-haiku-20240307"
    ]
    if anthropic_key:
        ai_info = {
            "name": "Anthropic",
            "installed": True,
            "version": anthropic_model,
            "website": "https://docs.anthropic.com/en/docs/about-claude/models",
            "latest_models": anthropic_models[:3]
        }
        # Check if configured model is the latest
        if anthropic_model in anthropic_models:
            idx = anthropic_models.index(anthropic_model)
            if idx > 0:
                ai_info["latest_version"] = anthropic_models[0]
        results.append(ai_info)
    else:
        results.append({"name": "Anthropic", "installed": False, "version": None})
    
    # Google Gemini
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    if gemini_key:
        ai_info = {
            "name": "Google Gemini",
            "installed": True,
            "version": gemini_model,
            "website": "https://ai.google.dev/gemini-api/docs/models/gemini",
            "latest_models": []
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}"
                )
                if response.status_code == 200:
                    data = response.json()
                    models = [m.get("name", "").replace("models/", "") for m in data.get("models", [])]
                    gemini_models = sorted([m for m in models if "gemini" in m.lower() and "exp" not in m.lower()], reverse=True)
                    ai_info["latest_models"] = gemini_models[:5]
                    # Check for newer version
                    if gemini_models and gemini_model not in gemini_models[:1]:
                        ai_info["latest_version"] = gemini_models[0]
        except Exception:
            pass
        results.append(ai_info)
    else:
        results.append({"name": "Google Gemini", "installed": False, "version": None})
    
    return {"tools": results}


@app.get("/ai/check-updates")
async def check_ai_updates(db: Session = Depends(get_db)):
    """Check for newer AI model versions and find models not in our DB"""
    import httpx
    
    # Get models already in our database
    existing_models = db.query(AIModelConfig).filter(AIModelConfig.isActive == True).all()
    existing_model_ids = {m.modelId.lower() for m in existing_models}
    
    results = {}
    
    # OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {openai_key}"}
                )
                if response.status_code == 200:
                    data = response.json()
                    all_models = [m["id"] for m in data.get("data", [])]
                    # Filter interesting models (gpt-5, gpt-4, o1, o3, o4)
                    interesting = [m for m in all_models if any(x in m.lower() for x in ['gpt-5', 'gpt-4', 'o1', 'o3', 'o4'])]
                    interesting = sorted(interesting, reverse=True)
                    # Find models NOT in our database
                    new_models = [m for m in interesting if m.lower() not in existing_model_ids]
                    results["OpenAI"] = {
                        "latest_version": interesting[0] if interesting else None,
                        "url": "https://platform.openai.com/docs/models",
                        "all_available": interesting[:10],
                        "new_models": new_models[:10],  # Models not in DB
                        "new_count": len(new_models)
                    }
        except Exception as e:
            results["OpenAI"] = {"error": str(e)}
    
    # Anthropic - check against our DB
    anthropic_models = [
        "claude-opus-4-5-20250929",
        "claude-sonnet-4-5-20250929",
        "claude-haiku-4-5-20250929",
        "claude-sonnet-4-20250514",
        "claude-3-5-sonnet-20241022",
        "claude-3-opus-20240229"
    ]
    new_anthropic = [m for m in anthropic_models if m.lower() not in existing_model_ids]
    results["Anthropic"] = {
        "latest_version": "claude-opus-4-5-20250929",
        "url": "https://docs.anthropic.com/en/docs/about-claude/models",
        "all_available": anthropic_models,
        "new_models": new_anthropic[:10],
        "new_count": len(new_anthropic)
    }
    
    # Gemini
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if gemini_key:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}"
                )
                if response.status_code == 200:
                    data = response.json()
                    models = [m.get("name", "").replace("models/", "") for m in data.get("models", [])]
                    gemini_models = sorted([m for m in models if "gemini" in m.lower()], reverse=True)
                    new_gemini = [m for m in gemini_models if m.lower() not in existing_model_ids]
                    results["Google Gemini"] = {
                        "latest_version": gemini_models[0] if gemini_models else None,
                        "url": "https://ai.google.dev/gemini-api/docs/models/gemini",
                        "all_available": gemini_models[:10],
                        "new_models": new_gemini[:10],
                        "new_count": len(new_gemini)
                    }
        except Exception as e:
            results["Google Gemini"] = {"error": str(e)}
    else:
        # No API key, return known models
        gemini_known = ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"]
        new_gemini = [m for m in gemini_known if m.lower() not in existing_model_ids]
        results["Google Gemini"] = {
            "latest_version": "gemini-2.5-pro",
            "url": "https://ai.google.dev/gemini-api/docs/models/gemini",
            "all_available": gemini_known,
            "new_models": new_gemini,
            "new_count": len(new_gemini)
        }
    
    return {"updates": results}


@app.get("/ai/usage-stats")
async def get_ai_usage_stats(
    period: str = "7d",  # 1d, 7d, 30d, 90d, 1y, all
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get AI usage statistics for a time period"""
    from datetime import datetime, timedelta
    from sqlalchemy import func
    
    # Calculate date range
    now = datetime.utcnow()
    if period == "1d":
        start_date = now - timedelta(days=1)
    elif period == "7d":
        start_date = now - timedelta(days=7)
    elif period == "30d":
        start_date = now - timedelta(days=30)
    elif period == "90d":
        start_date = now - timedelta(days=90)
    elif period == "1y":
        start_date = now - timedelta(days=365)
    else:  # "all"
        start_date = datetime(2000, 1, 1)
    
    # Base query filters
    base_filters = [
        DBScan.useAI == True,
        DBScan.status == "COMPLETED",
        DBScan.completedAt >= start_date
    ]
    if user_id:
        base_filters.append(DBScan.userId == user_id)
    
    # Get totals
    total_scans = db.query(DBScan).filter(*base_filters).count()
    
    # Sum tokens and cost
    totals = db.query(
        func.sum(DBScan.aiTokensUsed).label("total_tokens"),
        func.sum(DBScan.aiCostUsd).label("total_cost")
    ).filter(*base_filters).first()
    
    total_tokens = totals.total_tokens or 0
    total_cost = totals.total_cost or 0.0
    
    # Breakdown by provider
    provider_stats = db.query(
        DBScan.aiProvider,
        func.count(DBScan.id).label("scan_count"),
        func.sum(DBScan.aiTokensUsed).label("tokens"),
        func.sum(DBScan.aiCostUsd).label("cost")
    ).filter(
        *base_filters,
        DBScan.aiProvider.isnot(None)
    ).group_by(DBScan.aiProvider).all()
    
    by_provider = {}
    for stat in provider_stats:
        by_provider[stat.aiProvider] = {
            "scans": stat.scan_count,
            "tokens": stat.tokens or 0,
            "cost": round(float(stat.cost or 0), 6)
        }
    
    # Breakdown by model
    model_stats = db.query(
        DBScan.aiModel,
        DBScan.aiProvider,
        func.count(DBScan.id).label("scan_count"),
        func.sum(DBScan.aiTokensUsed).label("tokens"),
        func.sum(DBScan.aiCostUsd).label("cost")
    ).filter(
        *base_filters,
        DBScan.aiModel.isnot(None)
    ).group_by(DBScan.aiModel, DBScan.aiProvider).order_by(func.sum(DBScan.aiCostUsd).desc()).all()
    
    by_model = []
    for stat in model_stats:
        by_model.append({
            "model": stat.aiModel,
            "provider": stat.aiProvider,
            "scans": stat.scan_count,
            "tokens": stat.tokens or 0,
            "cost": round(float(stat.cost or 0), 6)
        })
    
    # Daily breakdown for charts
    daily_stats = db.query(
        func.date(DBScan.completedAt).label("date"),
        func.count(DBScan.id).label("scans"),
        func.sum(DBScan.aiTokensUsed).label("tokens"),
        func.sum(DBScan.aiCostUsd).label("cost")
    ).filter(*base_filters).group_by(func.date(DBScan.completedAt)).order_by(func.date(DBScan.completedAt)).all()
    
    daily = []
    for stat in daily_stats:
        daily.append({
            "date": str(stat.date),
            "scans": stat.scans,
            "tokens": stat.tokens or 0,
            "cost": round(float(stat.cost or 0), 6)
        })
    
    return {
        "period": period,
        "start_date": start_date.isoformat(),
        "end_date": now.isoformat(),
        "summary": {
            "total_scans": total_scans,
            "total_tokens": total_tokens,
            "total_cost_usd": round(float(total_cost), 4),
            "avg_tokens_per_scan": round(total_tokens / total_scans) if total_scans > 0 else 0,
            "avg_cost_per_scan": round(total_cost / total_scans, 4) if total_scans > 0 else 0
        },
        "by_provider": by_provider,
        "by_model": by_model,
        "daily": daily
    }


@app.get("/users/me/ai-usage-stats")
async def get_my_ai_usage_stats(
    period: str = "7d",  # 1d, 7d, 30d, 90d, 1y, all
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Get AI usage statistics for the current user's scans"""
    from datetime import datetime, timedelta
    from sqlalchemy import func
    
    user_id = current_user["id"]
    
    # Calculate date range
    now = datetime.utcnow()
    if period == "1d":
        start_date = now - timedelta(days=1)
    elif period == "7d":
        start_date = now - timedelta(days=7)
    elif period == "30d":
        start_date = now - timedelta(days=30)
    elif period == "90d":
        start_date = now - timedelta(days=90)
    elif period == "1y":
        start_date = now - timedelta(days=365)
    else:  # "all"
        start_date = datetime(2000, 1, 1)
    
    # Base query filters - only user's scans
    base_filters = [
        DBScan.userId == user_id,
        DBScan.useAI == True,
        DBScan.status == "COMPLETED",
        DBScan.completedAt >= start_date
    ]
    
    # Get totals
    total_scans = db.query(DBScan).filter(*base_filters).count()
    
    # Sum tokens and cost
    totals = db.query(
        func.sum(DBScan.aiTokensUsed).label("total_tokens"),
        func.sum(DBScan.aiCostUsd).label("total_cost")
    ).filter(*base_filters).first()
    
    total_tokens = totals.total_tokens or 0
    total_cost = totals.total_cost or 0.0
    
    # Breakdown by provider
    provider_stats = db.query(
        DBScan.aiProvider,
        func.count(DBScan.id).label("scan_count"),
        func.sum(DBScan.aiTokensUsed).label("tokens"),
        func.sum(DBScan.aiCostUsd).label("cost")
    ).filter(
        *base_filters,
        DBScan.aiProvider.isnot(None)
    ).group_by(DBScan.aiProvider).all()
    
    by_provider = {}
    for stat in provider_stats:
        by_provider[stat.aiProvider] = {
            "scans": stat.scan_count,
            "tokens": stat.tokens or 0,
            "cost": round(float(stat.cost or 0), 6)
        }
    
    # Breakdown by model
    model_stats = db.query(
        DBScan.aiModel,
        DBScan.aiProvider,
        func.count(DBScan.id).label("scan_count"),
        func.sum(DBScan.aiTokensUsed).label("tokens"),
        func.sum(DBScan.aiCostUsd).label("cost")
    ).filter(
        *base_filters,
        DBScan.aiModel.isnot(None)
    ).group_by(DBScan.aiModel, DBScan.aiProvider).order_by(func.sum(DBScan.aiCostUsd).desc()).all()
    
    by_model = []
    for stat in model_stats:
        by_model.append({
            "model": stat.aiModel,
            "provider": stat.aiProvider,
            "scans": stat.scan_count,
            "tokens": stat.tokens or 0,
            "cost": round(float(stat.cost or 0), 6)
        })
    
    return {
        "period": period,
        "start_date": start_date.isoformat(),
        "end_date": now.isoformat(),
        "summary": {
            "total_scans": total_scans,
            "total_tokens": total_tokens,
            "total_cost_usd": round(float(total_cost), 4),
            "avg_tokens_per_scan": round(total_tokens / total_scans) if total_scans > 0 else 0,
            "avg_cost_per_scan": round(total_cost / total_scans, 4) if total_scans > 0 else 0
        },
        "by_provider": by_provider,
        "by_model": by_model
    }


# ============================================================================
# ENDPOINTS MANAGEMENT API
# ============================================================================

from database import (
    Endpoint, ScheduledScan, EndpointType, ScheduledScanStatus,
    create_endpoint, get_endpoint_by_id, get_endpoints_by_user,
    update_endpoint, delete_endpoint,
    create_scheduled_scan, get_scheduled_scan_by_id,
    get_scheduled_scans_by_user, update_scheduled_scan, cancel_scheduled_scan
)
import re
from datetime import timezone


class EndpointRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Friendly name for the endpoint")
    url: str = Field(..., description="URL, domain or IP address")
    targetType: Optional[str] = Field("web", description="Target type: web, api, database")
    technologies: Optional[List[str]] = Field(default_factory=list, description="Technologies detected")
    database: Optional[str] = Field(None, description="Database type if known")


class EndpointResponse(BaseModel):
    id: str
    name: str
    url: str
    type: str
    targetType: Optional[str]
    technologies: Optional[List[str]]
    database: Optional[str]
    isActive: bool
    lastScannedAt: Optional[datetime]
    totalScans: int
    createdAt: datetime


def validate_and_normalize_url(url: str) -> tuple[str, str]:
    """
    Validate and normalize URL/domain/IP input.
    Returns (normalized_url, endpoint_type)
    """
    url = url.strip()
    
    # IP address pattern (with optional port)
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}(:\d+)?$'
    # Domain pattern (without protocol)
    domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?(\.[a-zA-Z]{2,})+$'
    
    if re.match(ip_pattern, url):
        # It's an IP address
        return f"http://{url}" if "://" not in url else url, EndpointType.IP.value
    
    if url.startswith("http://") or url.startswith("https://"):
        # Already a full URL
        return url, EndpointType.URL.value
    
    if re.match(domain_pattern, url):
        # It's a domain, add https://
        return f"https://{url}", EndpointType.DOMAIN.value
    
    # Try adding https:// and see if it looks valid
    if "." in url and not url.startswith("http"):
        return f"https://{url}", EndpointType.DOMAIN.value
    
    raise ValueError(f"Invalid URL, domain or IP: {url}")


# --- Endpoints CRUD ---

@app.post("/endpoints", response_model=EndpointResponse)
async def create_new_endpoint(
    endpoint_request: EndpointRequest,
    request: Request,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Create a new endpoint for scanning - requires authentication"""
    user_id = current_user["id"]
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        # Validate and normalize URL
        normalized_url, endpoint_type = validate_and_normalize_url(endpoint_request.url)
        
        endpoint_data = {
            "userId": user_id,
            "name": endpoint_request.name,
            "url": normalized_url,
            "type": endpoint_type,
            "targetType": endpoint_request.targetType,
            "technologies": json.dumps(endpoint_request.technologies) if endpoint_request.technologies else None,
            "database": endpoint_request.database,
        }
        
        endpoint = create_endpoint(db, endpoint_data)
        
        # AUDIT LOG: Endpoint created
        log_audit(
            user_id=user_id,
            action_type='endpoint_create',
            entity_type='endpoint',
            entity_id=endpoint.id,
            action_details={'name': endpoint.name, 'url': endpoint.url, 'type': endpoint.type},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return EndpointResponse(
            id=endpoint.id,
            name=endpoint.name,
            url=endpoint.url,
            type=endpoint.type,
            targetType=endpoint.targetType,
            technologies=json.loads(endpoint.technologies) if endpoint.technologies else [],
            database=endpoint.database,
            isActive=endpoint.isActive,
            lastScannedAt=endpoint.lastScannedAt,
            totalScans=endpoint.totalScans,
            createdAt=endpoint.createdAt
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/endpoints", response_model=List[EndpointResponse])
async def list_endpoints(
    include_inactive: bool = False,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """List all endpoints - SUPER_ADMIN sees all, others see only their own"""
    user_id = current_user["id"]
    user_role = current_user["role"]
    
    # SUPER_ADMIN can see all endpoints
    if user_role == 'SUPER_ADMIN':
        query = db.query(Endpoint)
        if not include_inactive:
            query = query.filter(Endpoint.isActive == True)
        endpoints = query.order_by(Endpoint.name).all()
    else:
        endpoints = get_endpoints_by_user(db, user_id, active_only=not include_inactive)
    
    return [
        EndpointResponse(
            id=ep.id,
            name=ep.name,
            url=ep.url,
            type=ep.type,
            targetType=ep.targetType,
            technologies=json.loads(ep.technologies) if ep.technologies else [],
            database=ep.database,
            isActive=ep.isActive,
            lastScannedAt=ep.lastScannedAt,
            totalScans=ep.totalScans,
            createdAt=ep.createdAt
        )
        for ep in endpoints
    ]


@app.get("/endpoints/{endpoint_id}", response_model=EndpointResponse)
async def get_endpoint(
    endpoint_id: str,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Get endpoint by ID - checks ownership unless SUPER_ADMIN"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: verify endpoint ownership unless SUPER_ADMIN
    if current_user["role"] != "SUPER_ADMIN" and endpoint.userId != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied - you can only view your own endpoints")
    
    return EndpointResponse(
        id=endpoint.id,
        name=endpoint.name,
        url=endpoint.url,
        type=endpoint.type,
        targetType=endpoint.targetType,
        technologies=json.loads(endpoint.technologies) if endpoint.technologies else [],
        database=endpoint.database,
        isActive=endpoint.isActive,
        lastScannedAt=endpoint.lastScannedAt,
        totalScans=endpoint.totalScans,
        createdAt=endpoint.createdAt
    )


@app.put("/endpoints/{endpoint_id}", response_model=EndpointResponse)
async def update_existing_endpoint(
    endpoint_id: str,
    endpoint_request: EndpointRequest,
    request: Request,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Update an existing endpoint - checks ownership unless SUPER_ADMIN"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: verify endpoint ownership unless SUPER_ADMIN
    if current_user["role"] != "SUPER_ADMIN" and endpoint.userId != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied - you can only update your own endpoints")
    
    try:
        normalized_url, endpoint_type = validate_and_normalize_url(endpoint_request.url)
        
        update_data = {
            "name": endpoint_request.name,
            "url": normalized_url,
            "type": endpoint_type,
            "targetType": endpoint_request.targetType,
            "technologies": json.dumps(endpoint_request.technologies) if endpoint_request.technologies else None,
            "database": endpoint_request.database,
        }
        
        updated = update_endpoint(db, endpoint_id, update_data)
        
        # AUDIT LOG: Endpoint updated
        log_audit(
            user_id=current_user["id"],
            action_type='endpoint_update',
            entity_type='endpoint',
            entity_id=endpoint_id,
            action_details={'name': updated.name, 'url': updated.url, 'changes': update_data},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return EndpointResponse(
            id=updated.id,
            name=updated.name,
            url=updated.url,
            type=updated.type,
            targetType=updated.targetType,
            technologies=json.loads(updated.technologies) if updated.technologies else [],
            database=updated.database,
            isActive=updated.isActive,
            lastScannedAt=updated.lastScannedAt,
            totalScans=updated.totalScans,
            createdAt=updated.createdAt
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/endpoints/{endpoint_id}")
async def delete_existing_endpoint(
    endpoint_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Delete (deactivate) an endpoint - checks ownership unless SUPER_ADMIN"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: verify endpoint ownership unless SUPER_ADMIN
    if current_user["role"] != "SUPER_ADMIN" and endpoint.userId != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied - you can only delete your own endpoints")
    
    endpoint_name = endpoint.name
    endpoint_url = endpoint.url
    
    success = delete_endpoint(db, endpoint_id)
    if not success:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # AUDIT LOG: Endpoint deleted
    log_audit(
        user_id=current_user["id"],
        action_type='endpoint_delete',
        entity_type='endpoint',
        entity_id=endpoint_id,
        action_details={'name': endpoint_name, 'url': endpoint_url},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {"message": "Endpoint deleted successfully", "id": endpoint_id}


@app.post("/endpoints/{endpoint_id}/test")
async def test_endpoint_connectivity(
    endpoint_id: str,
    current_user: dict = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Test if an endpoint is reachable - checks ownership unless SUPER_ADMIN"""
    import httpx
    
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: verify endpoint ownership unless SUPER_ADMIN
    if current_user["role"] != "SUPER_ADMIN" and endpoint.userId != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied - you can only test your own endpoints")
    
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(endpoint.url)
            return {
                "reachable": True,
                "status_code": response.status_code,
                "response_time_ms": response.elapsed.total_seconds() * 1000,
                "final_url": str(response.url)
            }
    except httpx.RequestError as e:
        return {
            "reachable": False,
            "error": str(e)
        }


# --- Scheduled Scans API ---

@app.post("/scans/schedule", response_model=ScheduledScanResponse)
async def schedule_new_scan(
    schedule_request: ScheduledScanRequest,
    request: Request,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Schedule a scan for a specific time using Celery ETA - requires user_id"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    # Validate endpoint exists and belongs to user
    endpoint = get_endpoint_by_id(db, schedule_request.endpointId)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    if endpoint.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only schedule scans for your own endpoints")
    
    # Validate monthly scan limit
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    max_monthly = user.maxScansPerDay  # Field name is legacy, but used as monthly limit
    if max_monthly is not None and max_monthly >= 0:
        # Count scans this month (including scheduled pending scans)
        now_check = datetime.now(timezone.utc)
        month_start = now_check.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Count completed/running scans
        scans_this_month = db.query(DBScan).filter(
            DBScan.userId == user_id,
            DBScan.createdAt >= month_start
        ).count()
        
        # Count pending scheduled scans for this month
        pending_scheduled = db.query(ScheduledScan).filter(
            ScheduledScan.userId == user_id,
            ScheduledScan.status == ScheduledScanStatus.PENDING.value,
            ScheduledScan.scheduledAt >= month_start
        ).count()
        
        total_planned = scans_this_month + pending_scheduled
        
        if total_planned >= max_monthly:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Monthly limit reached. You have {scans_this_month} scans and {pending_scheduled} scheduled this month, but your limit is {max_monthly}. Contact your administrator for more scans."
            )
    
    # Make sure scheduledAt is timezone-aware, use request timezone or SYSTEM_TIMEZONE
    scheduled_at = schedule_request.scheduledAt
    effective_timezone = schedule_request.timezone or SYSTEM_TIMEZONE
    if scheduled_at.tzinfo is None:
        # Parse timezone from request (e.g., "America/Bogota")
        import pytz
        try:
            tz = pytz.timezone(effective_timezone)
            scheduled_at = tz.localize(scheduled_at)
        except Exception:
            # Fallback to UTC if timezone is invalid
            scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
    
    # Validate scheduled time is in the future (convert to UTC for comparison)
    now = datetime.now(timezone.utc)
    if scheduled_at.astimezone(timezone.utc) <= now:
        raise HTTPException(
            status_code=400,
            detail="Scheduled time must be in the future"
        )

    # Initialize api_key
    api_key = None

    # If AI analysis is requested, enforce provider and model presence
    if schedule_request.useAI:
        if not schedule_request.aiProvider:
            raise HTTPException(status_code=400, detail="AI provider is required when AI analysis is enabled")
        if not schedule_request.aiModel:
            raise HTTPException(status_code=400, detail="AI model is required when AI analysis is enabled")
        
        # Check if user has AI analysis permissions (user already loaded above)
        if not user.canUseAI:
            raise HTTPException(
                status_code=403, 
                detail="AI analysis is not permitted for this user. Contact your administrator."
            )
        
        if not user.aiAnalysisEnabled:
            raise HTTPException(
                status_code=403, 
                detail="AI analysis is disabled for this user. Contact your administrator."
            )
        
        # Get global API key from environment
        if schedule_request.aiProvider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
        elif schedule_request.aiProvider == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY")
        elif schedule_request.aiProvider == "google":
            api_key = os.getenv("GEMINI_API_KEY")
        else:
            api_key = None
        
        if not api_key:
            raise HTTPException(
                status_code=400,
                detail=f"Global API key for {schedule_request.aiProvider} is not configured. Contact your administrator."
            )
    
    # Create scheduled scan record
    scheduled_data = {
        "userId": user_id,
        "endpointId": schedule_request.endpointId,
        "scheduledAt": scheduled_at,
        "timezone": effective_timezone,
        "targetType": schedule_request.targetType or endpoint.targetType,
        "technologies": json.dumps(schedule_request.technologies) if schedule_request.technologies else endpoint.technologies,
        "database": schedule_request.database or endpoint.database,
        "useAI": schedule_request.useAI,
        "aiProvider": schedule_request.aiProvider,
        "aiModel": schedule_request.aiModel,
        "status": ScheduledScanStatus.PENDING.value,
    }
    
    scheduled = create_scheduled_scan(db, scheduled_data)
    
    # Create the scan options
    scan_options = {
        "target_type": schedule_request.targetType or endpoint.targetType or "web",
        "technologies": schedule_request.technologies or (json.loads(endpoint.technologies) if endpoint.technologies else []),
        "database": schedule_request.database or endpoint.database,
        "deep_scan": bool(schedule_request.deepScan),
    }
    
    # Convert scheduled_at to UTC for Celery eta
    # Celery expects eta in UTC timezone
    scheduled_at_utc = scheduled_at.astimezone(timezone.utc)
    
    # Schedule the Celery task with ETA
    task = run_scan.apply_async(
        args=[
            scheduled.id,  # Use scheduled scan ID
            endpoint.url,
            schedule_request.useAI,
            schedule_request.aiProvider or "",
            api_key or "",  # Use the resolved API key
            scan_options,
        ],
        eta=scheduled_at_utc,  # Execute at this exact time (UTC)
        task_id=f"scheduled-{scheduled.id}"
    )
    
    # Update with Celery task ID
    update_scheduled_scan(db, scheduled.id, {
        "celeryTaskId": task.id,
        "status": ScheduledScanStatus.QUEUED.value
    })
    
    # AUDIT LOG: Schedule created
    log_audit(
        user_id=user_id,
        action_type='schedule_create',
        entity_type='scheduled_scan',
        entity_id=scheduled.id,
        action_details={
            'endpoint_id': endpoint.id,
            'endpoint_url': endpoint.url,
            'scheduled_at': scheduled.scheduledAt.isoformat(),
            'use_ai': schedule_request.useAI
        },
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return ScheduledScanResponse(
        id=scheduled.id,
        endpointId=endpoint.id,
        endpointName=endpoint.name,
        endpointUrl=endpoint.url,
        scheduledAt=scheduled.scheduledAt,
        timezone=scheduled.timezone,
        status=ScheduledScanStatus.QUEUED.value,
        celeryTaskId=task.id,
        scanId=None,
        createdAt=scheduled.createdAt
    )

# ============================================================================
# AI GLOBAL KEYS CHECK
# ============================================================================

@app.get("/ai/check-keys")
async def check_global_ai_keys():
    """Check which global AI API keys are configured in .env"""
    return {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "google": bool(os.getenv("GEMINI_API_KEY"))
    }

# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

class LoginRequest(BaseModel):
    email: str
    password: str
    twoFactorCode: Optional[str] = None

class LoginResponse(BaseModel):
    user: Dict[str, Any]
    tempToken: Optional[str] = None

@app.post("/auth/login", response_model=LoginResponse)
@limiter.limit("20/minute")  # Limit: 20 login attempts per minute per IP (brute force protection)
async def login(login_request: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate user and return user data"""
    
    # Capture IP address and User-Agent for audit
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        # Find user by email or username
        user = db.query(DBUser).filter(
            (DBUser.email == login_request.email) | (DBUser.username == login_request.email)
        ).first()
        
        if not user or not user.password:
            # AUDIT LOG: Failed login - user not found
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO audit_logs 
                    (user_id, action_type, action_details, success, error_message, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    'unknown',
                    'login_failed',
                    json.dumps({'email': login_request.email, 'reason': 'user_not_found'}),
                    False,
                    'Invalid credentials - user not found',
                    client_ip,
                    user_agent
                ))
                conn.commit()
                cursor.close()
                conn.close()
            except Exception as audit_error:
                print(f"[WARNING] Failed to log failed login: {audit_error}")
            
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Verify password using bcrypt
        if not bcrypt.checkpw(login_request.password.encode('utf-8'), user.password.encode('utf-8')):
            # AUDIT LOG: Failed login - wrong password
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO audit_logs 
                    (user_id, action_type, action_details, success, error_message, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    user.id,
                    'login_failed',
                    json.dumps({'email': user.email, 'reason': 'wrong_password'}),
                    False,
                    'Invalid credentials - wrong password',
                    client_ip,
                    user_agent
                ))
                conn.commit()
                cursor.close()
                conn.close()
            except Exception as audit_error:
                print(f"[WARNING] Failed to log failed login: {audit_error}")
            
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Check if user is active
        if not user.isActive:
            raise HTTPException(status_code=403, detail="Account has been deactivated")
        
        # Check if 2FA is enabled
        requires2FA = hasattr(user, 'twoFactorEnabled') and user.twoFactorEnabled
        
        # If 2FA is enabled, verify the code
        if requires2FA:
            if not login_request.twoFactorCode:
                # Return flag to indicate 2FA is required
                return LoginResponse(user={
                    "id": user.id,
                    "email": user.email,
                    "name": user.name,
                    "role": user.role,
                    "organization": user.organization,
                    "isActive": user.isActive,
                    "canUseAI": user.canUseAI,
                    "aiAnalysisEnabled": user.aiAnalysisEnabled,
                    "maxScansPerDay": user.maxScansPerDay,
                    "requires2FA": True
                })
            
            # Verify 2FA code
            if not user.twoFactorSecret:
                raise HTTPException(status_code=500, detail="2FA not properly configured")
            
            try:
                from two_factor_auth import decrypt_2fa_secret, verify_totp_code
                from temp_auth_tokens import generate_temp_token
                
                decrypted_secret = decrypt_2fa_secret(user.twoFactorSecret)
                
                if not verify_totp_code(decrypted_secret, login_request.twoFactorCode):
                    # AUDIT LOG: Failed 2FA
                    try:
                        conn = get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute("""
                            INSERT INTO audit_logs 
                            (user_id, action_type, action_details, success, error_message, ip_address, user_agent, created_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                        """, (
                            user.id,
                            'login_failed',
                            json.dumps({'email': user.email, 'reason': 'invalid_2fa'}),
                            False,
                            'Invalid 2FA code',
                            client_ip,
                            user_agent
                        ))
                        conn.commit()
                        cursor.close()
                        conn.close()
                    except Exception as audit_error:
                        print(f"[WARNING] Failed to log failed 2FA: {audit_error}")
                    
                    raise HTTPException(status_code=401, detail="Invalid verification code")
                
                # Generate temporary token (valid for 2 minutes)
                # Use email as identifier (primary key for authentication)
                temp_token = generate_temp_token(user.email)
                
                # AUDIT LOG: Successful login with 2FA
                # Only log if no recent login (prevent duplicates)
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    
                    # Check if there's a recent login (last 10 seconds)
                    cursor.execute("""
                        SELECT COUNT(*) as count FROM audit_logs 
                        WHERE user_id = %s 
                        AND action_type = 'login' 
                        AND ip_address = %s
                        AND created_at > DATE_SUB(NOW(), INTERVAL 10 SECOND)
                    """, (user.id, client_ip))
                    result = cursor.fetchone()
                    
                    # Only log if no recent login
                    if result['count'] == 0:
                        cursor.execute("""
                            INSERT INTO audit_logs 
                            (user_id, action_type, action_details, success, ip_address, user_agent, created_at)
                            VALUES (%s, %s, %s, %s, %s, %s, NOW())
                        """, (
                            user.id,
                            'login',
                            json.dumps({'email': user.email, 'with_2fa': True}),
                            True,
                            client_ip,
                            user_agent
                        ))
                        conn.commit()
                    
                    cursor.close()
                    conn.close()
                except Exception as audit_error:
                    print(f"[WARNING] Failed to log successful login: {audit_error}")
                
                # Return user data with temporary token
                return LoginResponse(
                    user={
                        "id": user.id,
                        "email": user.email,
                        "name": user.name,
                        "role": user.role,
                        "organization": user.organization,
                        "isActive": user.isActive,
                        "canUseAI": user.canUseAI,
                        "aiAnalysisEnabled": user.aiAnalysisEnabled,
                        "maxScansPerDay": user.maxScansPerDay,
                        "requires2FA": False
                    },
                    tempToken=temp_token
                )
            except HTTPException:
                raise
            except Exception as e:
                print(f"Error verifying 2FA code: {str(e)}")
                raise HTTPException(status_code=500, detail="Error verifying 2FA code")
        
        # AUDIT LOG: Successful login without 2FA
        # Only log if no recent login (prevent duplicates from NextAuth multiple calls)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if there's a recent login (last 10 seconds) from this user and IP
            cursor.execute("""
                SELECT COUNT(*) as count FROM audit_logs 
                WHERE user_id = %s 
                AND action_type = 'login' 
                AND ip_address = %s
                AND created_at > DATE_SUB(NOW(), INTERVAL 10 SECOND)
            """, (user.id, client_ip))
            result = cursor.fetchone()
            
            # Only log if no recent login
            if result['count'] == 0:
                cursor.execute("""
                    INSERT INTO audit_logs 
                    (user_id, action_type, action_details, success, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                """, (
                    user.id,
                    'login',
                    json.dumps({'email': user.email, 'with_2fa': False}),
                    True,
                    client_ip,
                    user_agent
                ))
                conn.commit()
            
            cursor.close()
            conn.close()
        except Exception as audit_error:
            print(f"[WARNING] Failed to log successful login: {audit_error}")
        
        # Return user data (excluding password) - no 2FA required
        return LoginResponse(user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "organization": user.organization,
            "isActive": user.isActive,
            "canUseAI": user.canUseAI,
            "aiAnalysisEnabled": user.aiAnalysisEnabled,
            "maxScansPerDay": user.maxScansPerDay,
            "requires2FA": False
        })
    except HTTPException:
        raise
    except Exception as e:
        print(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/logout")
async def logout(
    request: Request,
    user_email: Optional[str] = None,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Log user logout for audit trail"""
    
    print(f"[LOGOUT] Received logout request - user_email: {user_email}, user_id: {user_id}")
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    print(f"[LOGOUT] IP: {client_ip}, User-Agent: {user_agent}")
    
    # Try to get user info
    resolved_user_id = user_id
    if not resolved_user_id and user_email:
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        if user:
            resolved_user_id = user.id
            print(f"[LOGOUT] Resolved user_id from email: {resolved_user_id}")
    
    if resolved_user_id:
        # AUDIT LOG: Logout
        print(f"[LOGOUT] Logging audit for user: {resolved_user_id}")
        log_audit(
            user_id=resolved_user_id,
            action_type='logout',
            action_details={'email': user_email or 'unknown'},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        print(f"[LOGOUT] Audit log completed successfully")
    else:
        print(f"[LOGOUT] WARNING: Could not resolve user_id, logout not logged")
    
    return {"message": "Logout successful"}

class VerifyTempTokenRequest(BaseModel):
    token: str

@app.post("/auth/verify-temp-token")
async def verify_temp_token(request: VerifyTempTokenRequest, db: Session = Depends(get_db)):
    """Verify temporary authentication token and return user data"""
    try:
        from temp_auth_tokens import verify_temp_token
        
        # Verify token and get user email
        user_email = verify_temp_token(request.token)
        
        if not user_email:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        
        # Find user by email
        user = db.query(DBUser).filter(DBUser.email == user_email).first()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Check if user is active
        if not user.isActive:
            raise HTTPException(status_code=403, detail="Account has been deactivated")
        
        # Return user data
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "role": user.role,
                "organization": user.organization,
                "isActive": user.isActive,
                "canUseAI": user.canUseAI,
                "aiAnalysisEnabled": user.aiAnalysisEnabled,
                "maxScansPerDay": user.maxScansPerDay
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error verifying temp token: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/auth/me")
async def get_current_user(user_email: str, db: Session = Depends(get_db)):
    """Get current user data by email"""
    user = db.query(DBUser).filter(DBUser.email == user_email).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "organization": user.organization,
        "isActive": user.isActive,
        "canUseAI": user.canUseAI,
        "maxScansPerDay": user.maxScansPerDay,
        "twoFactorEnabled": hasattr(user, 'twoFactorEnabled') and user.twoFactorEnabled
    }

# Google OAuth Login
class GoogleLoginRequest(BaseModel):
    email: str
    name: Optional[str] = None
    image: Optional[str] = None
    googleId: str

@app.post("/auth/google-login")
async def google_login(
    google_request: GoogleLoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Handle Google OAuth login - create user if doesn't exist, or login existing user
    """
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        # Check if user exists
        user = db.query(DBUser).filter(DBUser.email == google_request.email).first()
        
        if user:
            # Existing user - update Google ID if not set
            if not user.googleId:
                user.googleId = google_request.googleId
                db.commit()
            
            # Check if user is active
            if not user.isActive:
                raise HTTPException(status_code=403, detail="Account has been deactivated")
            
            # Log successful login
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                
                # Check for recent login to avoid duplicates
                cursor.execute("""
                    SELECT COUNT(*) as count FROM audit_logs 
                    WHERE user_id = %s 
                    AND action_type = 'login' 
                    AND ip_address = %s
                    AND created_at > DATE_SUB(NOW(), INTERVAL 10 SECOND)
                """, (user.id, client_ip))
                result = cursor.fetchone()
                
                if result['count'] == 0:
                    cursor.execute("""
                        INSERT INTO audit_logs 
                        (user_id, action_type, action_details, success, ip_address, user_agent, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, NOW())
                    """, (
                        user.id,
                        'login',
                        json.dumps({'email': user.email, 'method': 'google_oauth'}),
                        True,
                        client_ip,
                        user_agent
                    ))
                    conn.commit()
                
                cursor.close()
                conn.close()
            except Exception as audit_error:
                print(f"[WARNING] Failed to log Google login: {audit_error}")
            
            return {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "name": user.name,
                    "role": user.role,
                    "organization": user.organization,
                    "isActive": user.isActive,
                    "canUseAI": user.canUseAI,
                    "aiAnalysisEnabled": user.aiAnalysisEnabled,
                    "maxScansPerDay": user.maxScansPerDay
                }
            }
        else:
            # New user - create account
            import uuid
            new_user_id = str(uuid.uuid4())
            
            # Create username from email
            username = google_request.email.split('@')[0]
            base_username = username
            counter = 1
            while db.query(DBUser).filter(DBUser.username == username).first():
                username = f"{base_username}{counter}"
                counter += 1
            
            new_user = DBUser(
                id=new_user_id,
                email=google_request.email,
                username=username,
                name=google_request.name or google_request.email.split('@')[0],
                password=None,  # No password for OAuth users
                googleId=google_request.googleId,
                role="USER",
                organization=None,
                isActive=False,  # Require admin approval
                canUseAI=False,  # Default: AI disabled for new users
                aiAnalysisEnabled=False,
                maxScansPerDay=0,  # Admin must assign scan quota
                createdAt=datetime.utcnow()
            )
            
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            
            # Log account creation
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO audit_logs 
                    (user_id, action_type, action_details, success, ip_address, user_agent, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                """, (
                    new_user_id,
                    'account_created',
                    json.dumps({'email': google_request.email, 'method': 'google_oauth'}),
                    True,
                    client_ip,
                    user_agent
                ))
                conn.commit()
                cursor.close()
                conn.close()
            except Exception as audit_error:
                print(f"[WARNING] Failed to log account creation: {audit_error}")
            
            # New users require admin approval before they can login
            raise HTTPException(
                status_code=403,
                detail="Your account has been created and is pending approval. An administrator will review your request shortly."
            )
            
            return {
                "user": {
                    "id": new_user.id,
                    "email": new_user.email,
                    "name": new_user.name,
                    "role": new_user.role,
                    "organization": new_user.organization,
                    "isActive": new_user.isActive,
                    "canUseAI": new_user.canUseAI,
                    "aiAnalysisEnabled": new_user.aiAnalysisEnabled,
                    "maxScansPerDay": new_user.maxScansPerDay
                }
            }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Google login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# ============================================================================
# USERS MANAGEMENT ENDPOINTS
# ============================================================================

class UserCreateRequest(BaseModel):
    email: str
    name: Optional[str] = None
    username: Optional[str] = None
    password: str
    role: str = "USER"
    organization: Optional[str] = None
    canUseAI: bool = False
    aiAnalysisEnabled: bool = False
    maxScansPerDay: int = 0  # Admin must explicitly set scan quota
    aiKeySource: str = "organization"  # 'organization' or 'own'

class UserUpdateRequest(BaseModel):
    name: Optional[str] = None
    username: Optional[str] = None
    role: Optional[str] = None
    organization: Optional[str] = None
    isActive: Optional[bool] = None
    canUseAI: Optional[bool] = None
    aiAnalysisEnabled: Optional[bool] = None
    maxScansPerDay: Optional[int] = None
    aiKeySource: Optional[str] = None  # 'organization' or 'own'

class ChangePasswordRequest(BaseModel):
    currentPassword: str
    newPassword: str

@app.get("/users/check-username")
@limiter.limit("10/minute")  # Rate limit: 10 requests per minute per IP
async def check_username(
    request: Request,
    username: str,
    exclude_user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Check if a username is already taken (rate limited to prevent enumeration)"""
    # Add small delay to prevent rapid enumeration
    import asyncio
    await asyncio.sleep(0.2)
    
    query = db.query(DBUser).filter(DBUser.username == username)
    if exclude_user_id:
        query = query.filter(DBUser.id != exclude_user_id)
    
    existing_user = query.first()
    return {"exists": existing_user is not None, "username": username}

@app.get("/users/check-email")
@limiter.limit("10/minute")  # Rate limit: 10 requests per minute per IP
async def check_email(
    request: Request,
    email: str,
    exclude_user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Check if an email is already registered (rate limited to prevent enumeration)"""
    # Add small delay to prevent rapid enumeration
    import asyncio
    await asyncio.sleep(0.2)
    
    query = db.query(DBUser).filter(DBUser.email == email.lower())
    if exclude_user_id:
        query = query.filter(DBUser.id != exclude_user_id)
    
    existing_user = query.first()
    return {"exists": existing_user is not None, "email": email}

@app.get("/users")
async def get_users(
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Get all users (SUPER_ADMIN only) - JWT authenticated"""
    # Only SUPER_ADMIN can manage users
    users = db.query(DBUser).all()
    
    # Get scan counts
    result = []
    for user in users:
        scan_count = db.query(DBScan).filter(DBScan.userId == user.id).count()
        result.append({
            "id": user.id,
            "name": user.name,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "organization": user.organization,
            "isActive": user.isActive,
            "canUseAI": user.canUseAI,
            "aiAnalysisEnabled": user.aiAnalysisEnabled,
            "maxScansPerDay": user.maxScansPerDay,
            "twoFactorEnabled": hasattr(user, 'twoFactorEnabled') and user.twoFactorEnabled,
            "createdAt": iso_utc(user.createdAt),
            "_count": {"scans": scan_count}
        })
    
    return result

@app.post("/users")
async def create_user(
    user_request: UserCreateRequest,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Create a new user (SUPER_ADMIN only) - JWT authenticated"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    # Check if user already exists
    existing = db.query(DBUser).filter(
        (DBUser.email == user_request.email) |
        (DBUser.username == user_request.username if user_request.username else False)
    ).first()
    if existing:
        if existing.email == user_request.email:
            raise HTTPException(status_code=400, detail="User with this email already exists")
        else:
            raise HTTPException(status_code=400, detail="User with this username already exists")
    
    # Hash password
    hashed_password = bcrypt.hashpw(user_request.password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    # Create user
    new_user = DBUser(
        id=str(uuid.uuid4()),
        email=user_request.email,
        name=user_request.name,
        username=user_request.username,
        password=hashed_password,
        role=user_request.role,
        organization=user_request.organization,
        isActive=False,  # Require admin approval
        canUseAI=user_request.canUseAI,
        aiAnalysisEnabled=user_request.aiAnalysisEnabled,
        maxScansPerDay=user_request.maxScansPerDay
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # AUDIT LOG: User created
    log_audit(
        user_id=current_user["id"],
        action_type='user_create',
        entity_type='user',
        entity_id=new_user.id,
        action_details={'email': new_user.email, 'role': new_user.role, 'name': new_user.name},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {
        "id": new_user.id,
        "email": new_user.email,
        "name": new_user.name,
        "username": new_user.username,
        "role": new_user.role,
        "organization": new_user.organization,
        "isActive": new_user.isActive,
        "canUseAI": new_user.canUseAI,
        "aiAnalysisEnabled": new_user.aiAnalysisEnabled,
        "maxScansPerDay": new_user.maxScansPerDay,
        "createdAt": iso_utc(new_user.createdAt)
    }

@app.get("/users/{user_id}")
async def get_user(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Get user by ID (SUPER_ADMIN only) - JWT authenticated"""
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    scan_count = db.query(DBScan).filter(DBScan.userId == user.id).count()
    
    return {
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "organization": user.organization,
        "isActive": user.isActive,
        "canUseAI": user.canUseAI,
        "aiAnalysisEnabled": user.aiAnalysisEnabled,
        "aiKeySource": getattr(user, 'aiKeySource', 'organization'),
        "maxScansPerDay": user.maxScansPerDay,
        "createdAt": iso_utc(user.createdAt),
        "_count": {"scans": scan_count}
    }

@app.put("/users/{user_id}")
async def update_user(
    user_id: str,
    user_request: UserUpdateRequest,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Update user (SUPER_ADMIN only) - JWT authenticated"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Track changes
    changes = {}
    
    # Update fields
    if user_request.name is not None:
        changes['name'] = {'old': user.name, 'new': user_request.name}
        user.name = user_request.name
    if user_request.username is not None:
        # Check if username is already taken by another user
        if user_request.username:
            existing = db.query(DBUser).filter(
                DBUser.username == user_request.username,
                DBUser.id != user_id
            ).first()
            if existing:
                raise HTTPException(status_code=400, detail="Username already taken")
        changes['username'] = {'old': user.username, 'new': user_request.username}
        user.username = user_request.username
    if user_request.role is not None:
        changes['role'] = {'old': user.role, 'new': user_request.role}
        user.role = user_request.role
    if user_request.organization is not None:
        changes['organization'] = {'old': user.organization, 'new': user_request.organization}
        user.organization = user_request.organization
    if user_request.isActive is not None:
        changes['isActive'] = {'old': user.isActive, 'new': user_request.isActive}
        user.isActive = user_request.isActive
    if user_request.canUseAI is not None:
        changes['canUseAI'] = {'old': user.canUseAI, 'new': user_request.canUseAI}
        user.canUseAI = user_request.canUseAI
    if user_request.aiAnalysisEnabled is not None:
        changes['aiAnalysisEnabled'] = {'old': user.aiAnalysisEnabled, 'new': user_request.aiAnalysisEnabled}
        user.aiAnalysisEnabled = user_request.aiAnalysisEnabled
    if user_request.maxScansPerDay is not None:
        changes['maxScansPerDay'] = {'old': user.maxScansPerDay, 'new': user_request.maxScansPerDay}
        user.maxScansPerDay = user_request.maxScansPerDay
    if user_request.aiKeySource is not None:
        if user_request.aiKeySource not in ('organization', 'own'):
            raise HTTPException(status_code=400, detail="aiKeySource must be 'organization' or 'own'")
        changes['aiKeySource'] = {'old': getattr(user, 'aiKeySource', 'organization'), 'new': user_request.aiKeySource}
        user.aiKeySource = user_request.aiKeySource
    
    user.updatedAt = datetime.utcnow()
    db.commit()
    db.refresh(user)
    
    # AUDIT LOG: User updated
    log_audit(
        user_id=current_user["id"],
        action_type='user_update',
        entity_type='user',
        entity_id=user_id,
        action_details={'email': user.email, 'changes': changes},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "organization": user.organization,
        "isActive": user.isActive,
        "canUseAI": user.canUseAI,
        "aiAnalysisEnabled": user.aiAnalysisEnabled,
        "aiKeySource": getattr(user, 'aiKeySource', 'organization'),
        "maxScansPerDay": user.maxScansPerDay
    }

@app.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Delete user (SUPER_ADMIN only) - JWT authenticated"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user_email = user.email
    user_name = user.name
    
    db.delete(user)
    db.commit()
    
    # AUDIT LOG: User deleted
    log_audit(
        user_id=current_user["id"],
        action_type='user_delete',
        entity_type='user',
        entity_id=user_id,
        action_details={'email': user_email, 'name': user_name},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {"message": "User deleted successfully"}

@app.get("/users/pending/list")
async def get_pending_users(
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Get list of users pending approval (SUPER_ADMIN only) - JWT authenticated
    
    Pending = isActive=False AND approvedAt=NULL (never approved)
    Inactive = isActive=False AND approvedAt!=NULL (was approved, now deactivated)
    """
    
    # Only show users who have NEVER been approved (pending first approval)
    pending_users = db.query(DBUser).filter(
        DBUser.isActive == False,
        DBUser.approvedAt == None  # Never approved before
    ).all()
    
    return [{
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "createdAt": iso_utc(user.createdAt),
        "organization": user.organization,
        "googleId": user.googleId if hasattr(user, 'googleId') else None
    } for user in pending_users]

class ApproveUserRequest(BaseModel):
    approve: bool  # True to approve, False to reject
    maxScansPerDay: Optional[int] = 10
    canUseAI: Optional[bool] = False
    rejectionReason: Optional[str] = None  # Reason for rejection (for email)

@app.post("/users/{user_id}/approve")
async def approve_or_reject_user(
    user_id: str,
    approval_request: ApproveUserRequest,
    request: Request,
    current_user: Dict[str, Any] = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """Approve or reject a pending user (SUPER_ADMIN only) - JWT authenticated"""
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if approval_request.approve:
        # Approve user
        user.isActive = True
        user.maxScansPerDay = approval_request.maxScansPerDay if approval_request.maxScansPerDay is not None else 0
        user.canUseAI = approval_request.canUseAI or False
        user.updatedAt = datetime.utcnow()
        user.approvedAt = datetime.utcnow()  # Mark as approved (first time)
        
        db.commit()
        
        # TODO: Send approval email
        # send_email(
        #     to=user.email,
        #     subject="Account Approved - RedScanAI",
        #     body=f"Hi {user.name}, your account has been approved! You can now log in."
        # )
        
        # AUDIT LOG: User approved
        log_audit(
            user_id=current_user["id"],
            action_type='user_approved',
            entity_type='user',
            entity_id=user.id,
            action_details={'email': user.email, 'maxScansPerDay': user.maxScansPerDay},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return {
            "message": "User approved successfully",
            "user": {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "isActive": user.isActive,
                "maxScansPerDay": user.maxScansPerDay
            }
        }
    else:
        # Reject user - delete account
        user_email = user.email
        user_name = user.name
        
        db.delete(user)
        db.commit()
        
        # TODO: Send rejection email
        # send_email(
        #     to=user_email,
        #     subject="Account Registration Rejected - RedScanAI",
        #     body=f"Hi {user_name}, unfortunately your account registration was not approved.\n\nReason: {approval_request.rejectionReason or 'No reason provided'}"
        # )
        
        # AUDIT LOG: User rejected
        log_audit(
            user_id=current_user["id"],
            action_type='user_rejected',
            entity_type='user',
            entity_id=user_id,
            action_details={'email': user_email, 'reason': approval_request.rejectionReason},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return {"message": "User rejected and account deleted"}

@app.post("/auth/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Change user password - JWT authenticated"""
    user_email = current_user.get('email')
    user = db.query(DBUser).filter(DBUser.email == user_email).first()
    
    if not user or not user.password:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify current password
    if not bcrypt.checkpw(request.currentPassword.encode('utf-8'), user.password.encode('utf-8')):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    # Validate new password
    if len(request.newPassword) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")
    
    # Hash and update password
    user.password = bcrypt.hashpw(request.newPassword.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user.updatedAt = datetime.utcnow()
    db.commit()
    
    return {"message": "Password changed successfully"}



@app.get("/users/me/profile")
async def get_my_profile(
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Get current user's profile including AI permissions"""
    user = db.query(DBUser).filter(DBUser.id == current_user["user_id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user.id,
        "name": user.name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "organization": user.organization,
        "isActive": user.isActive,
        "canUseAI": user.canUseAI,
        "aiAnalysisEnabled": user.aiAnalysisEnabled,
        "aiKeySource": getattr(user, 'aiKeySource', 'organization'),
        "maxScansPerDay": user.maxScansPerDay,
    }

@app.get("/users/me/scan-usage")
async def get_user_scan_usage(
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Get current user's scan usage and limits"""
    user_email = current_user.get('email')
    user = db.query(DBUser).filter(DBUser.email == user_email).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get monthly limit
    max_monthly = user.maxScansPerDay  # Field name is legacy, but used as monthly limit
    is_unlimited = max_monthly is None or max_monthly < 0
    
    # Count scans this month
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    scans_this_month = db.query(DBScan).filter(
        DBScan.userId == user.id,
        DBScan.createdAt >= month_start
    ).count()
    
    # Count active scans
    active_scans = db.query(DBScan).filter(
        DBScan.userId == user.id,
        DBScan.status.in_(['RUNNING', 'QUEUED'])
    ).count()
    
    # Calculate remaining
    remaining = None
    if not is_unlimited and max_monthly is not None:
        remaining = max(0, max_monthly - scans_this_month)
    
    return {
        "scans_this_month": scans_this_month,
        "max_monthly": max_monthly if not is_unlimited else None,
        "is_unlimited": is_unlimited,
        "remaining": remaining,
        "active_scans": active_scans,
        "max_active_scans": USER_MAX_ACTIVE_SCANS,
        "current_month": now.strftime("%B %Y")
    }


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    username: Optional[str] = None

@app.post("/auth/register", status_code=201)
@limiter.limit("3/hour")  # Limit: 3 registrations per hour per IP (prevent spam)
async def register_user(
    user_request: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """Register a new user - Public endpoint"""
    # Validate input
    if not user_request.name or len(user_request.name) < 1:
        raise HTTPException(status_code=400, detail="Name is required")
    
    if not user_request.email or '@' not in user_request.email:
        raise HTTPException(status_code=400, detail="Invalid email address")
    
    if not user_request.password or len(user_request.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    # Validate username if provided
    if user_request.username:
        if len(user_request.username) < 3:
            raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
        if not user_request.username.replace('_', '').replace('-', '').isalnum():
            raise HTTPException(status_code=400, detail="Username can only contain letters, numbers, underscores and hyphens")
    
    # Check if user already exists
    existing_user = db.query(DBUser).filter(
        (DBUser.email == user_request.email) | (DBUser.username == user_request.username if user_request.username else False)
    ).first()
    if existing_user:
        if existing_user.email == user_request.email:
            raise HTTPException(status_code=400, detail="User already exists with this email")
        else:
            raise HTTPException(status_code=400, detail="Username is already taken")
    
    # Hash password
    hashed_password = bcrypt.hashpw(user_request.password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    # Create user with default role USER - INACTIVE until approved by admin
    new_user = DBUser(
        id=str(uuid.uuid4()),
        name=user_request.name,
        username=user_request.username,
        email=user_request.email,
        password=hashed_password,
        role="USER",
        isActive=False,  # Require admin approval
        canUseAI=False,
        maxScansPerDay=0,  # New users start with 0 scans - admin must assign
        createdAt=datetime.utcnow(),
        updatedAt=datetime.utcnow()
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # TODO: Send email notification to user about pending approval
    # TODO: Send email notification to admins about new user registration
    # Example:
    # send_email(
    #     to=new_user.email,
    #     subject="Account Pending Approval - RedScanAI",
    #     body=f"Hi {new_user.name}, your account has been created but requires admin approval."
    # )
    
    return {
        "user": {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "role": new_user.role
        },
        "message": "Account created successfully. Please wait for admin approval to access the platform."
    }


# ============================================================================
# TWO-FACTOR AUTHENTICATION (2FA) ENDPOINTS
# ============================================================================

class Generate2FAResponse(BaseModel):
    """Response model for 2FA secret generation"""
    secret: str
    qrCode: str
    
class Enable2FARequest(BaseModel):
    """Request model for enabling 2FA"""
    secret: str
    code: str
    
class Verify2FARequest(BaseModel):
    """Request model for verifying 2FA code"""
    code: str


@app.post("/auth/2fa/generate", response_model=Generate2FAResponse)
async def generate_2fa(
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """
    Generate a new 2FA secret and QR code for the current user
    Returns secret and QR code image (base64 PNG)
    This does NOT enable 2FA yet - user must verify the code first
    """
    # Generate new secret
    secret = generate_2fa_secret()
    
    # Generate QR code
    qr_code = generate_qr_code(secret, current_user['email'])
    
    return {
        "secret": secret,
        "qrCode": qr_code
    }


@app.post("/auth/2fa/enable")
async def enable_2fa(
    request: Enable2FARequest,
    current_user_data: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """
    Enable 2FA for the current user
    Verifies the code and saves the encrypted secret
    """
    # Get user from database
    user = db.query(DBUser).filter(DBUser.email == current_user_data['email']).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Validate code format
    if not validate_totp_code_format(request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid code format. Code must be 6 digits"
        )
    
    # Verify the code
    if not verify_totp_code(request.secret, request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid verification code"
        )
    
    # Encrypt and save the secret
    encrypted_secret = encrypt_2fa_secret(request.secret)
    
    user.twoFactorSecret = encrypted_secret
    user.twoFactorEnabled = True
    user.updatedAt = datetime.utcnow()
    
    db.commit()
    
    return {
        "success": True,
        "message": "Two-factor authentication enabled successfully"
    }


@app.post("/auth/2fa/disable")
async def disable_2fa(
    request: Verify2FARequest,
    current_user_data: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """
    Disable 2FA for the current user
    Requires verification code to confirm
    """
    # Get user from database
    user = db.query(DBUser).filter(DBUser.email == current_user_data['email']).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if 2FA is enabled
    if not user.twoFactorEnabled or not user.twoFactorSecret:
        raise HTTPException(
            status_code=400,
            detail="Two-factor authentication is not enabled"
        )
    
    # Validate code format
    if not validate_totp_code_format(request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid code format. Code must be 6 digits"
        )
    
    # Decrypt secret and verify code
    secret = decrypt_2fa_secret(user.twoFactorSecret)
    if not verify_totp_code(secret, request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid verification code"
        )
    
    # Disable 2FA
    user.twoFactorEnabled = False
    user.twoFactorSecret = None
    user.updatedAt = datetime.utcnow()
    
    db.commit()
    
    return {
        "success": True,
        "message": "Two-factor authentication disabled successfully"
    }


@app.post("/auth/2fa/verify")
async def verify_2fa(
    request: Verify2FARequest,
    current_user_data: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """
    Verify a 2FA code for the current user
    Used during login flow
    """
    # Get user from database
    user = db.query(DBUser).filter(DBUser.email == current_user_data['email']).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if 2FA is enabled
    if not user.twoFactorEnabled or not user.twoFactorSecret:
        raise HTTPException(
            status_code=400,
            detail="Two-factor authentication is not enabled"
        )
    
    # Validate code format
    if not validate_totp_code_format(request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid code format. Code must be 6 digits"
        )
    
    # Decrypt secret and verify code
    secret = decrypt_2fa_secret(user.twoFactorSecret)
    if not verify_totp_code(secret, request.code):
        raise HTTPException(
            status_code=400,
            detail="Invalid verification code"
        )
    
    return {
        "success": True,
        "message": "Code verified successfully"
    }


@app.post("/admin/users/{user_id}/reset-2fa")
async def admin_reset_2fa(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Admin endpoint to reset a user's 2FA
    Requires ADMIN or SUPER_ADMIN role
    """
    # Get the target user
    target_user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    # Check if 2FA is enabled for target user
    if not target_user.twoFactorEnabled:
        raise HTTPException(
            status_code=400,
            detail="Two-factor authentication is not enabled for this user"
        )
    
    # Reset 2FA
    target_user.twoFactorEnabled = False
    target_user.twoFactorSecret = None
    target_user.updatedAt = datetime.utcnow()
    
    db.commit()
    
    # Log the action (could add audit log table in future)
    print(f"[AUDIT] Admin {current_user['email']} reset 2FA for user {target_user.email}")
    
    return {
        "success": True,
        "message": f"Two-factor authentication reset for user {target_user.email}"
    }


@app.get("/auth/2fa/status")
async def get_2fa_status(
    current_user_data: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """
    Get 2FA status for the current user
    """
    # Get user from database
    user = db.query(DBUser).filter(DBUser.email == current_user_data['email']).first()
    if not user:
        return {"enabled": False}
    
    return {
        "enabled": user.twoFactorEnabled if hasattr(user, 'twoFactorEnabled') else False
    }


# ============================================================================
# AI AGENTS MANAGEMENT
# ============================================================================

@app.get("/ai-agents")
async def list_ai_agents():
    """
    List all available AI agents with their metadata
    """
    try:
        from ai_agents import get_agent_loader
        loader = get_agent_loader()
        agents = loader.list_agents()
        return {"agents": agents, "total": len(agents)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading agents: {str(e)}")


@app.get("/ai-agents/{agent_id}")
async def get_ai_agent(agent_id: str):
    """
    Get detailed information about a specific AI agent
    """
    try:
        from ai_agents import get_agent_loader
        loader = get_agent_loader()
        agent = loader.get_agent(agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
        
        # Get agent info from config
        agent_info = {
            'id': agent.config.id,
            'name': agent.config.name,
            'description': agent.config.description,
            'type': agent.config.type,
            'safety_level': agent.config.safety_level,
            'version': agent.config.version,
            'system_prompt': agent.config.system_prompt,
            'capabilities': agent.config.capabilities,
            'limitations': agent.config.limitations,
            'playbooks': agent.config.playbooks,
        }
        return agent_info
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading agent: {str(e)}")


class AgentUpdateRequest(BaseModel):
    """Request model for updating an AI agent"""
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    playbooks: Optional[Dict[str, Any]] = None
    capabilities: Optional[List[str]] = None
    limitations: Optional[List[str]] = None


class AgentCreateRequest(BaseModel):
    """Request model for creating a new AI agent"""
    id: str
    name: str
    description: str
    type: str
    safety_level: str
    version: str = "1.0.0"
    system_prompt: str
    capabilities: Optional[List[str]] = []
    limitations: Optional[List[str]] = []
    playbooks: Optional[Dict[str, Any]] = {}


# Standard JSON response format that all agents must include
STANDARD_RESPONSE_FORMAT = """

RESPONSE FORMAT:
Provide results in JSON:
{
  "analysis": "Detailed analysis of the finding",
  "is_vulnerable": true/false,
  "confidence": 0.0-1.0,
  "evidence": "Proof of vulnerability or security issue",
  "next_action": "continue|manual_verify|stop",
  "next_command": "Next command to execute (if continue)",
  "manual_verification_steps": ["Step-by-step instructions for manual verification"],
  "is_false_positive": true/false
}

IMPORTANT: Always respond with valid JSON in this exact format."""


@app.post("/ai-agents")
async def create_ai_agent(
    agent_data: AgentCreateRequest,
    request: Request,
    current_user: dict = Depends(require_admin)
):
    """
    Create a new AI agent
    Requires ADMIN or SUPER_ADMIN role
    """
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        import json

        # Validate agent ID format
        if not agent_data.id or not agent_data.id.replace('-', '').replace('_', '').isalnum():
            raise HTTPException(status_code=400, detail="Invalid agent ID format")

        # Check if agent already exists
        agent_file = BACKEND_DIR / "ai_agents" / "agents" / f"{agent_data.id}.json"
        if agent_file.exists():
            raise HTTPException(status_code=409, detail=f"Agent with ID '{agent_data.id}' already exists")

        # Auto-append standard JSON response format if not present
        system_prompt = agent_data.system_prompt
        if "RESPONSE FORMAT:" not in system_prompt and "OUTPUT FORMAT:" not in system_prompt:
            system_prompt = system_prompt.rstrip() + STANDARD_RESPONSE_FORMAT

        # Create agent config
        config = {
            "id": agent_data.id,
            "name": agent_data.name,
            "description": agent_data.description,
            "version": agent_data.version,
            "type": agent_data.type,
            "safety_level": agent_data.safety_level,
            "author": current_user.get('email', 'unknown'),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "system_prompt": system_prompt,
            "capabilities": [],
            "limitations": [],
            "playbooks": agent_data.playbooks or {}
        }

        # Write new agent file
        with open(agent_file, 'w') as f:
            json.dump(config, f, indent=2)

        # Reload agents
        from ai_agents import get_agent_loader
        loader = get_agent_loader()
        loader._load_all_agents()

        # AUDIT LOG: Agent created
        log_audit(
            user_id=current_user["id"],
            action_type='agent_create',
            entity_type='ai_agent',
            entity_id=agent_data.id,
            action_details={'name': agent_data.name, 'type': agent_data.type, 'version': agent_data.version},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )

        return {
            "status": "created",
            "agent_id": agent_data.id,
            "message": "Agent created successfully",
            "agent": config
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating agent: {str(e)}")


@app.put("/ai-agents/{agent_id}")
async def update_ai_agent(
    agent_id: str,
    update_data: AgentUpdateRequest,
    request: Request,
    current_user: dict = Depends(require_admin)
):
    """
    Update an AI agent configuration
    Requires authentication
    """
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        from ai_agents import get_agent_loader
        import json
        
        # Get agent loader
        loader = get_agent_loader()
        agent = loader.get_agent(agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
        
        # Get agent file path
        agent_file = BACKEND_DIR / "ai_agents" / "agents" / f"{agent_id}.json"
        
        if not agent_file.exists():
            raise HTTPException(status_code=404, detail=f"Agent file not found")
        
        # Read current config
        with open(agent_file, 'r') as f:
            config = json.load(f)
        
        # Update fields that were provided
        if update_data.name is not None:
            config['name'] = update_data.name
        if update_data.description is not None:
            config['description'] = update_data.description
        if update_data.system_prompt is not None:
            config['system_prompt'] = update_data.system_prompt
        if update_data.playbooks is not None:
            config['playbooks'] = update_data.playbooks
        if update_data.capabilities is not None:
            config['capabilities'] = update_data.capabilities
        if update_data.limitations is not None:
            config['limitations'] = update_data.limitations
        
        # Update version and timestamp
        version_parts = config.get('version', '1.0.0').split('.')
        version_parts[-1] = str(int(version_parts[-1]) + 1)  # Increment patch version
        config['version'] = '.'.join(version_parts)
        config['updated_at'] = datetime.now(timezone.utc).isoformat()
        config['updated_by'] = current_user.get('email', 'unknown')
        
        # Write updated config
        with open(agent_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Clear agent cache by reloading
        loader._load_all_agents()
        
        # AUDIT LOG: Agent updated
        log_audit(
            user_id=current_user["id"],
            action_type='agent_update',
            entity_type='ai_agent',
            entity_id=agent_id,
            action_details={'version': config['version'], 'name': config.get('name')},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )
        
        return {
            "status": "updated",
            "agent_id": agent_id,
            "version": config['version'],
            "message": "Agent configuration updated successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating agent: {str(e)}")


@app.delete("/ai-agents/{agent_id}")
async def delete_ai_agent(
    agent_id: str,
    request: Request,
    current_user: dict = Depends(require_admin)
):
    """
    Delete an AI agent
    Requires ADMIN or SUPER_ADMIN role
    Protected agents cannot be deleted
    """
    
    # Capture IP and user-agent
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    try:
        from ai_agents import get_agent_loader
        import json
        import os

        # Protected agents that cannot be deleted
        PROTECTED_AGENTS = [
            'passive-recon-v1',
            'active-exploit-v1',
            'balanced-agent-v1',
            'stealth-recon-v1'
        ]

        # Check if agent is protected
        if agent_id in PROTECTED_AGENTS:
            raise HTTPException(
                status_code=403,
                detail=f"Cannot delete protected system agent '{agent_id}'. This is a default agent required by the system."
            )

        # Get agent file path first
        agent_file = BACKEND_DIR / "ai_agents" / "agents" / f"{agent_id}.json"

        if not agent_file.exists():
            raise HTTPException(status_code=404, detail=f"Agent file not found. It may have been already deleted.")

        # Get agent loader
        loader = get_agent_loader()
        
        # Get agent name before deleting (agent is a ConcreteAgent object, not a dict)
        agent = loader.get_agent(agent_id)
        agent_name = agent.config.name if agent else agent_id
        
        # Delete the agent file
        os.remove(agent_file)

        # Reload agents to update cache (this clears deleted agents)
        loader._load_all_agents()
        
        # Verify agent was removed from cache
        if loader.get_agent(agent_id):
            print(f"[WARNING] Agent {agent_id} still in cache after reload!")

        # AUDIT LOG: Agent deleted
        log_audit(
            user_id=current_user["id"],
            action_type='agent_delete',
            entity_type='ai_agent',
            entity_id=agent_id,
            action_details={'name': agent_name},
            success=True,
            ip_address=client_ip,
            user_agent=user_agent
        )

        print(f"[AUDIT] User {current_user.get('email', 'unknown')} deleted agent: {agent_id}")

        return {
            "status": "deleted",
            "agent_id": agent_id,
            "message": f"Agent '{agent_id}' deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting agent: {str(e)}")


# ============================================================================
# CONSOLE / SECURITY TOOLS
# ============================================================================

class ConsoleCommand(BaseModel):
    command: str
    args: List[str] = []

class ConsoleResponse(BaseModel):
    success: bool
    output: str
    error: str = ""
    execution_time: float
    command_executed: str

# Whitelist de comandos permitidos con sus configuraciones
ALLOWED_COMMANDS = {
    "ping": {
        "max_args": 3,
        "timeout": 10,
        "allowed_flags": ["-c", "-W", "-i", "-t"],
        "description": "Test network connectivity"
    },
    "nslookup": {
        "max_args": 2,
        "timeout": 5,
        "allowed_flags": [],
        "description": "Query DNS servers"
    },
    "dig": {
        "max_args": 3,
        "timeout": 5,
        "allowed_flags": ["+short", "+trace", "ANY", "A", "AAAA", "MX", "NS", "TXT", "SOA"],
        "description": "DNS lookup utility"
    },
    "host": {
        "max_args": 2,
        "timeout": 5,
        "allowed_flags": ["-a", "-t"],
        "description": "DNS lookup"
    },
    "whois": {
        "max_args": 1,
        "timeout": 10,
        "allowed_flags": [],
        "description": "Query domain registration info"
    },
    "traceroute": {
        "max_args": 2,
        "timeout": 30,
        "allowed_flags": ["-m", "-q"],
        "description": "Trace route to host"
    },
    "telnet": {
        "max_args": 2,
        "timeout": 10,
        "allowed_flags": [],
        "description": "Test port connectivity"
    },
}

@app.get("/console/commands")
async def get_available_commands():
    """Get list of available console commands"""
    return {
        "commands": [
            {
                "name": cmd,
                "description": config["description"],
                "timeout": config["timeout"],
                "max_args": config["max_args"]
            }
            for cmd, config in ALLOWED_COMMANDS.items()
        ]
    }

@app.post("/console/execute", response_model=ConsoleResponse)
async def execute_console_command(
    command_data: ConsoleCommand,
    request: Request,
    current_user: dict = Depends(get_current_user_from_token)
):
    """Execute a whitelisted security command"""
    user_id = current_user.get("id")
    
    # Capture IP address and User-Agent for audit
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    import subprocess
    import time
    import shlex
    
    command = command_data.command.lower()
    args = command_data.args
    
    # Validar que el comando está en la whitelist
    if command not in ALLOWED_COMMANDS:
        raise HTTPException(
            status_code=400,
            detail=f"Command '{command}' not allowed. Available commands: {', '.join(ALLOWED_COMMANDS.keys())}"
        )
    
    config = ALLOWED_COMMANDS[command]
    
    # SECURITY: Block localhost targets to prevent scanning the RedScanAI server itself
    BLOCKED_LOCALHOST = [
        'localhost',
        '127.0.0.1',
        '127.',  # Any 127.x.x.x
        '0.0.0.0',
        '::1',  # IPv6 localhost
        '0:0:0:0:0:0:0:1',  # IPv6 localhost full
        'metadata.google.internal',  # Cloud metadata
        'metadata.azure.com',  # Azure metadata
        '169.254.169.254',  # AWS/GCP metadata
    ]
    
    # Check if any argument contains blocked localhost targets
    for arg in args:
        arg_lower = arg.lower()
        for blocked in BLOCKED_LOCALHOST:
            if blocked in arg_lower:
                raise HTTPException(
                    status_code=403,
                    detail=f"Access to localhost/internal server resources is not allowed for security reasons"
                )
    
    # Auto-agregar flags para evitar comandos infinitos
    if command == "ping":
        # Si no tiene el flag -c, agregar -c 4 automáticamente
        if "-c" not in args and "--count" not in args:
            args = ["-c", "4"] + args
    elif command == "traceroute":
        # Si no tiene el flag -m (max hops), agregar -m 15 automáticamente
        if "-m" not in args and "--max-hops" not in args:
            args = ["-m", "15"] + args
    
    # Validar número de argumentos (después de auto-agregar flags)
    if len(args) > config["max_args"]:
        raise HTTPException(
            status_code=400,
            detail=f"Too many arguments. Maximum {config['max_args']} allowed for {command}"
        )
    
    # Validar caracteres peligrosos
    dangerous_chars = [";", "&", "|", ">", "<", "`", "$", "\\n", "\\r"]
    for arg in args:
        for char in dangerous_chars:
            if char in arg:
                raise HTTPException(
                    status_code=400,
                    detail=f"Dangerous character '{char}' not allowed in arguments"
                )
    
    # Construir comando
    full_command = [command] + args
    command_str = " ".join(full_command)
    
    try:
        print(f"[CONSOLE] User {user_id} executing: {command_str}")
        start_time = time.time()
        
        # Ejecutar comando con timeout
        result = subprocess.run(
            full_command,
            capture_output=True,
            timeout=config["timeout"],
            text=True,
            shell=False  # IMPORTANTE: nunca usar shell=True
        )
        
        execution_time = time.time() - start_time
        
        output = result.stdout if result.stdout else ""
        error = result.stderr if result.stderr else ""
        
        # Limitar tamaño de output (máximo 50KB)
        max_output = 50000
        if len(output) > max_output:
            output = output[:max_output] + "\n\n[Output truncated - too large]"
        if len(error) > max_output:
            error = error[:max_output] + "\n\n[Error truncated - too large]"
        
        # AUDIT LOG: Save all console commands for security tracking
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs 
                (user_id, action_type, entity_type, action_details, success, execution_time, ip_address, user_agent, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """, (
                user_id,
                'console_command',
                command,
                json.dumps({
                    'command': command,
                    'arguments': args,
                    'output_size': len(output) + len(error)
                }),
                result.returncode == 0,
                round(execution_time, 2),
                client_ip,
                user_agent
            ))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as audit_error:
            # Don't fail the command if audit logging fails
            print(f"[WARNING] Failed to log console command: {audit_error}")
        
        return ConsoleResponse(
            success=result.returncode == 0,
            output=output,
            error=error,
            execution_time=round(execution_time, 2),
            command_executed=command_str
        )
        
    except subprocess.TimeoutExpired:
        # AUDIT LOG: Log timeout
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs 
                (user_id, action_type, entity_type, action_details, success, execution_time, error_message, ip_address, user_agent, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """, (
                user_id, 
                'console_command', 
                command, 
                json.dumps({'command': command, 'arguments': args}),
                False, 
                config["timeout"], 
                "Command timed out",
                client_ip,
                user_agent
            ))
            conn.commit()
            cursor.close()
            conn.close()
        except:
            pass
        raise HTTPException(
            status_code=408,
            detail=f"Command timed out after {config['timeout']} seconds"
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Command '{command}' not found. Please install it first."
        )
    except Exception as e:
        # AUDIT LOG: Log error
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs 
                (user_id, action_type, entity_type, action_details, success, error_message, ip_address, user_agent, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """, (
                user_id, 
                'console_command', 
                command, 
                json.dumps({'command': command, 'arguments': args}),
                False, 
                str(e),
                client_ip,
                user_agent
            ))
            conn.commit()
            cursor.close()
            conn.close()
        except:
            pass
        raise HTTPException(
            status_code=500,
            detail=f"Error executing command: {str(e)}"
        )


# ============================================================================
# AUDIT LOGS - SUPER ADMIN ONLY
# ============================================================================

class AuditLogResponse(BaseModel):
    id: int
    user_id: str
    username: str
    email: str
    role: str
    action_type: str
    entity_type: Optional[str]
    entity_id: Optional[str]
    action_details: Optional[dict]
    success: bool
    error_message: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    execution_time: Optional[float]
    created_at: str

class AuditLogsListResponse(BaseModel):
    logs: List[AuditLogResponse]
    total: int
    page: int
    per_page: int
    total_pages: int

@app.get("/audit-logs", response_model=AuditLogsListResponse)
async def get_audit_logs(
    page: int = 1,
    per_page: int = 50,
    action_type: Optional[str] = None,
    user_id: Optional[str] = None,
    success: Optional[bool] = None,
    current_user: dict = Depends(require_super_admin)
):
    """
    Get audit logs (SUPER_ADMIN only)
    Supports pagination and filtering
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Build WHERE clause
        where_conditions = []
        params = []
        
        if action_type:
            where_conditions.append("a.action_type = %s")
            params.append(action_type)
        
        if user_id:
            where_conditions.append("a.user_id = %s")
            params.append(user_id)
        
        if success is not None:
            where_conditions.append("a.success = %s")
            params.append(success)
        
        where_clause = " AND " + " AND ".join(where_conditions) if where_conditions else ""
        
        # Get total count
        count_query = f"""
            SELECT COUNT(*) as total
            FROM audit_logs a
            WHERE 1=1 {where_clause}
        """
        cursor.execute(count_query, params)
        total = cursor.fetchone()['total']
        
        # Calculate pagination
        total_pages = (total + per_page - 1) // per_page
        offset = (page - 1) * per_page
        
        # Get paginated logs
        query = f"""
            SELECT 
                a.id,
                a.user_id,
                u.username,
                u.email,
                u.role,
                a.action_type,
                a.entity_type,
                a.entity_id,
                a.action_details,
                a.success,
                a.error_message,
                a.ip_address,
                a.user_agent,
                a.execution_time,
                a.created_at
            FROM audit_logs a
            JOIN User u ON a.user_id = u.id
            WHERE 1=1 {where_clause}
            ORDER BY a.created_at DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, params + [per_page, offset])
        logs = cursor.fetchall()
        
        # Format logs
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                "id": log['id'],
                "user_id": log['user_id'],
                "username": log['username'],
                "email": log['email'],
                "role": log['role'],
                "action_type": log['action_type'],
                "entity_type": log['entity_type'],
                "entity_id": log['entity_id'],
                "action_details": json.loads(log['action_details']) if log['action_details'] else None,
                "success": bool(log['success']),
                "error_message": log['error_message'],
                "ip_address": log['ip_address'],
                "user_agent": log['user_agent'],
                "execution_time": float(log['execution_time']) if log['execution_time'] else None,
                "created_at": log['created_at'].isoformat() if log['created_at'] else None
            })
        
        cursor.close()
        conn.close()
        
        return {
            "logs": formatted_logs,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch audit logs: {str(e)}"
        )

@app.get("/audit-logs/stats")
async def get_audit_stats(
    current_user: dict = Depends(require_super_admin)
):
    """Get audit statistics (SUPER_ADMIN only)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Total actions
        cursor.execute("SELECT COUNT(*) as total FROM audit_logs")
        total_actions = cursor.fetchone()['total']
        
        # Actions today
        cursor.execute("""
            SELECT COUNT(*) as total 
            FROM audit_logs 
            WHERE DATE(created_at) = CURDATE()
        """)
        today_actions = cursor.fetchone()['total']
        
        # Failed actions
        cursor.execute("SELECT COUNT(*) as total FROM audit_logs WHERE success = FALSE")
        failed_actions = cursor.fetchone()['total']
        
        # Top action types
        cursor.execute("""
            SELECT action_type, COUNT(*) as count
            FROM audit_logs
            GROUP BY action_type
            ORDER BY count DESC
            LIMIT 5
        """)
        top_actions = cursor.fetchall()
        
        # Most active users
        cursor.execute("""
            SELECT 
                u.username,
                u.email,
                COUNT(*) as action_count
            FROM audit_logs a
            JOIN User u ON a.user_id = u.id
            WHERE a.created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            GROUP BY u.username, u.email
            ORDER BY action_count DESC
            LIMIT 5
        """)
        active_users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return {
            "total_actions": total_actions,
            "today_actions": today_actions,
            "failed_actions": failed_actions,
            "top_action_types": top_actions,
            "most_active_users": active_users
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch audit stats: {str(e)}"
        )


# ============================================================================
# USER API KEYS MANAGEMENT
# ============================================================================

class UserApiKeyRequest(BaseModel):
    provider: str  # 'openai', 'anthropic', 'gemini'
    apiKey: str


def mask_api_key(key: Optional[str]) -> Optional[str]:
    """Mask API key for display, showing only last 4 characters"""
    if not key:
        return None
    if len(key) <= 8:
        return "***" + key[-2:]
    return "***" + key[-4:]


@app.get("/users/me/api-keys")
async def get_user_api_keys(
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Get current user's API key status (masked) and aiKeySource"""
    user = db.query(DBUser).filter(DBUser.id == current_user["id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Decrypt and mask keys for display
    openai_masked = None
    anthropic_masked = None
    gemini_masked = None
    
    if user.ownOpenaiKey:
        decrypted = decrypt_api_key(user.ownOpenaiKey)
        openai_masked = mask_api_key(decrypted)
    
    if user.ownAnthropicKey:
        decrypted = decrypt_api_key(user.ownAnthropicKey)
        anthropic_masked = mask_api_key(decrypted)
    
    if user.ownGeminiKey:
        decrypted = decrypt_api_key(user.ownGeminiKey)
        gemini_masked = mask_api_key(decrypted)
    
    return {
        "aiKeySource": getattr(user, 'aiKeySource', 'organization'),
        "canUseAI": user.canUseAI,
        "aiAnalysisEnabled": user.aiAnalysisEnabled,
        "keys": {
            "openai": {
                "configured": bool(user.ownOpenaiKey),
                "masked": openai_masked
            },
            "anthropic": {
                "configured": bool(user.ownAnthropicKey),
                "masked": anthropic_masked
            },
            "gemini": {
                "configured": bool(user.ownGeminiKey),
                "masked": gemini_masked
            }
        }
    }


@app.put("/users/me/api-keys/{provider}")
async def set_user_api_key(
    provider: str,
    request: Request,
    key_request: UserApiKeyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Set user's own API key for a specific provider"""
    if provider not in ('openai', 'anthropic', 'gemini'):
        raise HTTPException(status_code=400, detail="Invalid provider. Must be 'openai', 'anthropic', or 'gemini'")
    
    user = db.query(DBUser).filter(DBUser.id == current_user["id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if user is allowed to use AI
    if not user.canUseAI:
        raise HTTPException(status_code=403, detail="AI access not permitted for this account")
    
    # Encrypt and store the key
    encrypted_key = encrypt_api_key(key_request.apiKey)
    
    if provider == 'openai':
        user.ownOpenaiKey = encrypted_key
    elif provider == 'anthropic':
        user.ownAnthropicKey = encrypted_key
    elif provider == 'gemini':
        user.ownGeminiKey = encrypted_key
    
    user.updatedAt = datetime.utcnow()
    db.commit()
    
    # Capture IP and user-agent for audit
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    log_audit(
        user_id=current_user["id"],
        action_type='api_key_update',
        entity_type='user',
        entity_id=current_user["id"],
        action_details={'provider': provider, 'action': 'set'},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {"success": True, "message": f"{provider.capitalize()} API key saved successfully"}


@app.delete("/users/me/api-keys/{provider}")
async def delete_user_api_key(
    provider: str,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
):
    """Delete user's API key for a specific provider"""
    if provider not in ('openai', 'anthropic', 'gemini'):
        raise HTTPException(status_code=400, detail="Invalid provider. Must be 'openai', 'anthropic', or 'gemini'")
    
    user = db.query(DBUser).filter(DBUser.id == current_user["id"]).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if provider == 'openai':
        user.ownOpenaiKey = None
    elif provider == 'anthropic':
        user.ownAnthropicKey = None
    elif provider == 'gemini':
        user.ownGeminiKey = None
    
    user.updatedAt = datetime.utcnow()
    db.commit()
    
    # Capture IP and user-agent for audit
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    log_audit(
        user_id=current_user["id"],
        action_type='api_key_delete',
        entity_type='user',
        entity_id=current_user["id"],
        action_details={'provider': provider, 'action': 'delete'},
        success=True,
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    return {"success": True, "message": f"{provider.capitalize()} API key deleted successfully"}


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    workers = int(os.getenv("API_WORKERS", "4"))

    print(f"""
╔═══════════════════════════════════════════════════════════════════╗
║           REDSCANAI API SERVER v{API_VERSION}                ║
║                    FastAPI Backend Service                        ║
╚═══════════════════════════════════════════════════════════════════╝

Starting server on {host}:{port}
Workers: {workers}
Docs: http://{host}:{port}/docs
""")

    uvicorn.run(
        "api_server:app",
        host=host,
        port=port,
        workers=workers,
        reload=False
    )
