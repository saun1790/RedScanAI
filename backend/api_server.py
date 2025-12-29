#!/usr/bin/env python3
"""
OPT - OpenPenTest - FastAPI Backend Server
Provides REST API for frontend to interact with security scanners
"""

import os
import sys
import json
import asyncio
import uuid
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field, HttpUrl
import uvicorn
from sqlalchemy.orm import Session

# Import our scanners
from owasp_auditor import OWASPAuditor
from ai_vulnerability_analyzer import AIVulnerabilityAnalyzer

# Import Celery app
from celery_app import celery_app, run_scan, cancel_scan

# Import database
from database import (
    get_db, init_db, Scan as DBScan, User as DBUser,
    ScanStatus as DBScanStatus, get_scan_by_id, create_scan as db_create_scan,
    update_scan as db_update_scan, get_all_scans
)
from encryption import encrypt_api_key, decrypt_api_key

# ============================================================================
# CONFIGURATION
# ============================================================================

API_VERSION = "4.0"
API_TITLE = "OPT - OpenPenTest API"
API_DESCRIPTION = "REST API for comprehensive web security auditing with AI analysis"

# Get configuration from environment
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
# Use absolute path based on the location of this file
BACKEND_DIR = Path(__file__).parent.absolute()
SCAN_RESULTS_DIR = Path(os.getenv("SCAN_RESULTS_DIR", str(BACKEND_DIR / "scans")))
MAX_CONCURRENT_SCANS = int(os.getenv("MAX_CONCURRENT_SCANS", "3"))

# Create scan results directory (with parent directories if needed)
SCAN_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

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
    ai_api_key: Optional[str] = Field(None, description="API key for AI provider")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional scan options")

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
    output_dir: str

class ScheduledScanRequest(BaseModel):
    endpointId: str = Field(..., description="ID of the endpoint to scan")
    scheduledAt: datetime = Field(..., description="When to execute the scan (ISO 8601 with timezone)")
    timezone: str = Field("UTC", description="Timezone for the scheduled time")
    targetType: Optional[str] = Field(None, description="Override endpoint target type")
    technologies: Optional[List[str]] = Field(None, description="Override endpoint technologies")
    database: Optional[str] = Field(None, description="Override endpoint database")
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
    # Get total scans from database
    total_scans = db.query(DBScan).count()

    # Get active scans (RUNNING or QUEUED) from database
    active_scans_count = db.query(DBScan).filter(
        DBScan.status.in_(['RUNNING', 'QUEUED'])
    ).count()

    # Get Celery stats
    celery_stats = celery_app.control.inspect().stats()
    active_workers = len(celery_stats) if celery_stats else 0

    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_scans": active_scans_count,
        "total_scans": total_scans,
        "celery_workers": active_workers,
        "redis_connected": True  # If we get here, Redis is working
    }

