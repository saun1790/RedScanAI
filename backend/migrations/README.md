# Database Migrations

## 🎯 Quick Start

Apply all missing migrations to your database:

```bash
cd backend/migrations
./apply_all_migrations.sh
```

That's it! The script automatically:
- ✅ Checks database connection
- ✅ Applies all migrations in correct order
- ✅ Skips duplicate columns (safe)
- ✅ Verifies all changes

---

## 📋 Current Migrations (Unified)

| File | Description | Tables Affected |
|------|-------------|-----------------|
| **UNIFIED_001_update_user_table.sql** | Add username, AI controls, 2FA fields | User |
| **UNIFIED_002_update_scan_table.sql** | Add AI tracking, exploit agent, dual scoring | Scan |
| **002_add_scan_indexes.sql** | Performance indexes for queries | Scan, ScheduledScan |
| **003_create_ai_models_table.sql** | Create AIModel table with default models | AIModel (new) |
| **004_create_security_tools_table.sql** | Create SecurityTool table | SecurityTool (new) |

---

## 🔄 What Gets Added

### User Table (UNIFIED_001)
```sql
username            VARCHAR(191)   -- Alternative login to email
aiAnalysisEnabled   BOOLEAN        -- Per-user AI control
twoFactorEnabled    BOOLEAN        -- 2FA enabled flag
twoFactorSecret     VARCHAR(255)   -- 2FA secret key
```

### Scan Table (UNIFIED_002)
```sql
-- AI Tracking
aiTokensUsed        INT            -- Tokens consumed
aiCostUsd           FLOAT          -- Estimated cost USD
aiAgentId           VARCHAR(50)    -- Agent used (passive-recon-v1, etc)

-- Exploit Agent
useExploitAgent     TINYINT(1)     -- Was exploit agent enabled
agentMaxIterations  INT            -- Max iterations per vuln

-- Dual Scoring System
rawCriticalCount    INT            -- Raw ungrouped critical findings
rawHighCount        INT            -- Raw ungrouped high findings
rawMediumCount      INT            -- Raw ungrouped medium findings
rawLowCount         INT            -- Raw ungrouped low findings
rawInfoCount        INT            -- Raw ungrouped info findings
scannerRawScore     INT            -- Risk score from scanner (0-100)
aiValidatedScore    INT            -- Risk score from AI validation (0-100)
aiValidatedCount    INT            -- Number of AI-validated vulns
aiUnvalidatedCount  INT            -- Number of vulns skipped by AI
aiConfirmedCritical INT            -- AI-confirmed critical (confidence >= 0.70)
aiConfirmedHigh     INT            -- AI-confirmed high (confidence >= 0.70)
aiConfirmedMedium   INT            -- AI-confirmed medium (confidence >= 0.70)
aiConfirmedLow      INT            -- AI-confirmed low (confidence >= 0.70)
```

### New Tables
- **AIModel**: Stores AI model configurations (OpenAI, Anthropic, Gemini)
- **SecurityTool**: Tracks security tools metadata and versions

---

## 🛠️ Manual Application

### Apply All Migrations

```bash
mysql -u openpentest -p openpentest < UNIFIED_001_update_user_table.sql
mysql -u openpentest -p openpentest < UNIFIED_002_update_scan_table.sql
mysql -u openpentest -p openpentest < 002_add_scan_indexes.sql
mysql -u openpentest -p openpentest < 003_create_ai_models_table.sql
mysql -u openpentest -p openpentest < 004_create_security_tools_table.sql
```

### Apply Single Migration

```bash
mysql -u openpentest -p openpentest < UNIFIED_001_update_user_table.sql
```

### With Environment Variables

```bash
export DB_HOST=mysql.production.com
export DB_PORT=3306
export DB_USER=openpentest
export DB_PASSWORD=your_secure_password

./apply_all_migrations.sh
```

---

## 🐳 Docker Usage

### Local MySQL Container

```bash
cd docker
docker-compose exec mysql mysql -u openpentest -p openpentest < ../backend/migrations/apply_all_migrations.sh
```

