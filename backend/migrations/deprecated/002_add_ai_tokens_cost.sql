-- Migration: Add AI tokens and cost tracking columns
-- Date: 2025-12-31

-- Add aiTokensUsed column to track tokens consumed by AI analysis
ALTER TABLE `Scan` ADD COLUMN `aiTokensUsed` INT NULL;

-- Add aiCostUsd column to track estimated cost in USD
ALTER TABLE `Scan` ADD COLUMN `aiCostUsd` FLOAT NULL;

-- Add index for cost analysis queries
CREATE INDEX `Scan_aiCostUsd_idx` ON `Scan` (`aiCostUsd`);
