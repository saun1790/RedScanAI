-- =============================================================================
-- UNIFIED MIGRATION 001: User Table Updates
-- =============================================================================
-- Purpose: Add all missing User table columns in one migration
-- Combines:
--   - 002_add_username_to_user.sql
--   - 002_add_ai_analysis_enabled.sql
--   - 002_add_2fa_fields.sql
-- Date: 2026-01-06
-- =============================================================================

USE openpentest;

-- Add username field (unique login alternative to email)
ALTER TABLE `User`
ADD COLUMN IF NOT EXISTS `username` VARCHAR(191) NULL AFTER `name`,
ADD UNIQUE KEY IF NOT EXISTS `User_username_key` (`username`),
ADD KEY IF NOT EXISTS `User_username_idx` (`username`);

-- Add AI analysis control
ALTER TABLE `User`
ADD COLUMN IF NOT EXISTS `aiAnalysisEnabled` BOOLEAN NOT NULL DEFAULT TRUE AFTER `canUseAI`;

-- Add 2FA fields
ALTER TABLE `User`
ADD COLUMN IF NOT EXISTS `twoFactorEnabled` BOOLEAN NOT NULL DEFAULT FALSE AFTER `aiAnalysisEnabled`,
ADD COLUMN IF NOT EXISTS `twoFactorSecret` VARCHAR(255) NULL AFTER `twoFactorEnabled`;

-- Add 2FA index
CREATE INDEX IF NOT EXISTS `User_twoFactorEnabled_idx` ON `User`(`twoFactorEnabled`);

-- Verification query
SELECT
    'User table updated' AS status,
    COUNT(*) AS total_columns
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'openpentest'
  AND TABLE_NAME = 'User'
  AND COLUMN_NAME IN ('username', 'aiAnalysisEnabled', 'twoFactorEnabled', 'twoFactorSecret');
