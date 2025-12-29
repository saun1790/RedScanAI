-- Migration: Add API key columns to User table
-- Date: 2024-12-29
-- Description: Adds encrypted API key storage columns for OpenAI, Anthropic, and Google

ALTER TABLE `User` 
ADD COLUMN `openaiApiKey` VARCHAR(500) NULL COMMENT 'Encrypted OpenAI API key',
ADD COLUMN `anthropicApiKey` VARCHAR(500) NULL COMMENT 'Encrypted Anthropic API key',
ADD COLUMN `googleApiKey` VARCHAR(500) NULL COMMENT 'Encrypted Google API key';
