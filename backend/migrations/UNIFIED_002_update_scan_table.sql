-- =============================================================================
-- UNIFIED MIGRATION 002: Scan Table Updates
-- =============================================================================
-- Purpose: Add all missing Scan table columns in one migration
-- Combines:
--   - 002_add_ai_tokens_cost.sql
--   - 002_add_exploit_agent_to_scans.sql
--   - 002_add_ai_agent_id_to_scan.sql
--   - 005_add_dual_scoring_fields.sql
-- Date: 2026-01-06
-- =============================================================================

USE openpentest;

-- =============================================================================
-- AI TRACKING FIELDS
-- =============================================================================

-- AI tokens and cost tracking
ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `aiTokensUsed` INT NULL COMMENT 'Tokens consumed by AI analysis' AFTER `aiModel`,
ADD COLUMN IF NOT EXISTS `aiCostUsd` FLOAT NULL COMMENT 'Estimated cost in USD' AFTER `aiTokensUsed`;

-- AI agent selection
ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `aiAgentId` VARCHAR(50) NULL DEFAULT 'passive-recon-v1' COMMENT 'AI agent used for scan' AFTER `aiCostUsd`;

-- =============================================================================
-- EXPLOIT AGENT FIELDS
-- =============================================================================

ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `useExploitAgent` TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Whether AI Exploit Agent was enabled' AFTER `aiAgentId`,
ADD COLUMN IF NOT EXISTS `agentMaxIterations` INT NOT NULL DEFAULT 5 COMMENT 'Max iterations for Exploit Agent per vuln' AFTER `useExploitAgent`;

-- =============================================================================
-- DUAL SCORING SYSTEM (Raw Scanner + AI-Validated)
-- =============================================================================

-- Raw severity counts (ungrouped scanner findings)
ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `rawCriticalCount` INT NULL COMMENT 'Raw critical findings (ungrouped)' AFTER `infoCount`,
ADD COLUMN IF NOT EXISTS `rawHighCount` INT NULL COMMENT 'Raw high findings (ungrouped)' AFTER `rawCriticalCount`,
ADD COLUMN IF NOT EXISTS `rawMediumCount` INT NULL COMMENT 'Raw medium findings (ungrouped)' AFTER `rawHighCount`,
ADD COLUMN IF NOT EXISTS `rawLowCount` INT NULL COMMENT 'Raw low findings (ungrouped)' AFTER `rawMediumCount`,
ADD COLUMN IF NOT EXISTS `rawInfoCount` INT NULL COMMENT 'Raw info findings (ungrouped)' AFTER `rawLowCount`;

-- Risk scores
ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `scannerRawScore` INT NULL COMMENT 'Risk score from raw scanner findings (0-100)' AFTER `rawInfoCount`,
ADD COLUMN IF NOT EXISTS `aiValidatedScore` INT NULL COMMENT 'Risk score from AI-validated findings (0-100)' AFTER `scannerRawScore`;

-- AI validation statistics (only when useAI=true)
ALTER TABLE `Scan`
ADD COLUMN IF NOT EXISTS `aiValidatedCount` INT NULL COMMENT 'Number of AI-validated vulnerabilities' AFTER `aiValidatedScore`,
ADD COLUMN IF NOT EXISTS `aiUnvalidatedCount` INT NULL COMMENT 'Number of vulnerabilities skipped by AI' AFTER `aiValidatedCount`,
ADD COLUMN IF NOT EXISTS `aiConfirmedCritical` INT NULL COMMENT 'AI-confirmed critical (confidence >= 0.70)' AFTER `aiUnvalidatedCount`,
ADD COLUMN IF NOT EXISTS `aiConfirmedHigh` INT NULL COMMENT 'AI-confirmed high (confidence >= 0.70)' AFTER `aiConfirmedCritical`,
ADD COLUMN IF NOT EXISTS `aiConfirmedMedium` INT NULL COMMENT 'AI-confirmed medium (confidence >= 0.70)' AFTER `aiConfirmedHigh`,
ADD COLUMN IF NOT EXISTS `aiConfirmedLow` INT NULL COMMENT 'AI-confirmed low (confidence >= 0.70)' AFTER `aiConfirmedMedium`;

-- =============================================================================
-- INDEXES FOR PERFORMANCE
-- =============================================================================

CREATE INDEX IF NOT EXISTS `Scan_aiCostUsd_idx` ON `Scan` (`aiCostUsd`);
CREATE INDEX IF NOT EXISTS `idx_ai_agent_id` ON `Scan` (`aiAgentId`);
CREATE INDEX IF NOT EXISTS `idx_Scan_useExploitAgent` ON `Scan` (`useExploitAgent`);
CREATE INDEX IF NOT EXISTS `idx_Scan_scannerRawScore` ON `Scan` (`scannerRawScore`);
CREATE INDEX IF NOT EXISTS `idx_Scan_aiValidatedScore` ON `Scan` (`aiValidatedScore`);

-- =============================================================================
-- UPDATE EXISTING SCANS
-- =============================================================================

-- Set default agent for existing AI scans
UPDATE `Scan`
SET `aiAgentId` = 'passive-recon-v1'
WHERE `aiAgentId` IS NULL AND `useAI` = 1;

-- Verification query
SELECT
    'Scan table updated' AS status,
    COUNT(*) AS total_new_columns
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'openpentest'
  AND TABLE_NAME = 'Scan'
  AND COLUMN_NAME IN (
    'aiTokensUsed', 'aiCostUsd', 'aiAgentId', 'useExploitAgent', 'agentMaxIterations',
    'rawCriticalCount', 'scannerRawScore', 'aiValidatedScore', 'aiValidatedCount'
  );
