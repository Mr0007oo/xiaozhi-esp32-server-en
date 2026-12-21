-- Widen model and voice display-name columns.
-- Keep this migration immediately after the initial schema creation so
-- all subsequent seed migrations can insert their full display names.

ALTER TABLE `ai_tts_voice`
    MODIFY COLUMN `name` VARCHAR(255) COMMENT 'Voice name';

ALTER TABLE `ai_model_provider`
    MODIFY COLUMN `name` VARCHAR(255) COMMENT 'Provider name';

ALTER TABLE `ai_model_config`
    MODIFY COLUMN `model_name` VARCHAR(255) COMMENT 'Model name';
