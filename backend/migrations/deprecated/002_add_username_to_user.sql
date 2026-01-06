-- Add username field to User table
-- Migration: 002_add_username_to_user.sql

-- Add username column
ALTER TABLE `User` 
ADD COLUMN `username` VARCHAR(191) NULL AFTER `name`,
ADD UNIQUE KEY `User_username_key` (`username`);

-- Add index for faster lookups
ALTER TABLE `User`
ADD KEY `User_username_idx` (`username`);
