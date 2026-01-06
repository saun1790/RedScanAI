-- Add 2FA fields to User table
-- Run with: mysql -u openpentest -p openpentest < backend/migrations/002_add_2fa_fields.sql

ALTER TABLE User 
ADD COLUMN twoFactorEnabled BOOLEAN NOT NULL DEFAULT FALSE AFTER aiAnalysisEnabled,
ADD COLUMN twoFactorSecret VARCHAR(255) NULL AFTER twoFactorEnabled;

-- Add index for querying users with 2FA
CREATE INDEX User_twoFactorEnabled_idx ON User(twoFactorEnabled);
