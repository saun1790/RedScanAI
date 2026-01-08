-- Migration: Add audit_logs table for system-wide audit trail
-- Description: Track all user actions in the system (console, scans, endpoints, settings, etc.)
-- Created: 2026-01-08

CREATE TABLE IF NOT EXISTS audit_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(191) NOT NULL,
    action_type VARCHAR(50) NOT NULL COMMENT 'console_command, scan_create, scan_delete, endpoint_create, endpoint_delete, login, logout, password_change, settings_update, etc.',
    entity_type VARCHAR(50) COMMENT 'scan, endpoint, user, agent, schedule, etc.',
    entity_id VARCHAR(191) COMMENT 'ID of the affected entity',
    action_details JSON COMMENT 'Full details of the action (command args, changed fields, etc.)',
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    ip_address VARCHAR(45) COMMENT 'IPv4 or IPv6 address',
    user_agent TEXT,
    execution_time DECIMAL(10,2) COMMENT 'For commands/operations that have execution time',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_action_type (action_type),
    INDEX idx_entity_type (entity_type),
    INDEX idx_entity_id (entity_id),
    INDEX idx_created_at (created_at),
    INDEX idx_success (success),
    FOREIGN KEY (user_id) REFERENCES User(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Add comment
ALTER TABLE audit_logs COMMENT='System-wide audit trail for all user actions';

-- Drop old console_commands table if it exists
DROP TABLE IF EXISTS console_commands;
