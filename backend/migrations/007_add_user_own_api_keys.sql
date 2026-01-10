-- =============================================================================
-- MIGRATION 007: Add User Own API Keys Support
-- =============================================================================
-- Purpose: Allow users to use their own AI API keys
-- Adds:
--   - aiKeySource: 'organization' (uses global keys) or 'own' (user's own keys)
--   - ownOpenaiKey: Encrypted user's own OpenAI key
--   - ownAnthropicKey: Encrypted user's own Anthropic key
--   - ownGeminiKey: Encrypted user's own Gemini key
-- Date: 2026-01-10
-- =============================================================================

USE openpentest;

-- Add AI key source field (organization = use global keys, own = use personal keys)
ALTER TABLE `User`
ADD COLUMN IF NOT EXISTS `aiKeySource` ENUM('organization', 'own') NOT NULL DEFAULT 'organization' AFTER `aiAnalysisEnabled`;

-- Add encrypted personal API key fields
ALTER TABLE `User`
ADD COLUMN IF NOT EXISTS `ownOpenaiKey` TEXT NULL AFTER `aiKeySource`,
ADD COLUMN IF NOT EXISTS `ownAnthropicKey` TEXT NULL AFTER `ownOpenaiKey`,
ADD COLUMN IF NOT EXISTS `ownGeminiKey` TEXT NULL AFTER `ownAnthropicKey`;

-- Verification query
SELECT
    'User API keys fields added' AS status,
    COUNT(*) AS total_columns
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'openpentest'
  AND TABLE_NAME = 'User'
  AND COLUMN_NAME IN ('aiKeySource', 'ownOpenaiKey', 'ownAnthropicKey', 'ownGeminiKey');
