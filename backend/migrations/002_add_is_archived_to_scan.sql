-- Adds soft-archive flag to Scan records
ALTER TABLE `Scan`
  ADD COLUMN `isArchived` TINYINT(1) NOT NULL DEFAULT 0 AFTER `tags`;

CREATE INDEX `Scan_isArchived_idx` ON `Scan` (`isArchived`);
