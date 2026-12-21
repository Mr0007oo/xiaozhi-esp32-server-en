-- Allow complete language descriptions for TTS voices.
-- Keep existing migration files unchanged to preserve Liquibase checksums.
ALTER TABLE `ai_tts_voice`
    MODIFY COLUMN `languages` VARCHAR(255) COMMENT 'Language';
