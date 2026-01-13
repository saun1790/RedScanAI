-- Add Google OAuth support to User table
-- Migration: add_google_oauth
-- Date: 2026-01-12

-- Add googleId column for Google OAuth authentication (if not exists)
SET @col_exists = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
                   WHERE TABLE_SCHEMA = 'openpentest' 
                   AND TABLE_NAME = 'User' 
                   AND COLUMN_NAME = 'googleId');

SET @query = IF(@col_exists = 0,
    'ALTER TABLE User ADD COLUMN googleId VARCHAR(191) NULL UNIQUE',
    'SELECT "Column googleId already exists" AS Info');

PREPARE stmt FROM @query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Create index for faster lookups
SET @idx_exists = (SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS 
                   WHERE TABLE_SCHEMA = 'openpentest' 
                   AND TABLE_NAME = 'User' 
                   AND INDEX_NAME = 'User_googleId_idx');

SET @query2 = IF(@idx_exists = 0,
    'CREATE INDEX User_googleId_idx ON User(googleId)',
    'SELECT "Index User_googleId_idx already exists" AS Info');

PREPARE stmt2 FROM @query2;
EXECUTE stmt2;
DEALLOCATE PREPARE stmt2;
