-- Add aiAnalysisEnabled column to User table
-- This allows per-user control over AI analysis features
ALTER TABLE User ADD COLUMN aiAnalysisEnabled BOOLEAN NOT NULL DEFAULT TRUE;
