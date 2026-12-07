-- Migration: add integrity_flag and flag_reason to submissions
-- Date: 2026-11-25

ALTER TABLE submissions
  ADD COLUMN IF NOT EXISTS integrity_flag  VARCHAR(30)  NULL DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS flag_reason     VARCHAR(300) NULL DEFAULT NULL;