Or copy migrations into container:

```bash
docker cp backend/migrations/ openpentest-mysql:/tmp/
docker-compose exec mysql bash
cd /tmp/migrations
./apply_all_migrations.sh
```

### External MySQL

```bash
mysql -h your-external-mysql.com -u openpentest -p openpentest < backend/migrations/UNIFIED_001_update_user_table.sql
```

---

## ⚠️ Important Notes

### Safe to Run Multiple Times
All migrations use `IF NOT EXISTS` or `ADD COLUMN IF NOT EXISTS`, so they're safe to run multiple times without errors.

### Duplicate Column Warnings
You may see warnings like:
```
Duplicate column name 'isArchived'
```

This is **SAFE** - it means the column already exists. The migration skips it automatically.

### Backup First (Production)
Always backup your database before migrations in production:

```bash
# Backup
mysqldump -u openpentest -p openpentest > backup_$(date +%Y%m%d).sql

# Restore if needed
mysql -u openpentest -p openpentest < backup_20260106.sql
```

---

## 🔍 Verification

### Check User Table

```sql
SELECT
    COLUMN_NAME,
    DATA_TYPE,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'openpentest'
  AND TABLE_NAME = 'User'
  AND COLUMN_NAME IN ('username', 'aiAnalysisEnabled', 'twoFactorEnabled', 'twoFactorSecret')
ORDER BY ORDINAL_POSITION;
```

Expected: 4 rows

### Check Scan Table

```sql
SELECT COUNT(*) as new_columns
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'openpentest'
  AND TABLE_NAME = 'Scan'
  AND COLUMN_NAME IN (
    'aiTokensUsed', 'aiCostUsd', 'aiAgentId', 'useExploitAgent', 'agentMaxIterations',
    'rawCriticalCount', 'scannerRawScore', 'aiValidatedScore', 'aiValidatedCount'
  );
```

Expected: 9

### Check New Tables

```sql
SHOW TABLES LIKE 'AIModel';
SHOW TABLES LIKE 'SecurityTool';

-- Count records in AIModel
SELECT COUNT(*) FROM AIModel;  -- Should be 25 (default models)

-- Count records in SecurityTool
SELECT COUNT(*) FROM SecurityTool;  -- Should be 17 (default tools)
```

---

## 📁 Old Migrations (Deprecated)

The following files have been **consolidated** into unified migrations:

### Moved to `/deprecated/` folder:
- `002_add_username_to_user.sql` → Now in UNIFIED_001
- `002_add_ai_analysis_enabled.sql` → Now in UNIFIED_001
- `002_add_2fa_fields.sql` → Now in UNIFIED_001
- `002_add_ai_tokens_cost.sql` → Now in UNIFIED_002
- `002_add_exploit_agent_to_scans.sql` → Now in UNIFIED_002
- `002_add_ai_agent_id_to_scan.sql` → Now in UNIFIED_002
- `005_add_dual_scoring_fields.sql` → Now in UNIFIED_002
- `002_add_is_archived_to_scan.sql` → Already in database_structure.sql

**Do NOT apply these old files** - use the unified versions instead!

---

## 🚨 Troubleshooting

### "Access denied" Error

Check your database credentials in `.env`:

```env
DB_HOST=localhost
DB_USER=openpentest
DB_PASSWORD=your_password
DB_NAME=openpentest
```

### "Table doesn't exist" Error

Make sure you've run `database_structure.sql` first:

```bash
mysql -u openpentest -p openpentest < backend/database_structure.sql
```

### "Duplicate column" Warnings

This is **normal and safe**. It means the column already exists. The migration will skip it.

### Migration Hangs

Check if MySQL is running:

```bash
# macOS
brew services list | grep mysql

# Linux
systemctl status mysql

# Docker
docker-compose ps mysql
```

---

## 📞 Support

If you encounter issues:
1. Check database connection: `mysql -u openpentest -p`
2. Review migration logs: `/tmp/migration_output.log`
3. Check backend logs: `backend/logs/*.log`
4. Verify MySQL version: `mysql --version` (requires 8.0+)