@app.post("/scans", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
async def create_scan(request: ScanRequest, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Create and start a new security scan using Celery"""

    # Generate scan ID (backend scan ID - UUID format)
    backend_scan_id = str(uuid.uuid4())

    # Get user from database
    if user_id:
        user = db.query(DBUser).filter(DBUser.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
    else:
        # Get or create system user (for backend-initiated scans without user_id)
        user = db.query(DBUser).filter(DBUser.email == "system@backend").first()
        if not user:
            # Create system user
            from database import UserRole
            user = DBUser(
                id=str(uuid.uuid4()),
                email="system@backend",
                name="Backend System",
                role=UserRole.SUPER_ADMIN.value,
                isActive=True,
                canUseAI=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    # Get AI API key from user's database record if AI is enabled
    ai_api_key = request.ai_api_key  # Use provided key if given (backward compatibility)
    if request.use_ai and request.ai_provider and request.ai_provider != AIProvider.NONE:
        if not ai_api_key:
            # Get encrypted API key from user's database record and decrypt it
            encrypted_key = None
            if request.ai_provider == AIProvider.OPENAI:
                encrypted_key = user.openaiApiKey
            elif request.ai_provider == AIProvider.ANTHROPIC:
                encrypted_key = user.anthropicApiKey
            elif request.ai_provider == AIProvider.GEMINI:
                encrypted_key = user.googleApiKey
            
            if not encrypted_key:
                raise HTTPException(
                    status_code=400, 
                    detail=f"No API key configured for {request.ai_provider.value}. Please configure it in Settings."
                )
            
            # Decrypt the API key for use
            ai_api_key = decrypt_api_key(encrypted_key)
            if not ai_api_key:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to decrypt API key. Contact administrator."
                )

    # Parse AI provider to match DB enum format
    ai_provider_db = None
    if request.ai_provider and request.ai_provider != AIProvider.NONE:
        ai_provider_db = request.ai_provider.value.upper()

    # Create scan in database
    scan_data = {
        "id": str(uuid.uuid4()),  # Prisma ID
        "userId": user.id,
        "backendScanId": backend_scan_id,
        "target": str(request.target),
        "status": "QUEUED",
        "progress": 0,
        "useAI": request.use_ai,
        "aiProvider": ai_provider_db,
        "aiModel": None,  # Will be set by AI analysis if used
        "createdAt": datetime.now()
    }

    # Add scan configuration from options
    if request.options:
        if "target_type" in request.options:
            scan_data["targetType"] = request.options["target_type"]
        if "technologies" in request.options:
            import json
            scan_data["technologies"] = json.dumps(request.options["technologies"])
        if "database_type" in request.options:
            scan_data["database"] = request.options["database_type"]

    scan = db_create_scan(db, scan_data)

    # Enqueue scan task in Celery (persistent queue)
    task = run_scan.apply_async(
        args=[
            backend_scan_id,
            str(request.target),
            request.use_ai,
            request.ai_provider.value if request.ai_provider else "none",
            request.ai_api_key,
            request.options or {}
        ],
        task_id=backend_scan_id,  # Use scan_id as Celery task_id for tracking
        queue='scans'
    )

    print(f"[API] Scan {backend_scan_id} enqueued in Celery (task_id: {task.id})")

    return ScanResponse(
        scan_id=backend_scan_id,
        status=ScanStatus.QUEUED,
        target=str(request.target),
        created_at=scan.createdAt,
        message=f"Scan queued successfully. Track progress at /scans/{backend_scan_id}"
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
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Cancel or delete a scheduled scan - optionally filter by user_id for authorization"""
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
    
    return {"message": "Scheduled scan cancelled successfully", "deleted": False}

@app.get("/scans/{scan_id}", response_model=ScanStatusResponse)
async def get_scan_status(scan_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Get status of a specific scan - optionally filter by user_id for authorization"""
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if user_id and scan.userId != user_id:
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
                for json_file in output_dir.glob("*.json"):
                    if json_file.name == "ai_vulnerability_analysis.json":
                        continue
                    try:
                        with open(json_file, 'r') as f:
                            data = json.load(f)
                            if "vulnerabilities" in data:
                                all_vulns.extend(data["vulnerabilities"])
                    except:
                        continue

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
        error=scan.error
    )

@app.get("/scans/{scan_id}/results")
async def get_scan_results(scan_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Get detailed results of a completed scan - optionally filter by user_id for authorization"""
    from vulnerability_enhancer import enhance_vulnerability_list

    # Get scan from database or check disk
    scan = get_scan_by_id(db, scan_id)
    
    # Authorization check: if user_id provided and scan exists, verify ownership
    if scan and user_id and scan.userId != user_id:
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
        "created_at": scan.createdAt.isoformat() if scan and scan.createdAt else None,
        "completed_at": scan.completedAt.isoformat() if scan and scan.completedAt else None,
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

    # Load vulnerability files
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
    db: Session = Depends(get_db)
):
    """List scans with optional filtering by status and user_id"""
    # Build query
    query = db.query(DBScan)

    # Filter by user_id if provided (for regular users)
    # SUPER_ADMIN can see all scans by not providing user_id
    if user_id:
        query = query.filter(DBScan.userId == user_id)

    # Filter by status if provided
    if status:
        query = query.filter(DBScan.status == status.value.upper())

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
                "created_at": s.createdAt.isoformat(),
                "started_at": s.startedAt.isoformat() if s.startedAt else None,
                "completed_at": s.completedAt.isoformat() if s.completedAt else None,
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
                "ai_model": s.aiModel
            }
            for s in scans
        ]
    }

