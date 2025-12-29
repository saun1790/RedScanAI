#!/usr/bin/env python3
"""
Celery Application for OPT - OpenPenTest
Handles background tasks for security scanning with retry logic and monitoring
"""

import os
from pathlib import Path
from datetime import datetime
from celery import Celery, Task
from celery.schedules import crontab
from kombu import Queue
from dotenv import load_dotenv

# Load environment variables from parent directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Redis configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
# Remove any trailing database specification from REDIS_URL
REDIS_BASE = REDIS_URL.rstrip('/0123456789')
BROKER_URL = f"{REDIS_BASE}/0"  # Database 0 for broker
BACKEND_URL = f"{REDIS_BASE}/1"  # Database 1 for results

# Create Celery app
celery_app = Celery(
    "opt_scanner",
    broker=BROKER_URL,
    backend=BACKEND_URL,
    include=['celery_app']  # Auto-discover tasks in this module
)

# Celery Configuration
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

    # Beat schedule (periodic tasks)
    beat_schedule={
        'cleanup-zombie-scans': {
            'task': 'celery_app.cleanup_zombie_scans',
            'schedule': crontab(minute='*/30'),  # Every 30 minutes
        },
        'cleanup-old-results': {
            'task': 'celery_app.cleanup_old_results',
            'schedule': crontab(hour='3', minute='0'),  # Daily at 3 AM
        },
    },
)


