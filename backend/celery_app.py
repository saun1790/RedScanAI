#!/usr/bin/env python3
"""
Celery Application for RedScanAI
Handles background tasks for security scanning with retry logic and monitoring
"""

import json
import os
import signal
import sys
import time
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager
from celery import Celery, Task, signals
from celery.exceptions import Ignore
from celery.schedules import crontab
from kombu import Queue
from dotenv import load_dotenv

from ai.prompt_manager import ensure_prompts_dir
from ai.self_refine_analyzer import SelfRefineAnalyzer
from score_calculator import calculate_risk_scores
from ai_agents.agent_loader import AgentLoader

# Load environment variables from parent directory
BASE_DIR = Path(__file__).parent
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Ensure local modules (e.g., encryption.py) are importable when Celery is launched from other directories
for path in (BASE_DIR, BASE_DIR.parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

env_path = BASE_DIR.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Registry for tracking child process groups per scan so we can kill them from API/cancel flows
PROCESS_REGISTRY_DIR = LOGS_DIR / 'process_groups'
PROCESS_REGISTRY_DIR.mkdir(parents=True, exist_ok=True)


def _registry_file(scan_id: str) -> Path:
    return PROCESS_REGISTRY_DIR / f"{scan_id}.json"


def _load_registered_pgs(scan_id: str) -> set[int]:
    path = _registry_file(scan_id)
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text())
        pgids = data.get('pgids', []) if isinstance(data, dict) else data
        return {int(p) for p in pgids}
    except Exception:
        return set()


def _persist_registered_pgs(scan_id: str, pgids: set[int]):
    path = _registry_file(scan_id)
    if not pgids:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass
        return
    try:
        path.write_text(json.dumps({'pgids': sorted(pgids)}))
    except Exception:
        pass


def register_process_group(scan_id: str, pgid: int):
    pgids = _load_registered_pgs(scan_id)
    pgids.add(int(pgid))
    _persist_registered_pgs(scan_id, pgids)


def unregister_process_group(scan_id: str, pgid: int):
    pgids = _load_registered_pgs(scan_id)
    pgids.discard(int(pgid))
    _persist_registered_pgs(scan_id, pgids)


def kill_registered_process_groups(scan_id: str, reason: str = "cancel", sig: int = signal.SIGTERM, force_after: float = 5.0) -> list[int]:
    pgids = _load_registered_pgs(scan_id)
    if not pgids:
        return []

    killed: list[int] = []
    print(f"[SCAN {scan_id}] Killing registered child process groups due to {reason}...")

    for pgid in list(pgids):
        try:
            os.killpg(pgid, sig)
            killed.append(pgid)
        except ProcessLookupError:
            unregister_process_group(scan_id, pgid)
        except Exception as exc:  # noqa: BLE001
            print(f"[SCAN {scan_id}] Failed to send signal {sig} to pgid {pgid}: {exc}")

    time.sleep(force_after)

    for pgid in list(pgids):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            unregister_process_group(scan_id, pgid)
        except Exception:
            pass

    _persist_registered_pgs(scan_id, set())
    return killed


def _classify_ai_vulnerability_type(leftover: dict) -> str:
    """
    Classify AI-generated vulnerability type based on its content.
    Fixes the bug where AI returns 'unknown' type and it gets misclassified as SQL Injection.
    """
    vuln_type = leftover.get("vulnerability_type", "")
    description = leftover.get("validation_reasoning", "") or ""
    original_desc = leftover.get("original_vulnerability", {}).get("description", "") or ""
    
    # Combine all text for matching
    all_text = f"{vuln_type} {description} {original_desc}".lower()
    
    # If type is already specific (not 'unknown'), use it
    if vuln_type and vuln_type.lower() not in ['unknown', 'ai-detected issue', '']:
        return vuln_type
    
    # Classify based on content - Security Headers (most common AI finding)
    security_header_terms = [
        'content-security-policy', 'csp', 'strict-transport-security', 'hsts',
        'x-frame-options', 'x-content-type-options', 'x-xss-protection',
        'referrer-policy', 'permissions-policy', 'security header', 'missing header',
        'header missing', 'no csp', 'csp header'
    ]
    if any(term in all_text for term in security_header_terms):
        return "Security Misconfiguration: Missing Security Headers"
    
    # SQL Injection
    if any(term in all_text for term in ['sql injection', 'sqli', 'sql query', 'database injection']):
        return "SQL Injection"
    
    # XSS
    if any(term in all_text for term in ['xss', 'cross-site scripting', 'script injection']):
        return "Cross-Site Scripting (XSS)"
    
    # CSRF
    if any(term in all_text for term in ['csrf', 'cross-site request forgery']):
        return "Cross-Site Request Forgery (CSRF)"
    
    # Sensitive Data Exposure
    if any(term in all_text for term in ['.git', 'exposed', 'disclosure', 'sensitive file', 'credentials']):
        return "Sensitive Data Exposure"
    
    # Information Disclosure
    if any(term in all_text for term in ['version disclosure', 'server version', 'x-powered-by']):
        return "Information Disclosure"
    
    # Authentication issues
    if any(term in all_text for term in ['authentication', 'login', 'brute force', 'password']):
        return "Authentication Issue"
    
    # Generic security misconfiguration
    if any(term in all_text for term in ['misconfiguration', 'configuration', 'insecure']):
        return "Security Misconfiguration"
    
    # Default to AI-detected issue (not SQL injection!)
    return "AI-detected Security Issue"


def merge_ai_validations(vulnerabilities: list[dict], ai_analysis: dict | None) -> list[dict]:
    """Merge AI validation results into scanner vulnerabilities and return a unified list."""

    merged: list[dict] = []

    if not vulnerabilities:
        return merged

    if not ai_analysis or not ai_analysis.get("validations"):
        return [v.copy() for v in vulnerabilities]

    remaining_validations = [val.copy() for val in ai_analysis.get("validations", [])]

    def normalize_url(raw: str | None) -> str:
        if not raw:
            return ""
        clean = str(raw).split("?")[0].split("#")[0].strip()
        return clean.lower()

    def normalize_text(text: str | None) -> str:
        """Normalize text for fuzzy matching"""
        if not text:
            return ""
        return text.lower().strip()

    for vuln in vulnerabilities:
        candidate = vuln.copy()
        match = None
        vuln_url = normalize_url(candidate.get("url") or candidate.get("location"))
        vuln_type = normalize_text(candidate.get("type"))
        vuln_title = normalize_text(candidate.get("title"))
        vuln_desc = normalize_text(candidate.get("description"))

        for val in list(remaining_validations):
            val_type = normalize_text(val.get("vulnerability_type"))
            val_desc = normalize_text(val.get("original_vulnerability", {}).get("description"))
            
            # Skip if types don't match (unless val_type is 'unknown' which means AI couldn't classify)
            if val_type and val_type != "unknown" and vuln_type and val_type != vuln_type:
                continue

            ai_url = normalize_url(val.get("original_vulnerability", {}).get("url"))
            if ai_url and vuln_url and ai_url != vuln_url:
                continue

            # For "unknown" type validations, try to match by description
            if val_type == "unknown" and val_desc:
                # Check if the AI's description matches the vuln's description or title
                if val_desc in vuln_desc or val_desc in vuln_title:
                    match = val
                    remaining_validations.remove(val)
                    break
                # Also check if vuln description is in AI description
                if vuln_desc and vuln_desc in val_desc:
                    match = val
                    remaining_validations.remove(val)
                    break
                continue

            match = val
            remaining_validations.remove(val)
            break

        if match:
            ai_block = {
                "validated": match.get("validated", False),
                "is_false_positive": match.get("is_false_positive", False),
                "confidence": match.get("confidence"),
                "validation_reasoning": match.get("validation_reasoning") or match.get("ai_notes"),
                "exploit_code": match.get("exploit_code"),
                "poc_command": match.get("poc_command"),
                "remediation_code": match.get("remediation_code"),
                "ai_notes": match.get("ai_notes"),
                "provider": ai_analysis.get("provider"),
                "model": ai_analysis.get("model"),
                "total_attempts": match.get("total_attempts", 0),
                "duration": match.get("duration"),
                "evidence": match.get("evidence"),
                "ai_reasoning": match.get("ai_reasoning"),
            }

            candidate["ai_validation"] = ai_block

            if match.get("is_false_positive"):
                candidate["ai_disposition"] = "false_positive"
                candidate["severity"] = "INFO"
            elif match.get("severity_adjustment"):
                adj = str(match.get("severity_adjustment")).upper()
                # If AI says "unchanged", keep the original severity
                if adj == "UNCHANGED":
                    # Keep original severity from candidate, or fallback to original_vulnerability
                    original_sev = candidate.get("severity") or match.get("original_vulnerability", {}).get("severity")
                    if original_sev:
                        candidate["severity"] = str(original_sev).upper()
                else:
                    candidate["severity"] = adj

        merged.append(candidate)

    for leftover in remaining_validations:
        if leftover.get("is_false_positive"):
            continue

        # Skip AI-invented vulnerabilities with example.com URLs
        leftover_url = leftover.get("original_vulnerability", {}).get("url", "")
        if "example.com" in str(leftover_url).lower():
            continue
        
        # Skip if the URL doesn't match the target domain at all
        if leftover_url and not any(domain in str(leftover_url).lower() for domain in ["example.com"]):
            # This is fine, it's a real URL
            pass

        # Get severity, handling "unchanged" case
        sev_adj = str(leftover.get("severity_adjustment") or "").upper()
        if sev_adj == "UNCHANGED" or not sev_adj:
            severity = str(leftover.get("original_vulnerability", {}).get("severity") or "MEDIUM").upper()
        else:
            severity = sev_adj

        merged.append({
            "type": _classify_ai_vulnerability_type(leftover),
            "severity": severity,
            "description": leftover.get("validation_reasoning") or "AI detected potential risk",
            "source": "ai_analysis",
            "url": leftover.get("original_vulnerability", {}).get("url"),
            "ai_validation": {
                "validated": leftover.get("validated", True),
                "is_false_positive": leftover.get("is_false_positive", False),
                "confidence": leftover.get("confidence"),
                "validation_reasoning": leftover.get("validation_reasoning"),
                "exploit_code": leftover.get("exploit_code"),
                "poc_command": leftover.get("poc_command"),
                "remediation_code": leftover.get("remediation_code"),
                "ai_notes": leftover.get("ai_notes"),
                "provider": ai_analysis.get("provider"),
                "model": ai_analysis.get("model"),
            }
        })

    return merged

