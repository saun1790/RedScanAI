-- Migration: Add aiAgentId column to Scan table
-- Date: 2026-01-04
-- Description: Add AI agent selection field to track which agent was used for each scan

ALTER TABLE `Scan` 
ADD COLUMN `aiAgentId` VARCHAR(50) NULL DEFAULT 'passive-recon-v1' AFTER `aiModel`;

-- Update existing scans to have default agent
UPDATE `Scan` 
SET `aiAgentId` = 'passive-recon-v1' 
WHERE `aiAgentId` IS NULL AND `useAI` = 1;

-- Add index for filtering by agent
CREATE INDEX `idx_ai_agent_id` ON `Scan` (`aiAgentId`);
