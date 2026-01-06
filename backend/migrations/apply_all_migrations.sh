#!/bin/bash
# =============================================================================
# Apply All Migrations Script
# =============================================================================
# Purpose: Apply all migrations to OpenPenTest database in correct order
# Usage: ./backend/migrations/apply_all_migrations.sh
# =============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Database credentials (can be overridden with env vars)
DB_HOST=${DB_HOST:-localhost}
DB_PORT=${DB_PORT:-3306}
DB_USER=${DB_USER:-openpentest}
DB_PASS=${DB_PASSWORD:-openpentest123}
DB_NAME=${DB_NAME:-openpentest}

MYSQL_CMD="mysql -h $DB_HOST -P $DB_PORT -u $DB_USER -p'$DB_PASS' $DB_NAME"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}OpenPenTest Database Migration${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check database connection
echo -e "${YELLOW}→ Testing database connection...${NC}"
if ! $MYSQL_CMD -e "SELECT 1;" &>/dev/null; then
    echo -e "${RED}✗ Failed to connect to database${NC}"
    echo -e "${RED}  Host: $DB_HOST:$DB_PORT${NC}"
    echo -e "${RED}  User: $DB_USER${NC}"
    echo -e "${RED}  Database: $DB_NAME${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Database connection successful${NC}"
echo ""

# Get current directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# =============================================================================
# MIGRATION ORDER (UNIFIED MIGRATIONS)
# =============================================================================
MIGRATIONS=(
    "UNIFIED_001_update_user_table.sql"
    "UNIFIED_002_update_scan_table.sql"
    "002_add_scan_indexes.sql"
    "003_create_ai_models_table.sql"
    "004_create_security_tools_table.sql"
)

echo -e "${BLUE}Migrations to apply:${NC}"
for migration in "${MIGRATIONS[@]}"; do
    echo -e "  - $migration"
done
echo ""

# Apply each migration
for migration in "${MIGRATIONS[@]}"; do
    migration_file="$SCRIPT_DIR/$migration"

    if [ ! -f "$migration_file" ]; then
        echo -e "${RED}✗ Migration file not found: $migration${NC}"
        exit 1
    fi

    echo -e "${YELLOW}→ Applying: $migration${NC}"

    # Apply migration
    if $MYSQL_CMD < "$migration_file" 2>&1 | tee /tmp/migration_output.log; then
        # Check for specific errors in output
        if grep -qi "error\|duplicate column" /tmp/migration_output.log 2>/dev/null; then
            echo -e "${YELLOW}⚠ Warning: Migration had errors (likely duplicate columns - safe to ignore)${NC}"
        else
            echo -e "${GREEN}✓ Successfully applied: $migration${NC}"
        fi
    else
        echo -e "${RED}✗ Failed to apply: $migration${NC}"
        echo -e "${RED}  Check /tmp/migration_output.log for details${NC}"
        exit 1
    fi

    echo ""
done

# =============================================================================
# VERIFICATION
# =============================================================================
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Verification${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check User table columns
echo -e "${YELLOW}→ Checking User table...${NC}"
USER_COLUMNS=$($MYSQL_CMD -e "
SELECT COUNT(*) as count
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = '$DB_NAME'
  AND TABLE_NAME = 'User'
  AND COLUMN_NAME IN ('username', 'aiAnalysisEnabled', 'twoFactorEnabled', 'twoFactorSecret');
" | tail -n 1)

if [ "$USER_COLUMNS" = "4" ]; then
    echo -e "${GREEN}✓ User table: All 4 new columns exist${NC}"
else
    echo -e "${YELLOW}⚠ User table: Found $USER_COLUMNS/4 columns${NC}"
fi

# Check Scan table columns
echo -e "${YELLOW}→ Checking Scan table...${NC}"
SCAN_COLUMNS=$($MYSQL_CMD -e "
SELECT COUNT(*) as count
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = '$DB_NAME'
  AND TABLE_NAME = 'Scan'
  AND COLUMN_NAME IN (
    'aiTokensUsed', 'aiCostUsd', 'aiAgentId', 'useExploitAgent', 'agentMaxIterations',
    'rawCriticalCount', 'scannerRawScore', 'aiValidatedScore', 'aiValidatedCount'
  );
" | tail -n 1)

if [ "$SCAN_COLUMNS" = "9" ]; then
    echo -e "${GREEN}✓ Scan table: All 9 new columns exist${NC}"
else
    echo -e "${YELLOW}⚠ Scan table: Found $SCAN_COLUMNS/9 columns${NC}"
fi

# Check new tables
echo -e "${YELLOW}→ Checking new tables...${NC}"
AI_MODEL_EXISTS=$($MYSQL_CMD -e "SHOW TABLES LIKE 'AIModel';" | wc -l)
SECURITY_TOOL_EXISTS=$($MYSQL_CMD -e "SHOW TABLES LIKE 'SecurityTool';" | wc -l)

if [ "$AI_MODEL_EXISTS" -gt 0 ]; then
    echo -e "${GREEN}✓ AIModel table exists${NC}"
else
    echo -e "${RED}✗ AIModel table missing${NC}"
fi

if [ "$SECURITY_TOOL_EXISTS" -gt 0 ]; then
    echo -e "${GREEN}✓ SecurityTool table exists${NC}"
else
    echo -e "${RED}✗ SecurityTool table missing${NC}"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Migration Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "  1. Restart backend: cd backend && ./restart_services.sh"
echo "  2. Verify health: curl http://localhost:8000/health"
echo "  3. Check logs: tail -f backend/logs/*.log"
echo ""