# Redis configuration
from urllib.parse import urlsplit, urlunsplit

raw_redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_parts = urlsplit(raw_redis_url)
path_parts = [p for p in redis_parts.path.strip("/").split("/") if p]
base_redis_url = urlunsplit((redis_parts.scheme, redis_parts.netloc, "", redis_parts.query, redis_parts.fragment))

# Use the first path segment as the broker DB if it's numeric; otherwise default to 0
broker_db = path_parts[0] if path_parts and path_parts[0].isdigit() else "0"
BROKER_URL = f"{base_redis_url}/{broker_db}"
BACKEND_URL = f"{base_redis_url}/1"  # Database 1 for results

AI_SELF_REFINE_ENABLED = os.getenv("AI_SELF_REFINE_ENABLED", "false").lower() in {"1", "true", "yes"}
AI_SELF_REFINE_MAX_FINDINGS = int(os.getenv("AI_SELF_REFINE_MAX_FINDINGS", "30"))
AI_SELF_REFINE_MAX_ITER = int(os.getenv("AI_SELF_REFINE_MAX_ITER", "2"))
AI_TOKEN_BUDGET_PER_FINDING = int(os.getenv("AI_TOKEN_BUDGET_PER_FINDING", "4000"))

ensure_prompts_dir()

# Create Celery app
celery_app = Celery(
    "opt_scanner",
    broker=BROKER_URL,
    backend=BACKEND_URL,
    include=['celery_app']  # Auto-discover tasks in this module
)

# Celery Configuration
# Worker/queue safety limits
VISIBILITY_TIMEOUT = int(os.getenv("CELERY_VISIBILITY_TIMEOUT", "14400"))  # 4 hours default
STALE_SCAN_MINUTES = int(os.getenv("STALE_SCAN_CANCEL_MINUTES", "90"))
PURGE_ON_WORKER_START = os.getenv("CELERY_PURGE_ON_START", "false").lower() not in {"0", "false", "no"}
USER_MAX_ACTIVE_SCANS = int(os.getenv("USER_MAX_ACTIVE_SCANS", "5"))
DISPATCH_INTERVAL_SECONDS = int(os.getenv("DISPATCH_INTERVAL_SECONDS", "30"))

celery_app.conf.update(
    # Task execution settings
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,

    # Task routing
    task_default_queue='scans',
    task_queues=(
        Queue('scans', routing_key='scan.#'),
        Queue('cleanup', routing_key='cleanup.#'),
    ),

    # Result backend settings
    result_expires=3600,  # Results expire after 1 hour
    result_backend_transport_options={'master_name': 'mymaster'},

    # Broker settings
    broker_transport_options={
        'visibility_timeout': VISIBILITY_TIMEOUT,  # Re-queue if not acked within this window
    },

    # Worker settings
    worker_prefetch_multiplier=1,  # One task at a time (for heavy scans)
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks (prevent memory leaks)

    # Task time limits
    task_soft_time_limit=7200,  # 2 hours soft limit (sends SIGTERM)
    task_time_limit=7500,  # 2 hours 5 minutes hard limit (sends SIGKILL)

    # Retry settings
    task_acks_late=True,  # Acknowledge task after completion (not before)
    task_reject_on_worker_lost=True,  # Re-queue if worker crashes

    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,

    # Beat schedule storage (Redis via redbeat - no SQLite needed)
    beat_scheduler='redbeat.RedBeatScheduler',
    redbeat_redis_url=BROKER_URL,
    redbeat_key_prefix='celery-beat:',

    # Beat schedule (periodic tasks)
    beat_schedule={
        'cleanup-zombie-scans': {
            'task': 'celery_app.cleanup_zombie_scans',
            'schedule': crontab(minute='*/30'),  # Every 30 minutes
            'options': {'queue': 'cleanup'},
        },
        'cleanup-old-results': {
            'task': 'celery_app.cleanup_old_results',
            'schedule': crontab(hour='3', minute='0'),  # Daily at 3 AM
            'options': {'queue': 'cleanup'},
        },
        'dispatch-queued-scans': {
            'task': 'celery_app.dispatch_queued_scans',
            'schedule': DISPATCH_INTERVAL_SECONDS,
            'options': {'queue': 'cleanup'},
        },
    },
)