@app.delete("/scans/{scan_id}")
async def delete_scan(scan_id: str, db: Session = Depends(get_db)):
    """Delete a scan and its results"""
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")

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

    return {"message": f"Scan {scan_id} deleted successfully"}

@app.post("/scans/{scan_id}/cancel")
async def cancel_scan_endpoint(scan_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Cancel a running or queued scan using Celery revoke - optionally filter by user_id for authorization"""
    scan = get_scan_by_id(db, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    # Authorization check: if user_id provided, verify scan ownership
    if user_id and scan.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only cancel your own scans")

    # Can only cancel running or queued scans
    current_status = scan.status.upper() if hasattr(scan.status, 'upper') else scan.status
    if current_status not in ["RUNNING", "QUEUED"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel a scan with status: {current_status}"
        )

    backend_id = scan.backendScanId or scan.id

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

    print(f"[!] Scan {scan_id} cancelled by user", flush=True)

    return {
        "message": f"Scan {scan_id} cancelled successfully",
        "scan_id": backend_id,
        "status": "CANCELLED"
    }

@app.get("/scans/{scan_id}/download/{file_type}")
async def download_scan_report(scan_id: str, file_type: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Download scan report in specified format - optionally filter by user_id for authorization"""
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

    return FileResponse(
        path=file_path,
        filename=f"scan_{scan_id}_{file_type}.{file_path.suffix.lstrip('.')}",
        media_type="application/octet-stream"
    )

@app.post("/scans/{scan_id}/export-pdf")
async def export_scan_pdf(scan_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Generate and download PDF report for a completed scan - optionally filter by user_id for authorization"""
    from pdf_report_generator import generate_pdf_report
    from vulnerability_enhancer import enhance_vulnerability_list
    from fastapi.responses import StreamingResponse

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
        'created_at': scan.createdAt.isoformat() if scan and scan.createdAt else datetime.now().isoformat(),
        'completed_at': scan.completedAt.isoformat() if scan and scan.completedAt else None,
        'vulnerabilities': enhanced_vulnerabilities,
        'metadata': {}
    }

    try:
        # Generate PDF
        pdf_buffer = generate_pdf_report(scan_data)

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
async def get_tools_status():
    """Get status of installed security tools"""
    import shutil

    tools = [
        "nmap", "nikto", "sqlmap", "dirb", "gobuster", "wpscan",
        "testssl.sh", "whatweb", "wafw00f", "sslyze", "nuclei",
        "ffuf", "subfinder", "httpx", "wapiti"
    ]

    status = {}
    for tool in tools:
        status[tool] = shutil.which(tool) is not None

    return {
        "tools": status,
        "total": len(tools),
        "installed": sum(status.values()),
        "missing": len(tools) - sum(status.values())
    }


@app.get("/tools/versions")
async def get_tools_versions():
    """Get installed security tools with their versions"""
    import shutil
    import re

    # Tool definitions - Only CORE tools that are required
    # Optional external tools removed - we have built-in Python scanners instead:
    # - SSLyze/testssl.sh → ssl_certificate_scanner.py
    # - WPScan → wordpress_scanner.py
    # - Whatweb → advanced_tech_detector.py
    # - Wafw00f → waf_evasion.py
    tool_configs = [
        {"name": "Nmap", "cmd": "nmap", "version_args": ["--version"], "pattern": r"Nmap version ([\d.]+)"},
        {"name": "Nikto", "cmd": "nikto", "version_args": ["-Version"], "pattern": r"([\d.]+)"},
        {"name": "Nuclei", "cmd": "nuclei", "version_args": ["-version"], "pattern": r"Version:\s*v?([\d.]+)"},
        {"name": "SQLMap", "cmd": "sqlmap", "version_args": ["--version"], "pattern": r"([\d.]+(?:#stable|#dev)?)"},
        {"name": "Subfinder", "cmd": "subfinder", "version_args": ["-version"], "pattern": r"Version:\s*v?([\d.]+)"},
        {"name": "Gobuster", "cmd": "gobuster", "version_args": ["--version"], "pattern": r"version\s+([\d.]+)"},
        {"name": "Httpx", "cmd": "httpx", "version_args": ["-version"], "pattern": r"Current Version:\s*v?([\d.]+)"},
    ]

    results = []
    for tool in tool_configs:
        tool_path = shutil.which(tool["cmd"])
        installed = tool_path is not None
        version = None

        if installed:
            try:
                result = subprocess.run(
                    [tool["cmd"]] + tool["version_args"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                output = result.stdout + result.stderr
                match = re.search(tool["pattern"], output)
                if match:
                    version = match.group(1)
            except Exception:
                pass

        results.append({
            "name": tool["name"],
            "installed": installed,
            "version": version
        })

    return {"tools": results}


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
    request: EndpointRequest,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Create a new endpoint for scanning - requires user_id"""
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    try:
        # Validate and normalize URL
        normalized_url, endpoint_type = validate_and_normalize_url(request.url)
        
        endpoint_data = {
            "userId": user_id,
            "name": request.name,
            "url": normalized_url,
            "type": endpoint_type,
            "targetType": request.targetType,
            "technologies": json.dumps(request.technologies) if request.technologies else None,
            "database": request.database,
        }
        
        endpoint = create_endpoint(db, endpoint_data)
        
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
    user_id: Optional[str] = None,
    user_role: Optional[str] = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db)
):
    """List all endpoints - SUPER_ADMIN sees all, others see only their own"""
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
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
async def get_endpoint(endpoint_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Get endpoint by ID - optionally filter by user_id for authorization"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: if user_id provided, verify endpoint ownership
    if user_id and endpoint.userId != user_id:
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
    request: EndpointRequest,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Update an existing endpoint - optionally filter by user_id for authorization"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: if user_id provided, verify endpoint ownership
    if user_id and endpoint.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only update your own endpoints")
    
    try:
        normalized_url, endpoint_type = validate_and_normalize_url(request.url)
        
        update_data = {
            "name": request.name,
            "url": normalized_url,
            "type": endpoint_type,
            "targetType": request.targetType,
            "technologies": json.dumps(request.technologies) if request.technologies else None,
            "database": request.database,
        }
        
        updated = update_endpoint(db, endpoint_id, update_data)
        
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
async def delete_existing_endpoint(endpoint_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Delete (deactivate) an endpoint - optionally filter by user_id for authorization"""
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: if user_id provided, verify endpoint ownership
    if user_id and endpoint.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only delete your own endpoints")
    
    success = delete_endpoint(db, endpoint_id)
    if not success:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    return {"message": "Endpoint deleted successfully", "id": endpoint_id}


@app.post("/endpoints/{endpoint_id}/test")
async def test_endpoint_connectivity(endpoint_id: str, user_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Test if an endpoint is reachable - optionally filter by user_id for authorization"""
    import httpx
    
    endpoint = get_endpoint_by_id(db, endpoint_id)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    # Authorization check: if user_id provided, verify endpoint ownership
    if user_id and endpoint.userId != user_id:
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
    request: ScheduledScanRequest,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Schedule a scan for a specific time using Celery ETA - requires user_id"""
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id is required")
    
    # Validate endpoint exists and belongs to user
    endpoint = get_endpoint_by_id(db, request.endpointId)
    if not endpoint:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    
    if endpoint.userId != user_id:
        raise HTTPException(status_code=403, detail="Access denied - you can only schedule scans for your own endpoints")
    
    # Make sure scheduledAt is timezone-aware, use request timezone
    scheduled_at = request.scheduledAt
    if scheduled_at.tzinfo is None:
        # Parse timezone from request (e.g., "America/Bogota")
        import pytz
        try:
            tz = pytz.timezone(request.timezone)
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
    
    # Create scheduled scan record
    scheduled_data = {
        "userId": user_id,
        "endpointId": request.endpointId,
        "scheduledAt": scheduled_at,
        "timezone": request.timezone,
        "targetType": request.targetType or endpoint.targetType,
        "technologies": json.dumps(request.technologies) if request.technologies else endpoint.technologies,
        "database": request.database or endpoint.database,
        "useAI": request.useAI,
        "aiProvider": request.aiProvider,
        "aiModel": request.aiModel,
        "status": ScheduledScanStatus.PENDING.value,
    }
    
    scheduled = create_scheduled_scan(db, scheduled_data)
    
    # Create the scan options
    scan_options = {
        "target_type": request.targetType or endpoint.targetType or "web",
        "technologies": request.technologies or (json.loads(endpoint.technologies) if endpoint.technologies else []),
        "database": request.database or endpoint.database,
    }
    
    # Convert scheduled_at to UTC for Celery eta
    # Celery expects eta in UTC timezone
    scheduled_at_utc = scheduled_at.astimezone(timezone.utc)
    
    # Schedule the Celery task with ETA
    task = run_scan.apply_async(
        args=[
            scheduled.id,  # Use scheduled scan ID
            endpoint.url,
            request.useAI,
            request.aiProvider or "",
            request.aiApiKey or "",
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
# USER SETTINGS / API KEYS
# ============================================================================

class ApiKeysResponse(BaseModel):
    openaiApiKey: Optional[str] = None
    anthropicApiKey: Optional[str] = None
    googleApiKey: Optional[str] = None

class ApiKeysUpdateRequest(BaseModel):
    openaiApiKey: Optional[str] = None
    anthropicApiKey: Optional[str] = None
    googleApiKey: Optional[str] = None

@app.get("/users/{user_id}/api-keys", response_model=ApiKeysResponse)
async def get_user_api_keys(
    user_id: str,
    requesting_user_id: Optional[str] = None,
    requesting_user_role: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get API keys for a user - users can only view their own keys"""
    # Get target user
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify user is accessing their own keys
    if requesting_user_id != user_id:
        raise HTTPException(status_code=403, detail="You can only view your own API keys")
    
    # Decrypt and return API keys
    return ApiKeysResponse(
        openaiApiKey=decrypt_api_key(user.openaiApiKey),
        anthropicApiKey=decrypt_api_key(user.anthropicApiKey),
        googleApiKey=decrypt_api_key(user.googleApiKey)
    )

@app.put("/users/{user_id}/api-keys")
async def update_user_api_keys(
    user_id: str,
    request: ApiKeysUpdateRequest,
    requesting_user_id: Optional[str] = None,
    requesting_user_role: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Update API keys for a user - users can only modify their own keys"""
    # Get target user
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify user is modifying their own keys
    if requesting_user_id != user_id:
        raise HTTPException(status_code=403, detail="You can only modify your own API keys")
    
    # Encrypt and update keys (only if provided)
    if request.openaiApiKey is not None:
        user.openaiApiKey = encrypt_api_key(request.openaiApiKey) if request.openaiApiKey else None
    if request.anthropicApiKey is not None:
        user.anthropicApiKey = encrypt_api_key(request.anthropicApiKey) if request.anthropicApiKey else None
    if request.googleApiKey is not None:
        user.googleApiKey = encrypt_api_key(request.googleApiKey) if request.googleApiKey else None
    
    user.updatedAt = datetime.utcnow()
    db.commit()
    
    return {"message": "API keys updated successfully", "user_id": user_id}

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    workers = int(os.getenv("API_WORKERS", "4"))

    print(f"""
╔═══════════════════════════════════════════════════════════════════╗
║           OPT - OPENPENTEST API SERVER v{API_VERSION}                ║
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
