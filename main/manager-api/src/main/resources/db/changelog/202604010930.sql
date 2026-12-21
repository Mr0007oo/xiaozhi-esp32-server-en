-- Update memory model names

UPDATE `ai_model_config` SET `model_name` = 'Local short-term memory (summarized)' WHERE `id` = 'Memory_mem_local_short';
UPDATE `ai_model_provider` SET `name` = 'Local short-term memory (summarized)' WHERE `id` = 'SYSTEM_Memory_mem_local_short';

UPDATE `ai_model_config` SET `model_name` = 'Report chat history only (do not summarize memories)' WHERE `id` = 'Memory_mem_report_only';
UPDATE `ai_model_provider` SET `name` = 'Report chat history only (do not summarize memories)' WHERE `id` = 'SYSTEM_Memory_mem_report_only';