def _kill_duplicate_beat_processes():
    """Kill any standalone celery beat processes to avoid conflicts with embedded beat (-B)."""
    import subprocess
    import os
    
    current_pid = os.getpid()
    killed = 0
    
    try:
        # Find all celery beat processes
        result = subprocess.run(
            ["pgrep", "-f", "celery.*beat"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            pids = [int(p.strip()) for p in result.stdout.strip().split("\n") if p.strip()]
            
            for pid in pids:
                # Do not kill ourselves or our parent
                if pid == current_pid or pid == os.getppid():
                    continue
                
                # Check if this is a standalone beat (not embedded -B)
                try:
                    cmdline_result = subprocess.run(
                        ["ps", "-p", str(pid), "-o", "args="],
                        capture_output=True,
                        text=True
                    )
                    cmdline = cmdline_result.stdout.strip()
                    
                    # Kill if it is a standalone beat (contains beat but not worker)
                    if "beat" in cmdline and "worker" not in cmdline:
                        os.kill(pid, 9)  # SIGKILL
                        killed += 1
                        print(f"[BOOT] Killed duplicate beat process: PID {pid}")
                except (ProcessLookupError, PermissionError):
                    pass
    except Exception as exc:
        print(f"[BOOT] Error checking for duplicate beat processes: {exc}")
    
    if killed:
        print(f"[BOOT] Killed {killed} duplicate beat process(es)")
    return killed



def _cancel_stale_scans_on_startup():
    """Cancel scans stuck in QUEUED/RUNNING for too long to avoid ghost tasks."""
    from sqlalchemy import text
    cancelled = 0
    with db_session() as db:
        try:
            sql = text(f"""
                UPDATE Scan
                SET status = 'CANCELLED',
                    error = 'Cancelled on worker start: stale queued/running scan',
                    completedAt = NOW()
                WHERE status IN ('QUEUED','RUNNING')
                  AND createdAt < NOW() - INTERVAL {STALE_SCAN_MINUTES} MINUTE
            """)
            result = db.execute(sql)
            db.commit()
            cancelled = result.rowcount
            if cancelled:
                print(f"[BOOT] Cancelled {cancelled} stale scan(s) on worker start")
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            print(f"[BOOT] Failed to cancel stale scans: {exc}")
    return cancelled


@signals.celeryd_init.connect
def bootstrap_worker(**kwargs):
    """Purge broker queue and cancel stale DB scans when the worker starts."""
    if PURGE_ON_WORKER_START:
        try:
            purged = celery_app.control.purge()
            print(f"[BOOT] Purged {purged} pending task(s) from broker on worker start")
        except Exception as exc:  # noqa: BLE001
            print(f"[BOOT] Queue purge failed: {exc}")

    _kill_duplicate_beat_processes()
    _cancel_stale_scans_on_startup()


@celery_app.task(name='celery_app.dispatch_queued_scans')
def dispatch_queued_scans():
    """Dispatch one queued scan per user if they have no RUNNING scans."""
    from sqlalchemy import text
    try:
        from encryption import decrypt_api_key
    except ModuleNotFoundError:
        from backend.encryption import decrypt_api_key
    dispatched = 0
    scheduled_dispatched = 0

    with db_session() as db:
        try:
            # Early exit: Check if there are ANY queued scans at all
            total_queued = db.execute(text("""
                SELECT COUNT(*) FROM Scan WHERE status = 'QUEUED'
            """)).scalar()
            
            # Early exit: Check if there are ANY scheduled scans due
            total_scheduled = db.execute(text("""
                SELECT COUNT(*) FROM ScheduledScan 
                WHERE status = 'QUEUED' AND scheduledAt <= NOW()
            """)).scalar()
            
            if total_queued == 0 and total_scheduled == 0:
                # Nothing to do - exit immediately without logging
                return {'dispatched': 0, 'scheduled_dispatched': 0}
            
            print(f"[DISPATCH] Found {total_queued} QUEUED scans, {total_scheduled} scheduled scans due")
            
            # Find users with queued scans
            queued_users = db.execute(text("""
                SELECT DISTINCT userId FROM Scan WHERE status = 'QUEUED'
            """)).fetchall()

            for row in queued_users:
                user_id = row.userId

                running = db.execute(text("""
                    SELECT COUNT(*) AS c FROM Scan
                    WHERE userId = :uid AND status = 'RUNNING'
                """), {'uid': user_id}).scalar()
                
                print(f"[DISPATCH] User {user_id[:10]}... has {running} RUNNING scans")

                if running > 0:
                    print(f"[DISPATCH] Skipping user {user_id[:10]}... (already has RUNNING scan)")
                    continue  # Respect 1-running-per-user

                # Oldest queued for this user
                scan = db.execute(text("""
                    SELECT id, backendScanId, target, useAI, aiProvider, userId
                    FROM Scan
                    WHERE userId = :uid AND status = 'QUEUED'
                    ORDER BY createdAt ASC
                    LIMIT 1
                """), {'uid': user_id}).first()

                if not scan:
                    continue

                # Fetch user and AI key source settings
                user_row = db.execute(text("""
                    SELECT id, aiKeySource, ownOpenaiKey, ownAnthropicKey, ownGeminiKey
                    FROM User WHERE id = :uid
                """), {'uid': user_id}).first()

                ai_api_key = None
                if scan.useAI and scan.aiProvider:
                    provider = scan.aiProvider.lower()
                    user_key_source = user_row.aiKeySource if user_row and hasattr(user_row, 'aiKeySource') else 'organization'
                    
                    if user_key_source == 'own':
                        # Use user's own encrypted keys
                        encrypted_key = None
                        if provider == 'openai':
                            encrypted_key = user_row.ownOpenaiKey if user_row else None
                        elif provider == 'anthropic':
                            encrypted_key = user_row.ownAnthropicKey if user_row else None
                        elif provider in {'gemini', 'google'}:
                            encrypted_key = user_row.ownGeminiKey if user_row else None
                        if encrypted_key:
                            ai_api_key = decrypt_api_key(encrypted_key)
                    else:
                        # Use global API keys from environment
                        if provider == 'openai':
                            ai_api_key = os.getenv("OPENAI_API_KEY")
                        elif provider == 'anthropic':
                            ai_api_key = os.getenv("ANTHROPIC_API_KEY")
                        elif provider in {'gemini', 'google'}:
                            ai_api_key = os.getenv("GEMINI_API_KEY")

                # Mark as RUNNING before dispatch to avoid double-enqueue when multiple dispatchers run
                updated = db.execute(text(
                    """
                    UPDATE Scan
                    SET status = 'RUNNING', startedAt = COALESCE(startedAt, NOW()), progress = 0
                    WHERE backendScanId = :bid AND status = 'QUEUED'
                    """
                ), {'bid': scan.backendScanId}).rowcount
                db.commit()

                if updated != 1:
                    # Another dispatcher already took it; skip to prevent duplicate run_scan tasks
                    continue

                celery_app.send_task(
                    'celery_app.run_scan',
                    args=[
                        scan.backendScanId,
                        scan.target,
                        bool(scan.useAI),
                        scan.aiProvider.lower() if scan.aiProvider else 'none',
                        ai_api_key,
                        {}
                    ],
                    task_id=scan.backendScanId,
                    queue='scans'
                )

                dispatched += 1

            # Resurrect scheduled scans that are due now (handles lost ETA tasks)
            scheduled_due = db.execute(text("""
                SELECT ss.id, ss.userId, ss.endpointId, ss.useAI, ss.aiProvider, ss.aiModel,
                       ss.targetType, ss.technologies, ss.database, ss.scheduledAt, e.url
                FROM ScheduledScan ss
                JOIN Endpoint e ON e.id = ss.endpointId
                WHERE ss.status = 'QUEUED'
                  AND ss.scheduledAt <= NOW()
                ORDER BY ss.scheduledAt ASC
            """)).fetchall()

            for ss in scheduled_due:
                # Skip if user already has a running scan
                running = db.execute(text("""
                    SELECT COUNT(*) FROM Scan
                    WHERE userId = :uid AND status = 'RUNNING'
                """), {'uid': ss.userId}).scalar()
                if running > 0:
                    continue

                # Fetch user keys once per scheduled scan
                user_row = db.execute(text("""
                    SELECT id, aiKeySource, ownOpenaiKey, ownAnthropicKey, ownGeminiKey
                    FROM User WHERE id = :uid
                """), {'uid': ss.userId}).first()

                ai_api_key = None
                if ss.useAI and ss.aiProvider:
                    provider = ss.aiProvider.lower()
                    user_key_source = user_row.aiKeySource if user_row and hasattr(user_row, 'aiKeySource') else 'organization'
                    
                    if user_key_source == 'own':
                        # Use user's own encrypted keys
                        encrypted_key = None
                        if provider == 'openai':
                            encrypted_key = user_row.ownOpenaiKey if user_row else None
                        elif provider == 'anthropic':
                            encrypted_key = user_row.ownAnthropicKey if user_row else None
                        elif provider in {'gemini', 'google'}:
                            encrypted_key = user_row.ownGeminiKey if user_row else None
                        if encrypted_key:
                            ai_api_key = decrypt_api_key(encrypted_key)
                    else:
                        # Use global API keys from environment
                        if provider == 'openai':
                            ai_api_key = os.getenv("OPENAI_API_KEY")
                        elif provider == 'anthropic':
                            ai_api_key = os.getenv("ANTHROPIC_API_KEY")
                        elif provider in {'gemini', 'google'}:
                            ai_api_key = os.getenv("GEMINI_API_KEY")

                options = {
                    'target_type': ss.targetType or 'web',
                    'technologies': json.loads(ss.technologies) if ss.technologies else [],
                    'database': ss.database,
                }

                result = celery_app.send_task(
                    'celery_app.run_scan',
                    args=[
                        ss.id,
                        ss.url,
                        bool(ss.useAI),
                        ss.aiProvider.lower() if ss.aiProvider else 'none',
                        ai_api_key,
                        options
                    ],
                    task_id=f"scheduled-{ss.id}",
                    queue='scans'
                )

                db.execute(text("""
                    UPDATE ScheduledScan
                    SET celeryTaskId = :tid
                    WHERE id = :sid
                """), {'tid': result.id, 'sid': ss.id})

                scheduled_dispatched += 1

            if scheduled_dispatched:
                db.commit()

            return {'dispatched': dispatched, 'scheduled_dispatched': scheduled_dispatched}

        except Exception as exc:  # noqa: BLE001
            db.rollback()
            print(f"[DISPATCH] Error dispatching queued scans: {exc}")
            raise


@contextmanager
def db_session():
    """
    Provide a transactional scope around a series of operations.
    Creates a NEW session each time to avoid stale connection issues.
    """
    try:
        from database import _session_factory, engine  # Use factory directly for fresh session
    except ModuleNotFoundError:
        from backend.database import _session_factory, engine

    # Create a fresh session (not from scoped_session) to avoid thread issues
    db = _session_factory()
    try:
        yield db
        db.commit()
    except Exception as e:
        # Always rollback on exception to prevent PendingRollbackError
        try:
            db.rollback()
        except Exception as rollback_error:
            print(f"[DB] Rollback failed: {rollback_error}")
        raise
    finally:
        # Force rollback and close to ensure clean state
        try:
            if db.is_active:
                db.rollback()
        except Exception:
            pass
        try:
            db.close()
        except Exception:
            pass


class ScanTask(Task):
    """Base task class with custom error handling - NO AUTORETRY"""

    autoretry_for = ()  # NO autoretry - evitar reintentos costosos 
    max_retries = 0     # NO reintentos
    retry_backoff = False
    retry_backoff_max = 0
    retry_jitter = False

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails after all retries"""
        try:
            from database import update_scan
        except ModuleNotFoundError:
            from backend.database import update_scan

        scan_id = args[0] if args else kwargs.get('scan_id')

        if scan_id:
            with db_session() as db:
                try:
                    update_scan(db, scan_id, {
                        'status': 'FAILED',
                        'error': f'Task failed after retries: {str(exc)[:500]}',
                        'completedAt': datetime.utcnow()
                    })
                except Exception as update_exc:
                    print(f"[CELERY] Failed to update scan status: {update_exc}")

        print(f"[CELERY] Task {task_id} failed permanently: {exc}")

    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried"""
        print(f"[CELERY] Task {task_id} retrying (attempt {self.request.retries + 1}): {exc}")

    def on_success(self, retval, task_id, args, kwargs):
        """Called when task completes successfully"""
        print(f"[CELERY] Task {task_id} completed successfully")


@celery_app.task(bind=True, base=ScanTask, name='celery_app.run_scan', 
                 autoretry_for=(), max_retries=0)  # No autoretry - evitar reintentos costosos
def run_scan(self, scan_id: str, target: str, use_ai: bool, ai_provider: str, ai_api_key: str, options: dict):
    """
    Main task to execute a security scan

    Args:
        scan_id: Unique scan identifier (can be ScheduledScan ID or Scan backendScanId)
        target: Target URL to scan
        use_ai: Whether to use AI analysis
        ai_provider: AI provider to use (openai, anthropic, gemini)
        ai_api_key: API key for AI provider
        options: Additional scan options
    """
    try:
        from database import (
            update_scan, get_scan_by_id, create_scan,
            get_scheduled_scan_by_id, update_scheduled_scan, ScheduledScanStatus
        )
    except ModuleNotFoundError:
        from backend.database import (
            update_scan, get_scan_by_id, create_scan,
            get_scheduled_scan_by_id, update_scheduled_scan, ScheduledScanStatus
        )

    try:
        from owasp_auditor import OWASPAuditor
    except ModuleNotFoundError:
        from backend.owasp_auditor import OWASPAuditor

    try:
        from enhanced_ai_analyzer import AIVulnerabilityAnalyzer  # Uses real AI APIs
    except ModuleNotFoundError:
        from backend.enhanced_ai_analyzer import AIVulnerabilityAnalyzer
    from pathlib import Path
    import uuid
    import requests
    import json
    import urllib3

    scheduled_scan_id = None
    actual_scan_id = scan_id

    verify_ssl = options.get('verify_ssl', os.getenv("SCANNER_VERIFY_SSL", "true").lower() not in {"0", "false", "no"})
    if not verify_ssl:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    command_timeout = int(options.get('command_timeout', 300))
    command_retries = int(options.get('command_retries', 0))

    process_groups: set[int] = set()

    def register_process(pid: int):
        try:
            process_groups.add(pid)
            register_process_group(scan_id, pid)
        except Exception:
            pass

    def unregister_process(pid: int):
        try:
            process_groups.discard(pid)
            unregister_process_group(scan_id, pid)
        except Exception:
            pass

    def kill_process_groups(reason: str = "cancel", sig: int = signal.SIGTERM, force_after: float = 5.0):
        pgids = set(process_groups) | _load_registered_pgs(scan_id)
        if not pgids:
            return
        print(f"[SCAN {scan_id}] Killing child process groups due to {reason}...")
        for pid in list(pgids):
            try:
                os.killpg(pid, sig)
            except ProcessLookupError:
                unregister_process(pid)
            except Exception as exc:  # noqa: BLE001
                print(f"[SCAN {scan_id}] Failed to send signal {sig} to pgid {pid}: {exc}")
        time.sleep(force_after)
        for pid in list(pgids):
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                unregister_process(pid)
            except Exception:
                pass
        for pid in list(pgids):
            unregister_process(pid)

    original_sigterm = signal.getsignal(signal.SIGTERM)
    original_sigint = signal.getsignal(signal.SIGINT)

    def _signal_handler(signum, frame):  # noqa: ANN001, ARG001
        kill_process_groups("signal", sig=signal.SIGTERM, force_after=2.0)
        # Restore original signal handlers only if we can
        try:
            if signum == signal.SIGTERM and original_sigterm:
                signal.signal(signal.SIGTERM, original_sigterm)
            if signum == signal.SIGINT and original_sigint:
                signal.signal(signal.SIGINT, original_sigint)
        except ValueError:
            # signal only works in main thread - ignore in worker threads
            pass
        raise Ignore()

    # Setup signal handlers only if we're in the main thread
    try:
        signal.signal(signal.SIGTERM, _signal_handler)
        signal.signal(signal.SIGINT, _signal_handler)
    except ValueError:
        # signal only works in main thread - ignore in worker threads
        pass

    with db_session() as db:
        try:
            # GUARD: Prevent re-execution if scan already completed (e.g., due to visibility_timeout re-queue)
            existing_scan = get_scan_by_id(db, scan_id)
            if existing_scan and existing_scan.status in ('COMPLETED', 'FAILED', 'CANCELLED'):
                print(f"[SCAN {scan_id}] ⚠️ Ignoring duplicate execution - scan already {existing_scan.status}")
                return {
                    'status': 'SKIPPED',
                    'reason': f'Scan already {existing_scan.status} - ignoring duplicate task',
                    'scan_id': scan_id
                }
            
            def abort_if_revoked(phase: str = "revoked"):
                """Stop gracefully if task was revoked, updating DB state."""
                # When called directly (tests/scripts), Celery request may not exist
                if getattr(self, "request", None) is None:
                    return
                if getattr(self.request, "called_directly", False):
                    return
                if getattr(self.request, "is_revoked", None) and self.request.is_revoked():
                    update_scan(db, scan_id, {
                        'status': 'CANCELLED',
                        'completedAt': datetime.utcnow(),
                        'currentPhase': phase,
                        'error': 'Scan cancelled by user'
                    })
                    if scheduled_scan_id:
                        update_scheduled_scan(db, scheduled_scan_id, {
                            'status': ScheduledScanStatus.CANCELLED.value,
                            'error': 'Scan cancelled by user'
                        })
                    print(f"[SCAN {scan_id}] Cancelled (revoked) at phase: {phase}")
                    kill_process_groups("revoked", sig=signal.SIGTERM, force_after=2.0)
                    raise Ignore()

            def _compact_phase_results(phases: dict) -> dict:
                keys = {"success", "vulnerabilities", "findings", "critical", "high", "medium", "low", "error", "reason", "notes"}
                summary: dict = {}
                for phase_name, data in (phases or {}).items():
                    if not data:
                        continue
                    if isinstance(data, dict):
                        entry: dict = {}
                        for key, val in data.items():
                            if isinstance(val, dict):
                                filtered = {k: val.get(k) for k in keys if val.get(k) is not None}
                                if filtered:
                                    entry[key] = filtered
                            elif key in keys and val is not None:
                                entry[key] = val
                        summary[phase_name] = entry
                    else:
                        summary[phase_name] = data
                return summary

            def _load_tech_detection(path: Path) -> dict | None:
                if not path.exists():
                    return None
                try:
                    return json.loads(path.read_text())
                except Exception:
                    return None

            def _infer_tech_stack(provided: list | None, detected: dict | None) -> str:
                names: list[str] = []
                for item in provided or []:
                    try:
                        names.append(str(item).lower())
                    except Exception:
                        continue

                tech_map = detected or {}
                for cat in ("frameworks", "languages", "cms", "user_specified"):
                    for tech in tech_map.get(cat, []) or []:
                        name = str(tech.get("name", "")).lower()
                        if name:
                            names.append(name)

                for cand in names:
                    if "laravel" in cand:
                        return "laravel"
                    if "wordpress" in cand:
                        return "wordpress"
                    if "node" in cand or "express" in cand or "next" in cand:
                        return "nodejs"
                    if "spring" in cand:
                        return "springboot"
                    if "django" in cand:
                        return "django"
                    if "flask" in cand:
                        return "flask"
                    if "graphql" in cand:
                        return "graphql"
                    if "php" in cand:
                        return "laravel"

                return "general"
            # Check if this is a scheduled scan (scan_id is a ScheduledScan ID)
            scheduled_scan = get_scheduled_scan_by_id(db, scan_id)

            if scheduled_scan:
                print(f"\n{'='*70}")
                print(f"[SCHEDULED SCAN] Executing scheduled scan: {scan_id}")
                print(f"[SCHEDULED SCAN] Creating new Scan record...")
                print(f"{'='*70}\n")

                new_scan_id = str(uuid.uuid4())
                scan_data = {
                    'id': new_scan_id,
                    'backendScanId': new_scan_id,
                    'userId': scheduled_scan.userId,
                    'target': target,
                    'status': 'RUNNING',
                    'useAI': use_ai,
                    'aiProvider': ai_provider if use_ai else None,
                    'targetType': scheduled_scan.targetType or options.get('target_type', 'web'),
                    'technologies': scheduled_scan.technologies,
                    'database': scheduled_scan.database,
                    'progress': 0,
                    'startedAt': datetime.utcnow(),
                }

                new_scan = create_scan(db, scan_data)
                actual_scan_id = new_scan.id

                update_scheduled_scan(db, scan_id, {
                    'scanId': actual_scan_id,
                    'status': ScheduledScanStatus.RUNNING.value,
                    'executedAt': datetime.utcnow()
                })

                print(f"[SCHEDULED SCAN] Created Scan: {actual_scan_id}")
            else:
                update_scan(db, actual_scan_id, {
                    'status': 'RUNNING',
                    'startedAt': datetime.utcnow(),
                    'progress': 0
                })

            scheduled_scan_id = scan_id if scheduled_scan else None

            print(f"\n{'='*70}")
            print(f"[AI CONFIG] Scan: {actual_scan_id}")
            print(f"[AI CONFIG] use_ai: {use_ai}")
            print(f"[AI CONFIG] ai_provider: {ai_provider}")
            print(f"[AI CONFIG] ai_api_key: {'***' + ai_api_key[-4:] if ai_api_key and len(ai_api_key) > 4 else 'None'}")
            if scheduled_scan_id:
                print(f"[AI CONFIG] Scheduled Scan ID: {scheduled_scan_id}")
            print(f"{'='*70}\n")

            scan_id = actual_scan_id

            abort_if_revoked("initializing")

            # Create output directory (use absolute path in storage/ like Laravel)
            storage_path = Path(__file__).parent.parent / 'storage' / 'scans'
            output_dir = storage_path / scan_id
            output_dir.mkdir(parents=True, exist_ok=True)

            update_scan(db, scan_id, {'outputDir': str(output_dir)})

            # ================================================================
            # PRE-SCAN: Host Connectivity Check
            # ================================================================
            print(f"[SCAN {scan_id}] Pre-scan: Checking host connectivity...")
            update_scan(db, scan_id, {
                'currentPhase': 'connectivity_check',
                'progress': 1
            })
            abort_if_revoked("connectivity_check")

            try:
                test_url = target if target.startswith(('http://', 'https://')) else f'https://{target}'
                response = requests.head(
                    test_url,
                    timeout=15,
                    allow_redirects=True,
                    verify=verify_ssl,
                    headers={'User-Agent': 'Mozilla/5.0 (compatible; SecurityScanner/1.0)'}
                )

                print(f"[SCAN {scan_id}] ✓ Host is reachable (HTTP {response.status_code}) | verify_ssl={verify_ssl}")

            except requests.exceptions.ConnectTimeout:
                error_msg = f"Host unreachable: Connection to {target} timed out after 15 seconds. The server is not responding."
                print(f"[SCAN {scan_id}] ✗ {error_msg}")

                update_scan(db, scan_id, {
                    'status': 'FAILED',
                    'error': error_msg,
                    'completedAt': datetime.utcnow(),
                    'currentPhase': 'connectivity_check_failed'
                })

                if scheduled_scan_id:
                    update_scheduled_scan(db, scheduled_scan_id, {
                        'status': ScheduledScanStatus.FAILED.value,
                        'executedAt': datetime.utcnow()
                    })

                return {'status': 'FAILED', 'error': error_msg}

            except requests.exceptions.ConnectionError:
                error_msg = f"Host unreachable: Cannot connect to {target}. The server may be down or blocking connections."
                print(f"[SCAN {scan_id}] ✗ {error_msg}")

                update_scan(db, scan_id, {
                    'status': 'FAILED',
                    'error': error_msg,
                    'completedAt': datetime.utcnow(),
                    'currentPhase': 'connectivity_check_failed'
                })

                if scheduled_scan_id:
                    update_scheduled_scan(db, scheduled_scan_id, {
                        'status': ScheduledScanStatus.FAILED.value,
                        'executedAt': datetime.utcnow()
                    })

                return {'status': 'FAILED', 'error': error_msg}

            except requests.exceptions.TooManyRedirects:
                error_msg = f"Host unreachable: Too many redirects when accessing {target}. Check the URL."
                print(f"[SCAN {scan_id}] ✗ {error_msg}")

                update_scan(db, scan_id, {
                    'status': 'FAILED',
                    'error': error_msg,
                    'completedAt': datetime.utcnow(),
                    'currentPhase': 'connectivity_check_failed'
                })

                if scheduled_scan_id:
                    update_scheduled_scan(db, scheduled_scan_id, {
                        'status': ScheduledScanStatus.FAILED.value,
                        'executedAt': datetime.utcnow()
                    })

                return {'status': 'FAILED', 'error': error_msg}

            except Exception as e:  # noqa: BLE001
                print(f"[SCAN {scan_id}] ⚠ Warning during connectivity check: {str(e)[:100]}")
                print(f"[SCAN {scan_id}] Proceeding with scan anyway...")

            # Get default agent ID dynamically if not specified
            agent_id_for_config = options.get('ai_agent_id')
            if not agent_id_for_config:
                # Load default agent dynamically
                temp_loader = AgentLoader()
                default_agent = temp_loader.get_default_agent(prefer_type='passive')
                agent_id_for_config = default_agent.config.id if default_agent else None

            # Save scan configuration to file for reference
            scan_config = {
                'scan_id': scan_id,
                'target': target,
                'created_at': datetime.utcnow().isoformat(),
                'use_ai': use_ai,
                'ai_provider': ai_provider if use_ai else None,
                'ai_model': options.get('ai_model'),
                'ai_agent_id': agent_id_for_config,  # Dynamic default
                'use_exploit_agent': options.get('use_exploit_agent', False),
                'agent_max_iterations': options.get('agent_max_iterations', 5),
                'deep_scan': options.get('deep_scan', False),
                'target_type': options.get('target_type', 'web'),
                'technologies': options.get('technologies', []),
                'database': options.get('database_type'),
                'verify_ssl': verify_ssl,
                'command_timeout': command_timeout,
            }
            config_file = output_dir / 'scan_config.json'
            with open(config_file, 'w') as f:
                json.dump(scan_config, f, indent=2, default=str)
            print(f"[SCAN {scan_id}] ✓ Scan configuration saved to {config_file}")

            auditor = OWASPAuditor(
                target,
                str(output_dir),
                options,
                verify_ssl=verify_ssl,
                command_timeout=command_timeout,
                command_retries=command_retries,
                process_tracker={"register": register_process, "unregister": unregister_process},
            )

            def update_progress(phase: str, progress: int):
                abort_if_revoked(phase)
                # Use fresh DB session for each update to avoid stale connections during long scans
                with db_session() as fresh_db:
                    update_scan(fresh_db, scan_id, {
                        'currentPhase': phase,
                        'progress': progress,
                        'updatedAt': datetime.utcnow()
                    })
                self.update_state(state='PROGRESS', meta={'progress': progress, 'phase': phase})

            print(f"[SCAN {scan_id}] Phase 0: Intelligent Detection")
            update_progress('phase_00_intelligent_detection', 5)
            auditor.phase_00_intelligent_detection()
            update_progress('phase_00_intelligent_detection', 10)  # Mark phase 0 complete

            print(f"[SCAN {scan_id}] Phase 1: Reconnaissance")
            update_progress('phase_01_reconnaissance', 15)
            auditor.phase_01_reconnaissance()

            print(f"[SCAN {scan_id}] Phase 2: Vulnerability Scanning")
            update_progress('phase_02_vulnerability_scanning', 25)
            auditor.phase_02_vulnerability_scanning()

            print(f"[SCAN {scan_id}] Phase 3: Injection Testing")
            update_progress('phase_03_injection_testing', 35)
            auditor.phase_03_injection_testing()

            print(f"[SCAN {scan_id}] Phase 4: Authentication Testing")
            update_progress('phase_04_authentication_testing', 45)
            auditor.phase_04_authentication_testing()

            print(f"[SCAN {scan_id}] Phase 5: Directory Enumeration")
            update_progress('phase_05_directory_enumeration', 55)
            auditor.phase_05_directory_enumeration()

            print(f"[SCAN {scan_id}] Phase 6: CMS Detection")
            update_progress('phase_06_cms_detection', 65)
            auditor.phase_06_cms_detection()

            print(f"[SCAN {scan_id}] Phase 7: API Testing")
            update_progress('phase_07_api_testing', 70)
            auditor.phase_07_api_testing()

            print(f"[SCAN {scan_id}] Phase 8: Advanced Tools")
            update_progress('phase_08_advanced_tools', 80)
            auditor.phase_08_advanced_tools()

            print(f"[SCAN {scan_id}] Phase 9: Nuclei Scanning")
            update_progress('phase_09_nuclei_scanning', 85)
            auditor.phase_09_nuclei_scanning()

            # ================================================================
            # Phase 10: Advanced Injection Testing (NoSQL, XXE, SSTI, GraphQL)
            # ================================================================
            print(f"[SCAN {scan_id}] Phase 10: Advanced Injection Testing (GraphQL, NoSQL, XXE, SSTI)")
            update_progress('phase_10_advanced_injection', 87)
            auditor.phase_10_advanced_injection_testing()

            # ================================================================
            # Phase 10b: Framework-Specific Testing (Spring Boot, Django, Flask)
            # ================================================================
            print(f"[SCAN {scan_id}] Phase 10b: Framework-Specific Testing")
            update_progress('phase_10b_framework_testing', 89)
            auditor.phase_11_framework_detection()

            # ================================================================
            # Phase 10c: Active Intelligence Testing (AI-guided active tests)
            # ================================================================
            active_testing_results = None
            active_testing_enabled = options.get('active_testing', True)  # Enable by default
            
            if active_testing_enabled:
                print(f"[SCAN {scan_id}] Phase 10: Active Intelligence Testing")
                update_progress('phase_10_active_testing', 90)
                
                try:
                    # Fix import path issue by adding current directory to sys.path
                    import sys
                    if str(BASE_DIR) not in sys.path:
                        sys.path.insert(0, str(BASE_DIR))
                    
                    from scanners.ai_active_analyzer import run_active_scan_sync
                    
                    # Get detected technologies for context
                    tech_detection = (auditor.results.get('intelligent_detection', {})
                                     .get('tech_detection', {})
                                     .get('technologies', {}))
                    tech_list = []
                    for cat in ['frameworks', 'cms', 'languages', 'servers']:
                        for t in tech_detection.get(cat, []):
                            tech_list.append(t.get('name', ''))
                    
                    # Run active testing (AI-optional)
                    active_testing_results = run_active_scan_sync(
                        url=target,
                        ai_provider=ai_provider if use_ai else None,
                        ai_model=options.get('ai_model'),
                        api_key=ai_api_key if use_ai else None,
                        technologies=tech_list
                    )
                    
                    # Save active testing results
                    active_report_file = output_dir / 'active_testing.json'
                    with open(active_report_file, 'w') as f:
                        json.dump(active_testing_results, f, indent=2, ensure_ascii=False)
                    
                    # Log summary
                    summary = active_testing_results.get('summary', {})
                    print(f"[SCAN {scan_id}] Active Testing: {summary.get('forms_detected', 0)} forms, "
                          f"{summary.get('tests_run', 0)} tests, "
                          f"{summary.get('vulnerabilities_found', 0)} vulnerabilities")
                    
                except Exception as active_exc:
                    print(f"[SCAN {scan_id}] Active testing failed (non-critical): {active_exc}")
                    active_testing_results = {'error': str(active_exc)}

            print(f"[SCAN {scan_id}] Extracting vulnerabilities...")
            raw_vulnerabilities = auditor.extract_vulnerabilities()
            
            # Merge active testing vulnerabilities if any
            if active_testing_results and not active_testing_results.get('error'):
                active_vulns = active_testing_results.get('results', {}).get('vulnerabilities', [])
                for av in active_vulns:
                    # Infer type from description if not provided
                    vuln_type = av.get('type', None)
                    if not vuln_type:
                        desc = av.get('description', '').lower()
                        title = av.get('title', '').lower()
                        
                        # Map common patterns to specific types
                        if 'xss' in desc or 'xss' in title or 'injection' in desc:
                            vuln_type = 'Security Misconfiguration: Missing CSP Header'
                        elif 'https' in desc or 'hsts' in desc or 'hsts' in title:
                            vuln_type = 'Security Misconfiguration: Missing HSTS Header'
                        elif 'mime' in desc or 'sniff' in desc or 'content-type-options' in title:
                            vuln_type = 'Security Misconfiguration: Missing X-Content-Type-Options'
                        elif 'clickjacking' in desc or 'frame' in desc or 'x-frame-options' in title:
                            vuln_type = 'Security Misconfiguration: Missing X-Frame-Options'
                        elif 'referrer' in desc or 'referrer-policy' in title:
                            vuln_type = 'Security Misconfiguration: Missing Referrer-Policy'
                        elif 'permissions' in desc or 'permissions-policy' in title:
                            vuln_type = 'Security Misconfiguration: Missing Permissions-Policy'
                        elif 'powered' in desc or 'x-powered-by' in title or 'reveals' in desc:
                            vuln_type = 'Information Disclosure: X-Powered-By Header'
                        elif 'version' in desc or 'version' in title:
                            vuln_type = 'Information Disclosure: Server Version'
                        elif 'auth' in title or 'auth' in desc:
                            vuln_type = 'Authentication: Weak Credentials'
                        else:
                            vuln_type = av.get('category', 'Web Security: Active Test Finding')
                    
                    raw_vulnerabilities.append({
                        'title': av.get('title', 'Active Test Finding'),
                        'severity': av.get('severity', 'medium').upper(),
                        'description': av.get('description', ''),
                        'evidence': json.dumps(av.get('evidence', {})),
                        'remediation': av.get('recommendation', ''),
                        'source': 'active_testing',
                        'type': vuln_type,  # Now with proper type
                        'category': 'authentication' if 'auth' in av.get('test_name', '').lower() else 'configuration'
                    })
                print(f"[SCAN {scan_id}] Added {len(active_vulns)} findings from active testing")

            try:
                from vulnerability_deduplicator import deduplicate_vulnerabilities
                print(f"[SCAN {scan_id}] Deduplicating vulnerabilities...")
                auditor.vulnerabilities, dedup_stats = deduplicate_vulnerabilities(raw_vulnerabilities)
                print(f"[SCAN {scan_id}] Removed {dedup_stats['duplicates_removed']} duplicates")
            except ImportError:
                print(f"[SCAN {scan_id}] Deduplicator not available, using raw vulnerabilities")
                auditor.vulnerabilities = raw_vulnerabilities

            print(f"[SCAN {scan_id}] Generating report...")
            update_progress('generating_report', 93)

            findings = auditor.analyze_results()
            auditor.generate_report(findings, auditor.vulnerabilities)
            vulnerabilities = auditor.vulnerabilities
            provided_techs = options.get('technologies') or []
            tech_detection_report = _load_tech_detection(output_dir / 'technology_detection.json')
            detected_techs = None
            if tech_detection_report:
                detected_techs = tech_detection_report.get('technologies') or tech_detection_report
            else:
                detected_techs = (auditor.results.get('intelligent_detection', {}).get('tech_detection', {}) or {}).get('technologies')

            tech_stack = _infer_tech_stack(provided_techs, detected_techs)
            phase_summaries = _compact_phase_results(auditor.results)
            ai_context = {
                'target': target,
                'scan_id': scan_id,
                'tech_stack': tech_stack,
                'detected_technologies': detected_techs,
                'phase_summaries': phase_summaries,
                'security_findings': findings,
                'total_vulnerabilities': len(vulnerabilities),
            }
            ai_analysis = None
            ai_error = None  # Track AI errors for the report

            if use_ai and ai_provider != 'none':
                print(f"[SCAN {scan_id}] Phase 11: AI Analysis")
                update_progress('phase_11_ai_analysis', 95)

                try:
                    ai_model = options.get('ai_model')

                    # STEP 1: Check if user explicitly selected an ACTIVE agent
                    # This takes precedence over Self-Refine settings
                    agent_id = options.get('ai_agent_id')
                    agent_max_iterations = options.get('agent_max_iterations', 5)
                    use_exploit_agent = options.get('use_exploit_agent', False)

                    # Load agent loader
                    agent_loader = AgentLoader()

                    # Get default agent if not specified
                    if not agent_id:
                        default_agent = agent_loader.get_default_agent(prefer_type='passive')
                        agent_id = default_agent.config.id if default_agent else None
                        print(f"[SCAN {scan_id}] No agent specified, using default: {agent_id}")
                    else:
                        print(f"[SCAN {scan_id}] Loading specified agent: {agent_id}")

                    # Load agent to detect if it's passive or active
                    agent = agent_loader.get_agent(agent_id) if agent_id else None

                    # PRIORITY 1: Active agent with exploit mode enabled
                    if agent and agent.config.type == "active" and use_exploit_agent:
                        # ACTIVE AGENT: Executes real commands (sqlmap, curl, etc.)
                        print(f"[SCAN {scan_id}] 🚀 ACTIVE AGENT MODE - Commands will be EXECUTED")
                        print(f"[SCAN {scan_id}] Agent: {agent.config.name} ({agent.config.id})")
                        print(f"[SCAN {scan_id}] Safety level: {agent.config.safety_level}")
                        print(f"[SCAN {scan_id}] Using AIExploitAgent for real exploitation")

                        from ai_exploit_agent import AIExploitAgent

                        exploit_agent = AIExploitAgent(
                            ai_provider=ai_provider,
                            api_key=ai_api_key,
                            model=ai_model,
                            agent=agent,  # Pass loaded agent with playbooks
                            max_iterations=agent_max_iterations
                        )

                        # Execute exploits for each vulnerability
                        validations = []
                        for i, vuln in enumerate(vulnerabilities, 1):
                            vuln_type = vuln.get('type', 'Unknown')
                            print(f"[SCAN {scan_id}] 🎯 Exploiting {i}/{len(vulnerabilities)}: {vuln_type}")
                            print(f"[SCAN {scan_id}] DEBUG: Vuln data - URL: {vuln.get('url', 'N/A')[:80]}")
                            print(f"[SCAN {scan_id}] DEBUG: Calling exploit_agent.exploit_vulnerability()...")
                            
                            try:
                                result = exploit_agent.exploit_vulnerability(vuln, target)
                                
                                # DEBUG: Mostrar resultado detallado
                                print(f"[SCAN {scan_id}] 📊 Result for {vuln_type}:")
                                print(f"[SCAN {scan_id}]   - Validated: {result.validated}")
                                print(f"[SCAN {scan_id}]   - Confidence: {result.confidence}%")
                                print(f"[SCAN {scan_id}]   - Commands executed: {result.total_commands_executed}")
                                print(f"[SCAN {scan_id}]   - False positive: {result.is_false_positive}")
                                print(f"[SCAN {scan_id}]   - Evidence length: {len(result.evidence) if result.evidence else 0} chars")
                                print(f"[SCAN {scan_id}]   - AI reasoning: {result.ai_reasoning[:100] if result.ai_reasoning else 'None'}...")
                                
                                validations.append({
                                    'vulnerability_type': result.vulnerability_type,
                                    'validated': result.validated,
                                    'is_false_positive': result.is_false_positive,
                                    'confidence': result.confidence,
                                    'exploit_code': result.final_exploit,
                                    'poc_command': result.final_poc,
                                    'evidence': result.evidence,
                                    'ai_reasoning': result.ai_reasoning,
                                    'total_attempts': result.total_commands_executed,
                                    'duration': result.total_duration
                                })
                            except Exception as e:
                                print(f"[SCAN {scan_id}] ❌ Failed to exploit {vuln_type}: {e}")
                                print(f"[SCAN {scan_id}] ❌ Exception type: {type(e).__name__}")
                                import traceback
                                print(f"[SCAN {scan_id}] ❌ Traceback: {traceback.format_exc()}")
                                
                                validations.append({
                                    'vulnerability_type': vuln.get('type', 'Unknown'),
                                    'validated': False,
                                    'is_false_positive': False,
                                    'confidence': 0.0,
                                    'error': str(e)
                                })

                        ai_analysis = {
                            'validations': validations,
                            'method': 'exploit_agent',
                            'agent_type': 'active',
                            'agent_id': agent_id,
                            'agent_name': agent.config.name,
                            'commands_executed': sum(v.get('total_attempts', 0) for v in validations)
                        }

                    # PRIORITY 2: Self-Refine for passive agents or when exploit mode disabled
                    elif AI_SELF_REFINE_ENABLED:
                        print(f"[SCAN {scan_id}] 📝 SELF-REFINE MODE - Iterative passive analysis")
                        if agent:
                            print(f"[SCAN {scan_id}] Agent: {agent.config.name} ({agent.config.id}), Type: {agent.config.type}")

                        try:
                            refine_analyzer = SelfRefineAnalyzer(
                                provider=ai_provider,
                                api_key=ai_api_key,
                                tech_stack=tech_stack or 'general',
                                model=ai_model,
                                max_iterations=AI_SELF_REFINE_MAX_ITER,
                                max_findings=AI_SELF_REFINE_MAX_FINDINGS,
                                token_budget=AI_TOKEN_BUDGET_PER_FINDING,
                            )
                            ai_analysis = refine_analyzer.analyze_bulk(
                                vulnerabilities=vulnerabilities,
                                target=target,
                                scan_id=scan_id,
                                ai_context=ai_context,
                            )
                        except Exception as refine_exc:  # noqa: BLE001
                            print(f"[SCAN {scan_id}] Self-refine path failed, falling back to basic analyzer: {refine_exc}")
                            ai_analysis = None
                            # Check for quota/billing errors
                            error_str = str(refine_exc).lower()
                            if any(x in error_str for x in ['quota', 'billing', '429', 'rate_limit', 'insufficient']):
                                ai_error = {
                                    'type': 'quota_exceeded',
                                    'provider': ai_provider,
                                    'message': f'⚠️ AI analysis failed: {ai_provider.upper()} API quota exceeded or billing issue. Please check your API plan and add credits.',
                                    'raw_error': str(refine_exc)
                                }

                    # PRIORITY 3: Fallback to basic passive analyzer
                    # This handles cases where Self-Refine failed or is disabled
                    else:
                        if ai_analysis is None and ai_error is None:
                            print(f"[SCAN {scan_id}] 📝 BASIC PASSIVE ANALYZER - Fallback mode")
                            if agent:
                                print(f"[SCAN {scan_id}] Agent: {agent.config.name} ({agent.config.id}), Type: {agent.config.type}")
                            else:
                                print(f"[SCAN {scan_id}] No agent loaded, using agent_id: {agent_id}")

                            from enhanced_ai_analyzer import AIVulnerabilityAnalyzer

                            analyzer = AIVulnerabilityAnalyzer(
                                provider=ai_provider,
                                api_key=ai_api_key,
                                model=ai_model,
                                use_exploit_agent=False,
                                agent_max_iterations=agent_max_iterations,
                                agent_id=agent_id
                            )

                            ai_analysis = analyzer.analyze_vulnerabilities(
                                vulnerabilities=vulnerabilities,
                                target=target,
                                scan_metadata={
                                    'scan_id': scan_id,
                                    'target': target,
                                    'total_vulnerabilities': len(vulnerabilities),
                                    'ai_context': ai_context,
                                }
                            )

                    if ai_analysis:
                        ai_report_file = output_dir / 'ai_analysis.json'
                        with open(ai_report_file, 'w') as f:
                            json.dump(ai_analysis, f, indent=2)

                except Exception as e:  # noqa: BLE001
                    print(f"[SCAN {scan_id}] AI analysis failed: {e}")
                    # Check for quota/billing errors in final exception
                    error_str = str(e).lower()
                    if any(x in error_str for x in ['quota', 'billing', '429', 'rate_limit', 'insufficient']):
                        ai_error = {
                            'type': 'quota_exceeded',
                            'provider': ai_provider,
                            'message': f'⚠️ AI analysis failed: {ai_provider.upper()} API quota exceeded or billing issue. Please check your API plan and add credits.',
                            'raw_error': str(e)
                        }
                    else:
                        ai_error = {
                            'type': 'api_error',
                            'provider': ai_provider,
                            'message': f'⚠️ AI analysis failed: {str(e)[:200]}',
                            'raw_error': str(e)
                        }

            merged_vulnerabilities = merge_ai_validations(vulnerabilities, ai_analysis)
            if merged_vulnerabilities:
                vulnerabilities = merged_vulnerabilities
            
            # Filter out AI-detected false positives when AI analysis is enabled
            false_positives = []
            if ai_analysis and use_ai:
                original_count = len(vulnerabilities)
                false_positives = [v for v in vulnerabilities if v.get('ai_validation', {}).get('is_false_positive') or v.get('ai_disposition') == 'false_positive']
                vulnerabilities = [v for v in vulnerabilities if not (v.get('ai_validation', {}).get('is_false_positive') or v.get('ai_disposition') == 'false_positive')]
                
                if false_positives:
                    print(f"[SCAN {scan_id}] AI filtered {len(false_positives)} false positives from final report ({original_count} → {len(vulnerabilities)})")
                    for fp in false_positives[:5]:  # Log first 5
                        print(f"  - Filtered: {fp.get('type', 'Unknown')}: {fp.get('description', '')[:80]}")
            
            # BUGFIX: Ensure we always have vulnerabilities for severity counting
            # If all were filtered as false positives, use merged_vulnerabilities before filtering
            if not vulnerabilities and merged_vulnerabilities:
                print(f"[SCAN {scan_id}] WARNING: All vulnerabilities were filtered. Using pre-filter list for counting.")
                vulnerabilities_for_counting = merged_vulnerabilities
            else:
                vulnerabilities_for_counting = vulnerabilities
            
            # Second deduplication pass after AI merge to remove semantic duplicates
            # This catches cases where scanner + active_testing found the same issue
            # with different titles but AI validated both
            try:
                from vulnerability_deduplicator import deduplicate_vulnerabilities
                pre_dedup_count = len(vulnerabilities)
                vulnerabilities, final_dedup_stats = deduplicate_vulnerabilities(vulnerabilities)
                if final_dedup_stats['duplicates_removed'] > 0:
                    print(f"[SCAN {scan_id}] Final deduplication: removed {final_dedup_stats['duplicates_removed']} semantic duplicates (from {pre_dedup_count} to {len(vulnerabilities)})")
            except ImportError:
                pass

            try:
                final_report_path = output_dir / "final_vulnerabilities.json"
                final_report = {
                    "generated_at": datetime.utcnow().isoformat() + "Z",
                    "source": "scanners_ai" if ai_analysis else "scanners",
                    "vulnerabilities": vulnerabilities
                }
                
                # Add false positives to report for transparency (but separate from main vulnerabilities)
                if false_positives:
                    final_report["false_positives_filtered"] = {
                        "count": len(false_positives),
                        "items": false_positives
                    }
                
                # Add AI error to report if it occurred
                if ai_error:
                    final_report["ai_error"] = ai_error
                    print(f"[SCAN {scan_id}] ⚠️ AI Error added to report: {ai_error['message']}")
                
                final_report_path.write_text(json.dumps(final_report, indent=2))
                print(f"[SCAN {scan_id}] Final unified report saved to {final_report_path}")
            except Exception as exc:  # noqa: BLE001
                print(f"[SCAN {scan_id}] Failed to write final_vulnerabilities.json: {exc}")

            # Get scan to check if AI was used
            scan = get_scan_by_id(db, scan_id)
            duration = None
            if scan and scan.startedAt:
                duration = int((datetime.utcnow() - scan.startedAt).total_seconds())

            # Calculate both risk scores using the new dual-scoring system
            print(f"[SCAN {scan_id}] Calculating risk scores (useAI={scan.useAI})...")
            scoring_result = calculate_risk_scores(vulnerabilities, use_ai=scan.useAI if scan else False)

            # Raw counts (ungrouped, from all scanner findings)
            raw_counts = scoring_result['raw_counts']
            scanner_raw_score = scoring_result['scanner_raw_score']

            # Grouped counts (for display, using deduplication)
            # Note: We still need grouped counts for backward compatibility
            # BUGFIX: Use vulnerabilities_for_counting to ensure counts are never zero
            vuln_list_for_counts = vulnerabilities_for_counting if 'vulnerabilities_for_counting' in locals() else vulnerabilities
            severity_counts = {
                'critical': len([v for v in vuln_list_for_counts if v.get('severity', '').upper() == 'CRITICAL']),
                'high': len([v for v in vuln_list_for_counts if v.get('severity', '').upper() == 'HIGH']),
                'medium': len([v for v in vuln_list_for_counts if v.get('severity', '').upper() == 'MEDIUM']),
                'low': len([v for v in vuln_list_for_counts if v.get('severity', '').upper() == 'LOW']),
                'info': len([v for v in vuln_list_for_counts if v.get('severity', '').upper() == 'INFO'])
            }
            
            print(f"[SCAN {scan_id}] Severity counts: Critical={severity_counts['critical']}, High={severity_counts['high']}, Medium={severity_counts['medium']}, Low={severity_counts['low']}, Info={severity_counts['info']}")

            # Extract AI tokens and cost from ai_analysis
            ai_tokens_used = None
            ai_cost_usd = None
            ai_model_used = None
            if ai_analysis:
                ai_model_used = ai_analysis.get('model')
                budget_info = ai_analysis.get('budget', {})
                # Tokens are inside budget, not at root level
                ai_tokens_used = budget_info.get('tokens_used') or ai_analysis.get('tokens_used')
                ai_cost_usd = budget_info.get('cost_estimate_usd')
                
                # Debug log
                print(f"[SCAN {scan_id}] AI Analysis - Model: {ai_model_used}, Tokens: {ai_tokens_used}, Cost: ${ai_cost_usd}")

            # Prepare update data
            # BUGFIX: Use the correct vulnerability count (same list used for severity_counts)
            total_vuln_count = len(vuln_list_for_counts) if 'vuln_list_for_counts' in locals() else len(vulnerabilities)
            update_data = {
                'status': 'COMPLETED',
                'progress': 100,
                'completedAt': datetime.utcnow(),
                'totalVulnerabilities': total_vuln_count,

                # Raw counts (ungrouped)
                'rawCriticalCount': raw_counts['critical'],
                'rawHighCount': raw_counts['high'],
                'rawMediumCount': raw_counts['medium'],
                'rawLowCount': raw_counts['low'],
                'rawInfoCount': raw_counts['info'],

                # Grouped counts (for display)
                'criticalCount': severity_counts['critical'],
                'highCount': severity_counts['high'],
                'mediumCount': severity_counts['medium'],
                'lowCount': severity_counts['low'],
                'infoCount': severity_counts['info'],

                # Risk scores
                'scannerRawScore': scanner_raw_score,

                # Other metadata
                'duration': duration,
                'aiTokensUsed': ai_tokens_used,
                'aiCostUsd': ai_cost_usd,
                'aiModel': ai_model_used
            }

            # Add AI validation data only if AI was used
            if scan and scan.useAI and scoring_result.get('ai_stats'):
                ai_stats = scoring_result['ai_stats']
                update_data.update({
                    'aiValidatedScore': scoring_result['ai_validated_score'],
                    'aiValidatedCount': ai_stats['validated_count'],
                    'aiUnvalidatedCount': ai_stats['unvalidated_count'],
                    'aiConfirmedCritical': ai_stats['confirmed_critical'],
                    'aiConfirmedHigh': ai_stats['confirmed_high'],
                    'aiConfirmedMedium': ai_stats['confirmed_medium'],
                    'aiConfirmedLow': ai_stats['confirmed_low']
                })
                print(f"[SCAN {scan_id}] AI-Validated Score: {scoring_result['ai_validated_score']}/100")
                print(f"[SCAN {scan_id}] AI Stats: {ai_stats['validated_count']} validated, {ai_stats['unvalidated_count']} unvalidated")

            print(f"[SCAN {scan_id}] Scanner Raw Score: {scanner_raw_score}/100")
            print(f"[SCAN {scan_id}] Raw counts: {raw_counts}")

            update_scan(db, scan_id, update_data)

            if scheduled_scan_id:
                update_scheduled_scan(db, scheduled_scan_id, {
                    'status': ScheduledScanStatus.COMPLETED.value
                })
                print(f"[SCHEDULED SCAN] Updated scheduled scan {scheduled_scan_id} to COMPLETED")

            print(f"[SCAN {scan_id}] Completed successfully! Found {len(vulnerabilities)} vulnerabilities")

            return {
                'scan_id': scan_id,
                'status': 'COMPLETED',
                'vulnerabilities': len(vulnerabilities),
                'severity_counts': severity_counts
            }

        except Exception as e:  # noqa: BLE001
            print(f"[SCAN {scan_id}] Error: {e}")

            update_scan(db, scan_id, {
                'status': 'FAILED',
                'error': str(e)[:500],
                'completedAt': datetime.utcnow()
            })

            if scheduled_scan_id:
                update_scheduled_scan(db, scheduled_scan_id, {
                    'status': ScheduledScanStatus.FAILED.value,
                    'error': str(e)[:500]
                })
                print(f"[SCHEDULED SCAN] Updated scheduled scan {scheduled_scan_id} to FAILED")

            raise

        finally:
            kill_process_groups("teardown", sig=signal.SIGTERM, force_after=0.5)
            # Restore original signal handlers only if we're in main thread
            try:
                signal.signal(signal.SIGTERM, original_sigterm)
                signal.signal(signal.SIGINT, original_sigint)
            except ValueError:
                # signal only works in main thread - ignore in worker threads
                pass


@celery_app.task(name='celery_app.cleanup_zombie_scans')
def cleanup_zombie_scans():
    """
    Periodic task to cleanup zombie scans
    Runs every 30 minutes via Celery Beat
    """
    from sqlalchemy import text
    with db_session() as db:
        try:
            # Mark scans stuck in RUNNING as failed after long inactivity
            result = db.execute(text("""
                UPDATE Scan
                SET status = 'FAILED',
                    error = 'Worker lost - scan appears to be orphaned',
                    completedAt = NOW()
                WHERE status = 'RUNNING'
                AND (updatedAt < NOW() - INTERVAL 2 HOUR OR startedAt < NOW() - INTERVAL 4 HOUR)
            """))

            db.commit()

            zombie_count = result.rowcount

            if zombie_count > 0:
                print(f"[CLEANUP] Cleaned up {zombie_count} zombie scan(s)")

            return {'cleaned': zombie_count}

        except Exception as e:  # noqa: BLE001
            print(f"[CLEANUP] Error cleaning zombie scans: {e}")
            db.rollback()
            raise


@celery_app.task(name='celery_app.cleanup_old_results')
def cleanup_old_results():
    """
    Periodic task to cleanup old scan results
    Runs daily at 3 AM via Celery Beat
    """
    from sqlalchemy import text
    from pathlib import Path
    import shutil
    with db_session() as db:
        try:
            scans = db.execute(text("""
                SELECT id, backendScanId, outputDir
                FROM Scan
                WHERE completedAt < NOW() - INTERVAL 30 DAY
                AND outputDir IS NOT NULL
            """)).fetchall()

            cleaned_count = 0

            for scan in scans:
                output_dir = Path(scan.outputDir) if scan.outputDir else None

                if output_dir and output_dir.exists():
                    try:
                        shutil.rmtree(output_dir)
                        print(f"[CLEANUP] Deleted scan directory: {output_dir}")
                        cleaned_count += 1
                    except Exception as e:  # noqa: BLE001
                        print(f"[CLEANUP] Error deleting {output_dir}: {e}")

                db.execute(text("""
                    UPDATE Scan
                    SET outputDir = NULL
                    WHERE id = :scan_id
                """), {'scan_id': scan.id})

            db.commit()

            print(f"[CLEANUP] Cleaned up {cleaned_count} old scan result(s)")

            return {'cleaned': cleaned_count}

        except Exception as e:  # noqa: BLE001
            print(f"[CLEANUP] Error cleaning old results: {e}")
            db.rollback()
            raise


@celery_app.task(name='celery_app.cancel_scan')
def cancel_scan(scan_id: str):
    """
    Task to cancel a running scan

    Args:
        scan_id: The scan ID to cancel
    """
    try:
        from database import update_scan
    except ModuleNotFoundError:
        from backend.database import update_scan

    # Best-effort revoke: if task is still queued/running with same task_id
    try:
        celery_app.control.revoke(scan_id, terminate=True, signal='SIGTERM')
        print(f"[SCAN {scan_id}] Revoke signal sent")
    except Exception as e:  # noqa: BLE001
        print(f"[SCAN {scan_id}] Revoke failed (continuing to mark cancelled): {e}")

    with db_session() as db:
        try:
            kill_registered_process_groups(scan_id, reason="task_cancel", sig=signal.SIGTERM, force_after=1.5)
            update_scan(db, scan_id, {
                'status': 'CANCELLED',
                'completedAt': datetime.utcnow(),
                'error': 'Scan cancelled by user'
            })

            print(f"[SCAN {scan_id}] Cancelled by user")

            return {'scan_id': scan_id, 'status': 'CANCELLED'}

        except Exception as e:  # noqa: BLE001
            print(f"[SCAN {scan_id}] Error cancelling: {e}")
            raise


if __name__ == '__main__':
    # Run worker
    celery_app.start()