class ScanTask(Task):
    """Base task class with custom error handling"""

    autoretry_for = (Exception,)
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True  # Exponential backoff
    retry_backoff_max = 600  # Max 10 minutes between retries
    retry_jitter = True  # Add randomness to backoff

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called when task fails after all retries"""
        from database import get_db, update_scan

        db = next(get_db())
        scan_id = args[0] if args else kwargs.get('scan_id')

        if scan_id:
            update_scan(db, scan_id, {
                'status': 'FAILED',
                'error': f'Task failed after retries: {str(exc)[:500]}',
                'completedAt': datetime.utcnow()
            })

        print(f"[CELERY] Task {task_id} failed permanently: {exc}")

    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """Called when task is retried"""
        print(f"[CELERY] Task {task_id} retrying (attempt {self.request.retries + 1}): {exc}")

    def on_success(self, retval, task_id, args, kwargs):
        """Called when task completes successfully"""
        print(f"[CELERY] Task {task_id} completed successfully")


@celery_app.task(bind=True, base=ScanTask, name='celery_app.run_scan')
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
    from database import (
        get_db, update_scan, get_scan_by_id, create_scan,
        get_scheduled_scan_by_id, update_scheduled_scan, ScheduledScanStatus
    )
    from owasp_auditor import OWASPAuditor
    from enhanced_ai_analyzer import AIVulnerabilityAnalyzer  # Uses real AI APIs
    from pathlib import Path
    import uuid

    db = next(get_db())
    
    # Check if this is a scheduled scan (scan_id is a ScheduledScan ID)
    scheduled_scan = get_scheduled_scan_by_id(db, scan_id)
    actual_scan_id = scan_id
    
    if scheduled_scan:
        # This is a scheduled scan - create a new Scan record
        print(f"\n{'='*70}")
        print(f"[SCHEDULED SCAN] Executing scheduled scan: {scan_id}")
        print(f"[SCHEDULED SCAN] Creating new Scan record...")
        print(f"{'='*70}\n")
        
        # Generate new scan ID
        new_scan_id = str(uuid.uuid4())
        
        # Create the actual Scan record (Scan model does NOT have endpointId)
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
        
        # Update the ScheduledScan with the new scan ID and status
        update_scheduled_scan(db, scan_id, {
            'scanId': actual_scan_id,
            'status': ScheduledScanStatus.RUNNING.value,
            'executedAt': datetime.utcnow()
        })
        
        print(f"[SCHEDULED SCAN] Created Scan: {actual_scan_id}")
    else:
        # Regular scan - update existing scan
        update_scan(db, actual_scan_id, {
            'status': 'RUNNING',
            'startedAt': datetime.utcnow(),
            'progress': 0
        })

    # Keep track of scheduled scan ID for final update
    scheduled_scan_id = scan_id if scheduled_scan else None
    
    # Debug: Print AI configuration
    print(f"\n{'='*70}")
    print(f"[AI CONFIG] Scan: {actual_scan_id}")
    print(f"[AI CONFIG] use_ai: {use_ai}")
    print(f"[AI CONFIG] ai_provider: {ai_provider}")
    print(f"[AI CONFIG] ai_api_key: {'***' + ai_api_key[-4:] if ai_api_key and len(ai_api_key) > 4 else 'None'}")
    if scheduled_scan_id:
        print(f"[AI CONFIG] Scheduled Scan ID: {scheduled_scan_id}")
    print(f"{'='*70}\n")
    
    # Use actual_scan_id for the rest of the scan
    scan_id = actual_scan_id

    try:

        # Create output directory
        output_dir = Path('./scans') / scan_id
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
        
        import requests
        from urllib.parse import urlparse
        
        try:
            # Parse URL and extract hostname
            parsed = urlparse(target)
            test_url = target if target.startswith(('http://', 'https://')) else f'https://{target}'
            
            # Try to connect with a short timeout
            response = requests.head(
                test_url, 
                timeout=15, 
                allow_redirects=True,
                verify=False,  # Don't fail on self-signed certs
                headers={'User-Agent': 'Mozilla/5.0 (compatible; SecurityScanner/1.0)'}
            )
            
            print(f"[SCAN {scan_id}] ✓ Host is reachable (HTTP {response.status_code})")
            
        except requests.exceptions.ConnectTimeout:
            error_msg = f"Host unreachable: Connection to {target} timed out after 15 seconds. The server is not responding."
            print(f"[SCAN {scan_id}] ✗ {error_msg}")
            
            update_scan(db, scan_id, {
                'status': 'FAILED',
                'error': error_msg,
                'completedAt': datetime.utcnow(),
                'currentPhase': 'connectivity_check_failed'
            })
            
            # Update scheduled scan if applicable
            if scheduled_scan_id:
                update_scheduled_scan(db, scheduled_scan_id, {
                    'status': ScheduledScanStatus.FAILED.value,
                    'executedAt': datetime.utcnow()
                })
            
            return {'status': 'FAILED', 'error': error_msg}
            
        except requests.exceptions.ConnectionError as e:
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
            
        except Exception as e:
            # Other errors - try to continue (might be a valid but unusual response)
            print(f"[SCAN {scan_id}] ⚠ Warning during connectivity check: {str(e)[:100]}")
            print(f"[SCAN {scan_id}] Proceeding with scan anyway...")

        # Initialize auditor
        auditor = OWASPAuditor(target, str(output_dir), options)

        # Update progress function with heartbeat timestamp
        def update_progress(phase: str, progress: int):
            update_scan(db, scan_id, {
                'currentPhase': phase,
                'progress': progress,
                'updatedAt': datetime.utcnow()
            })
            # Update Celery task state for monitoring
            self.update_state(
                state='PROGRESS',
                meta={'progress': progress, 'phase': phase}
            )

        # Phase 0: Intelligent Detection (5%)
        print(f"[SCAN {scan_id}] Phase 0: Intelligent Detection")
        update_progress('phase_00_intelligent_detection', 5)
        auditor.phase_00_intelligent_detection()

        # Phase 1: Reconnaissance (15%)
        print(f"[SCAN {scan_id}] Phase 1: Reconnaissance")
        update_progress('phase_01_reconnaissance', 15)
        auditor.phase_01_reconnaissance()

        # Phase 2: Vulnerability Scanning (25%)
        print(f"[SCAN {scan_id}] Phase 2: Vulnerability Scanning")
        update_progress('phase_02_vulnerability_scanning', 25)
        auditor.phase_02_vulnerability_scanning()

        # Phase 3: Injection Testing (35%)
        print(f"[SCAN {scan_id}] Phase 3: Injection Testing")
        update_progress('phase_03_injection_testing', 35)
        auditor.phase_03_injection_testing()

        # Phase 4: Authentication Testing (45%)
        print(f"[SCAN {scan_id}] Phase 4: Authentication Testing")
        update_progress('phase_04_authentication_testing', 45)
        auditor.phase_04_authentication_testing()

        # Phase 5: Directory Enumeration (55%)
        print(f"[SCAN {scan_id}] Phase 5: Directory Enumeration")
        update_progress('phase_05_directory_enumeration', 55)
        auditor.phase_05_directory_enumeration()

        # Phase 6: CMS Detection (65%)
        print(f"[SCAN {scan_id}] Phase 6: CMS Detection")
        update_progress('phase_06_cms_detection', 65)
        auditor.phase_06_cms_detection()

        # Phase 7: API Testing (70%)
        print(f"[SCAN {scan_id}] Phase 7: API Testing")
        update_progress('phase_07_api_testing', 70)
        auditor.phase_07_api_testing()

        # Phase 8: Advanced Tools (80%)
        print(f"[SCAN {scan_id}] Phase 8: Advanced Tools")
        update_progress('phase_08_advanced_tools', 80)
        auditor.phase_08_advanced_tools()

        # Phase 9: Nuclei Scanning (90%)
        print(f"[SCAN {scan_id}] Phase 9: Nuclei Scanning")
        update_progress('phase_09_nuclei_scanning', 90)
        auditor.phase_09_nuclei_scanning()

        # Extract and deduplicate vulnerabilities
        print(f"[SCAN {scan_id}] Extracting vulnerabilities...")
        raw_vulnerabilities = auditor.extract_vulnerabilities()

        # Try to import and use deduplicator
        try:
            from vulnerability_deduplicator import deduplicate_vulnerabilities
            print(f"[SCAN {scan_id}] Deduplicating vulnerabilities...")
            auditor.vulnerabilities, dedup_stats = deduplicate_vulnerabilities(raw_vulnerabilities)
            print(f"[SCAN {scan_id}] Removed {dedup_stats['duplicates_removed']} duplicates")
        except ImportError:
            print(f"[SCAN {scan_id}] Deduplicator not available, using raw vulnerabilities")
            auditor.vulnerabilities = raw_vulnerabilities

        # Generate final report
        print(f"[SCAN {scan_id}] Generating report...")
        update_progress('generating_report', 95)

        # Analyze results for findings
        findings = auditor.analyze_results()
        auditor.generate_report(findings, auditor.vulnerabilities)

        # Count vulnerabilities
        vulnerabilities = auditor.vulnerabilities
        severity_counts = {
            'critical': len([v for v in vulnerabilities if v.get('severity') == 'CRITICAL']),
            'high': len([v for v in vulnerabilities if v.get('severity') == 'HIGH']),
            'medium': len([v for v in vulnerabilities if v.get('severity') == 'MEDIUM']),
            'low': len([v for v in vulnerabilities if v.get('severity') == 'LOW']),
            'info': len([v for v in vulnerabilities if v.get('severity') == 'INFO'])
        }

        # Phase 10: AI Analysis (if enabled)
        if use_ai and ai_provider != 'none':
            print(f"[SCAN {scan_id}] Phase 10: AI Analysis")
            update_progress('phase_10_ai_analysis', 98)

            try:
                analyzer = AIVulnerabilityAnalyzer(
                    provider=ai_provider,
                    api_key=ai_api_key
                )

                ai_analysis = analyzer.analyze_vulnerabilities(
                    vulnerabilities=vulnerabilities,
                    target=target,
                    scan_metadata={
                        'scan_id': scan_id,
                        'target': target,
                        'total_vulnerabilities': len(vulnerabilities)
                    }
                )

                # Save AI analysis
                ai_report_file = output_dir / 'ai_analysis.json'
                import json
                with open(ai_report_file, 'w') as f:
                    json.dump(ai_analysis, f, indent=2)

            except Exception as e:
                print(f"[SCAN {scan_id}] AI analysis failed: {e}")

        # Calculate duration
        scan = get_scan_by_id(db, scan_id)
        duration = None
        if scan and scan.startedAt:
            duration = int((datetime.utcnow() - scan.startedAt).total_seconds())

        # Update final status
        update_scan(db, scan_id, {
            'status': 'COMPLETED',
            'progress': 100,
            'completedAt': datetime.utcnow(),
            'totalVulnerabilities': len(vulnerabilities),
            'criticalCount': severity_counts['critical'],
            'highCount': severity_counts['high'],
            'mediumCount': severity_counts['medium'],
            'lowCount': severity_counts['low'],
            'infoCount': severity_counts['info'],
            'duration': duration
        })
        
        # Update ScheduledScan status if this was a scheduled scan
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

    except Exception as e:
        print(f"[SCAN {scan_id}] Error: {e}")

        # Update scan with error
        update_scan(db, scan_id, {
            'status': 'FAILED',
            'error': str(e)[:500],
            'completedAt': datetime.utcnow()
        })
        
        # Update ScheduledScan status if this was a scheduled scan
        if scheduled_scan_id:
            update_scheduled_scan(db, scheduled_scan_id, {
                'status': ScheduledScanStatus.FAILED.value,
                'error': str(e)[:500]
            })
            print(f"[SCHEDULED SCAN] Updated scheduled scan {scheduled_scan_id} to FAILED")

        # Re-raise to trigger Celery retry
        raise


@celery_app.task(name='celery_app.cleanup_zombie_scans')
def cleanup_zombie_scans():
    """
    Periodic task to cleanup zombie scans
    Runs every 30 minutes via Celery Beat
    """
    from database import get_db
    from sqlalchemy import text

    db = next(get_db())

    try:
        # Find scans that have been RUNNING for more than 2 hours without updates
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

    except Exception as e:
        print(f"[CLEANUP] Error cleaning zombie scans: {e}")
        db.rollback()
        raise


@celery_app.task(name='celery_app.cleanup_old_results')
def cleanup_old_results():
    """
    Periodic task to cleanup old scan results
    Runs daily at 3 AM via Celery Beat
    """
    from database import get_db
    from sqlalchemy import text
    from pathlib import Path
    import shutil

    db = next(get_db())

    try:
        # Find scans older than 30 days
        scans = db.execute(text("""
            SELECT id, backendScanId, outputDir
            FROM Scan
            WHERE completedAt < NOW() - INTERVAL 30 DAY
            AND outputDir IS NOT NULL
        """)).fetchall()

        cleaned_count = 0

        for scan in scans:
            output_dir = Path(scan.outputDir) if scan.outputDir else None

            # Delete scan directory
            if output_dir and output_dir.exists():
                try:
                    shutil.rmtree(output_dir)
                    print(f"[CLEANUP] Deleted scan directory: {output_dir}")
                    cleaned_count += 1
                except Exception as e:
                    print(f"[CLEANUP] Error deleting {output_dir}: {e}")

            # Update database to clear outputDir
            db.execute(text("""
                UPDATE Scan
                SET outputDir = NULL
                WHERE id = :scan_id
            """), {'scan_id': scan.id})

        db.commit()

        print(f"[CLEANUP] Cleaned up {cleaned_count} old scan result(s)")

        return {'cleaned': cleaned_count}

    except Exception as e:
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
    from database import get_db, update_scan

    db = next(get_db())

    try:
        # Update scan status
        update_scan(db, scan_id, {
            'status': 'CANCELLED',
            'completedAt': datetime.utcnow(),
            'error': 'Scan cancelled by user'
        })

        print(f"[SCAN {scan_id}] Cancelled by user")

        return {'scan_id': scan_id, 'status': 'CANCELLED'}

    except Exception as e:
        print(f"[SCAN {scan_id}] Error cancelling: {e}")
        raise


if __name__ == '__main__':
    # Run worker
    celery_app.start()
