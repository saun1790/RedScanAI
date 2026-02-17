# RedScanAI - Common Installation Issues & Fixes

This document contains solutions to common problems encountered during fresh installations.

## Table of Contents
1. [Database Connection Issues](#database-connection-issues)
2. [Missing Columns in Scan Table](#missing-columns-in-scan-table)
3. [Audit Logs Issues](#audit-logs-issues)
4. [NextAuth Token Synchronization](#nextauth-token-synchronization)
5. [Ping Command Permissions](#ping-command-permissions)
6. [Missing Network Tools](#missing-network-tools)
7. [Frontend API 500 Errors](#frontend-api-500-errors)
8. [MySQL Connection Lost During Long Scans](#mysql-connection-lost-during-long-scans)

---

## Database Connection Issues

### Symptom
- `/health` endpoint returns `"database_connected": false`
- Backend logs show "Database initialized and connected" but health check fails

### Cause
Missing columns in `Scan` table that SQLAlchemy model expects

### Solution
Run the migration:
```bash
mysql -h YOUR_DB_HOST -u YOUR_DB_USER -pYOUR_PASSWORD YOUR_DB_NAME < backend/migrations/008_fix_all_missing_columns.sql
```

Or apply manually - see section below.

---

## Missing Columns in Scan Table

### Required Columns
The `Scan` table needs these columns that are often missing in fresh installations:

**AI Configuration:**
- `aiAgentId` varchar(50) DEFAULT 'passive-recon-v1'
- `aiTokensUsed` int DEFAULT NULL
- `aiCostUsd` float DEFAULT NULL

**Exploit Agent:**
- `useExploitAgent` tinyint(1) NOT NULL DEFAULT 0
- `agentMaxIterations` int NOT NULL DEFAULT 5

**Raw Vulnerability Counts:**
- `rawCriticalCount` int DEFAULT NULL
- `rawHighCount` int DEFAULT NULL
- `rawMediumCount` int DEFAULT NULL
- `rawLowCount` int DEFAULT NULL
- `rawInfoCount` int DEFAULT NULL

**AI Validation & Scoring:**
- `scannerRawScore` int DEFAULT NULL
- `aiValidatedScore` int DEFAULT NULL
- `aiValidatedCount` int DEFAULT NULL
- `aiUnvalidatedCount` int DEFAULT NULL
- `aiConfirmedCritical` int DEFAULT NULL
- `aiConfirmedHigh` int DEFAULT NULL
- `aiConfirmedMedium` int DEFAULT NULL
- `aiConfirmedLow` int DEFAULT NULL

### Quick Fix
```sql
-- Use the consolidated migration script
SOURCE backend/migrations/008_fix_all_missing_columns.sql;
```

---

## Audit Logs Issues

### Symptom 1: Table doesn't exist
```
Table 'database.audit_logs' doesn't exist
```

### Solution
Create the table:
```sql
CREATE TABLE IF NOT EXISTS audit_logs (
    id varchar(191) NOT NULL DEFAULT (UUID()) PRIMARY KEY,
    user_id varchar(191) NOT NULL,
    action_type varchar(100) NOT NULL,
    entity_type varchar(100),
    entity_id varchar(191),
    action_details text,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    execution_time FLOAT,
    ip_address varchar(45),
    user_agent varchar(500),
    created_at datetime(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    INDEX idx_user_id (user_id),
    INDEX idx_action_type (action_type),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### Symptom 2: Field 'id' doesn't have default value
```
(1364, "Field 'id' doesn't have a default value")
```

### Solution
Add default UUID:
```sql
ALTER TABLE audit_logs
  MODIFY COLUMN id varchar(191) NOT NULL DEFAULT (UUID());
```

### Symptom 3: Wrong field names (camelCase vs snake_case)
```
Unknown column 'a.user_id' in 'field list'
```

### Solution
The migration script handles this, but manual fix:
```sql
ALTER TABLE audit_logs
  CHANGE userId user_id varchar(191) NOT NULL,
  CHANGE action action_type varchar(100) NOT NULL,
  CHANGE resourceId entity_id varchar(191),
  CHANGE resource entity_type varchar(100),
  CHANGE details action_details text,
  CHANGE ipAddress ip_address varchar(45),
  CHANGE userAgent user_agent varchar(500),
  CHANGE createdAt created_at datetime(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3);
```

---

## NextAuth Token Synchronization

### Symptom
- API returns 401 Unauthorized
- Browser console: "Invalid token: Signature verification failed"
- `/api/admin/users` returns 500 error

### Cause
Frontend and backend using different `NEXTAUTH_SECRET` values

### Solution
1. Generate new secret:
```bash
openssl rand -hex 32
```

2. Update BOTH files with the SAME secret:
   - `/var/www/RedScanAI/.env` (backend)
   - `/var/www/RedScanAI/frontend/.env.local` (frontend)

```env
NEXTAUTH_SECRET=your_new_secret_here
```

3. Restart services:
```bash
sudo systemctl restart redscanai-backend redscanai-frontend
```

4. Clear browser cookies or use incognito mode to test

---

## Ping Command Permissions

### Symptom
Console command `ping` returns:
```
ping: socktype: SOCK_RAW
ping: socket: Operation not permitted
ping: => missing cap_net_raw+p capability or setuid?
```

### Cause
SystemD service has `NoNewPrivileges=true` which blocks capability inheritance

### Solution

1. Set inheritable capability on ping:
```bash
sudo setcap cap_net_raw+eip /bin/ping
```

2. Add ambient capability to backend service:
```bash
sudo nano /etc/systemd/system/redscanai-backend.service
```

Add this line in `[Service]` section:
```ini
AmbientCapabilities=CAP_NET_RAW
```

3. Reload and restart:
```bash
sudo systemctl daemon-reload
sudo systemctl restart redscanai-backend
```

### Verify
```bash
systemctl show redscanai-backend -p AmbientCapabilities
# Should show: AmbientCapabilities=cap_net_raw
```

---

## Missing Network Tools

### Symptom
Console commands return "Command not found":
- `whois`
- `traceroute`

### Solution
Install missing packages:

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y whois traceroute
```

**RHEL/Rocky:**
```bash
sudo dnf install -y whois traceroute
```

**macOS:**
```bash
brew install whois
# traceroute is built-in
```

### Verify
```bash
which ping nslookup dig host whois traceroute telnet
```

All should return paths. If not, install the corresponding package.

---

## Frontend API 500 Errors

### Symptom
`/api/admin/users` returns 500 Internal Server Error

### Common Causes & Solutions

#### 1. Backend returns non-JSON response
**Solution**: Already fixed in code with `safeResponseJson()` function

#### 2. Pydantic validation errors
Check backend logs for:
```
Input should be a valid integer, unable to parse string as an integer
```

**Solution**: Fix model type mismatches (e.g., `id: str` vs `id: int`)

#### 3. Database connection failed
**Solution**: Run migration 008 to add missing columns

#### 4. JWT token invalid
**Solution**: Sync NEXTAUTH_SECRET (see section above)

---

## Post-Installation Checklist

After installing, verify these items:

### 1. Database Health
```bash
curl -s http://localhost:8000/health | python3 -m json.tool
```

Should show:
```json
{
  "status": "healthy",
  "database_connected": true,
  "redis_connected": true
}
```

### 2. All Migrations Applied
```bash
# Check Scan table has all columns
mysql -u root -p -e "DESCRIBE redscanai.Scan" | grep -E "(aiAgentId|aiTokensUsed|rawCriticalCount)"
```

Should return rows for these columns.

### 3. Audit Logs Working
```bash
# Check audit_logs exists and has correct structure
mysql -u root -p -e "DESCRIBE redscanai.audit_logs" | grep -E "(id|user_id|action_type)"
```

### 4. Secrets Synchronized
```bash
# Both should output the same secret
grep NEXTAUTH_SECRET /var/www/RedScanAI/.env
grep NEXTAUTH_SECRET /var/www/RedScanAI/frontend/.env.local
```

### 5. Console Commands Work
Test in web console at `/dashboard/console`:
- `ping 8.8.8.8`
- `whois google.com`
- `nslookup google.com`

All should return successful output.

### 6. Services Running
```bash
sudo systemctl status redscanai-backend redscanai-frontend
```

Both should show "active (running)".

---

## Emergency Rollback

If something breaks badly:

### 1. Stop services
```bash
sudo systemctl stop redscanai-backend redscanai-frontend
```

### 2. Backup database
```bash
mysqldump -u root -p redscanai > backup_$(date +%Y%m%d_%H%M%S).sql
```

### 3. Check logs
```bash
sudo tail -100 /var/log/redscanai-backend.log
sudo tail -100 /var/log/redscanai-frontend.log
```

### 4. Restore from backup if needed
```bash
mysql -u root -p redscanai < backup_YYYYMMDD_HHMMSS.sql
```

---

## Missing Scan Endpoints

### Symptom
- Creating a scan returns 404 Not Found
- `/api/scans` endpoint not found
- Dashboard shows scans but clicking them gives 404

### Cause
The `/api/scans` folder was in `.gitignore` and not committed to the repository

### Solution
The scan endpoints should exist in `frontend/app/api/scans/` with the following structure:
```
frontend/app/api/scans/
├── route.ts                    # GET/POST scans
├── [id]/
│   ├── route.ts               # GET scan by ID
│   ├── sync/route.ts          # POST sync scan status
│   ├── cancel/route.ts        # POST cancel scan
│   ├── archive/route.ts       # POST archive scan
│   ├── restore/route.ts       # POST restore scan
│   ├── results/route.ts       # GET scan results
│   └── export-pdf/route.ts    # GET export as PDF
├── schedule/route.ts          # POST schedule scan
└── scheduled/
    ├── route.ts               # GET scheduled scans
    └── [id]/route.ts          # GET scheduled scan by ID
```

And the scan detail page should exist in:
```
frontend/app/dashboard/scans/[id]/page.tsx
```

**Note**: These files are copied from production server at `/opt/redscanai/frontend/`

---

## MySQL Connection Lost During Long Scans

### Symptom
```
Scan Failed
Task failed after retries: (pymysql.err.OperationalError) (2013, 'Lost connection to MySQL server during query')
```

Scans fail midway through with "Lost connection to MySQL server during query" error.

### Cause
During long-running scans (10+ minutes), the database connection can time out or be interrupted. The original implementation kept a single database session open for the entire scan duration, making it vulnerable to connection drops.

### Solution
The fix has two parts:

#### 1. Update Progress Function to Use Fresh Sessions
In `backend/celery_app.py`, the `update_progress()` function now creates a fresh database session for each progress update:

```python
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
```

#### 2. Add Retry Logic to update_scan()
In `backend/database.py`, the `update_scan()` function now includes automatic retry with exponential backoff:

```python
def update_scan(db, scan_id: str, update_data: dict, retries: int = 3) -> Optional[Scan]:
    """Update scan record with proper error handling and retry logic for connection issues"""
    import time
    from sqlalchemy.exc import OperationalError, DisconnectionError

    last_error = None
    for attempt in range(retries):
        try:
            scan = get_scan_by_id(db, scan_id)
            if scan:
                for key, value in update_data.items():
                    setattr(scan, key, value)
                scan.updatedAt = datetime.utcnow()
                db.commit()
                db.refresh(scan)
            return scan
        except (OperationalError, DisconnectionError) as e:
            # Connection lost - rollback and retry with exponential backoff
            last_error = e
            db.rollback()
            if attempt < retries - 1:
                wait_time = (attempt + 1) * 2  # 2s, 4s, 6s
                print(f"[DB RETRY] Connection lost during update_scan for {scan_id}, retrying in {wait_time}s (attempt {attempt+1}/{retries})")
                time.sleep(wait_time)
                # Force connection refresh
                try:
                    db.close()
                    db = _session_factory()
                except Exception:
                    pass
            else:
                print(f"[DB ERROR] update_scan failed after {retries} retries for {scan_id}: {e}")
        except Exception as e:
            # Other errors - rollback and raise immediately
            last_error = e
            db.rollback()
            print(f"[DB ERROR] update_scan failed for {scan_id}: {e}")
            break

    raise Exception(f"Task failed after retries: {last_error}")
```

### Apply the Fix
After updating the code, restart both backend and celery services:

```bash
sudo systemctl restart redscanai-backend redscanai-celery
```

### Verify
Check celery logs to ensure it restarted cleanly:

```bash
sudo journalctl -u redscanai-celery -n 50
```

The fix will:
- Create a fresh database connection for each progress update
- Automatically retry failed database operations up to 3 times
- Use exponential backoff (2s, 4s, 6s) between retries
- Handle `InvalidRequestError` by creating completely fresh sessions
- Only fail the scan if all retry attempts are exhausted

### Common Error Messages Fixed:
- `Lost connection to MySQL server during query`
- `Can't reconnect until invalid transaction is rolled back`
- `InvalidRequestError: This Session's transaction has been rolled back`

---

## Getting Help

If you encounter issues not covered here:

1. Check the logs:
   - Backend: `/var/log/redscanai-backend.log`
   - Frontend: `/var/log/redscanai-frontend.log`

2. Verify database structure matches models in:
   - `backend/database.py`
   - `backend/api_server.py` (Pydantic models)

3. Test endpoints directly:
   ```bash
   curl -s http://localhost:8000/health
   curl -s http://localhost:8000/docs
   ```

4. Check GitHub issues or create a new one with:
   - Error message
   - Relevant log excerpts
   - Output of `systemctl status` for both services
   - Database version and OS info
