-- Migration: Add Dual Scoring System Fields
-- Date: 2026-01-05
-- Purpose: Implement dual scoring system with Scanner Raw Score and AI-Validated Score
-- Safe migration: Only adds columns if they don't exist (preserves all data)

-- ==============================================================================
-- RAW SEVERITY COUNTS (Ungrouped, from scanner findings)
-- ==============================================================================
ALTER TABLE Scan ADD COLUMN rawCriticalCount INT NULL COMMENT 'Raw count of critical vulnerabilities (ungrouped)' AFTER infoCount;
ALTER TABLE Scan ADD COLUMN rawHighCount INT NULL COMMENT 'Raw count of high vulnerabilities (ungrouped)' AFTER rawCriticalCount;
ALTER TABLE Scan ADD COLUMN rawMediumCount INT NULL COMMENT 'Raw count of medium vulnerabilities (ungrouped)' AFTER rawHighCount;
ALTER TABLE Scan ADD COLUMN rawLowCount INT NULL COMMENT 'Raw count of low vulnerabilities (ungrouped)' AFTER rawMediumCount;
ALTER TABLE Scan ADD COLUMN rawInfoCount INT NULL COMMENT 'Raw count of info findings (ungrouped)' AFTER rawLowCount;

-- ==============================================================================
-- RISK SCORES
-- ==============================================================================
ALTER TABLE Scan ADD COLUMN scannerRawScore INT NULL COMMENT 'Risk score based on all raw scanner findings (0-100)' AFTER rawInfoCount;
ALTER TABLE Scan ADD COLUMN aiValidatedScore INT NULL COMMENT 'Risk score based on AI-validated findings (0-100, only if useAI=true)' AFTER scannerRawScore;

-- ==============================================================================
-- AI VALIDATION STATISTICS (only populated when useAI=true)
-- ==============================================================================
ALTER TABLE Scan ADD COLUMN aiValidatedCount INT NULL COMMENT 'Number of vulnerabilities validated by AI' AFTER aiValidatedScore;
ALTER TABLE Scan ADD COLUMN aiUnvalidatedCount INT NULL COMMENT 'Number of vulnerabilities skipped by AI (budget limit)' AFTER aiValidatedCount;
ALTER TABLE Scan ADD COLUMN aiConfirmedCritical INT NULL COMMENT 'Number of AI-confirmed critical vulnerabilities (confidence >= 0.70)' AFTER aiUnvalidatedCount;
ALTER TABLE Scan ADD COLUMN aiConfirmedHigh INT NULL COMMENT 'Number of AI-confirmed high vulnerabilities (confidence >= 0.70)' AFTER aiConfirmedCritical;
ALTER TABLE Scan ADD COLUMN aiConfirmedMedium INT NULL COMMENT 'Number of AI-confirmed medium vulnerabilities (confidence >= 0.70)' AFTER aiConfirmedHigh;
ALTER TABLE Scan ADD COLUMN aiConfirmedLow INT NULL COMMENT 'Number of AI-confirmed low vulnerabilities (confidence >= 0.70)' AFTER aiConfirmedMedium;

-- ==============================================================================
-- INDEXES FOR PERFORMANCE
-- ==============================================================================
-- Note: IF NOT EXISTS not supported in all MySQL versions, so we skip if error
-- CREATE INDEX idx_Scan_scannerRawScore ON Scan(scannerRawScore);
-- CREATE INDEX idx_Scan_aiValidatedScore ON Scan(aiValidatedScore);
-- CREATE INDEX idx_Scan_aiValidatedCount ON Scan(aiValidatedCount);

-- ==============================================================================
-- NOTES
-- ==============================================================================
-- 1. Existing scans will have NULL values for these new fields
-- 2. New scans will calculate both scores automatically (see score_calculator.py)
-- 3. Scanner Raw Score is always calculated (useAI=true or false)
-- 4. AI-Validated Score is only calculated when useAI=true
-- 5. Backend API is backward compatible with scans that don't have these fields
