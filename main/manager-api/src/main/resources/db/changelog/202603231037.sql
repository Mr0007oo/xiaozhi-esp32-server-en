-- Add a memory model provider that only reports chat history

delete from `ai_model_provider` where `id` = 'SYSTEM_Memory_mem_report_only';
delete from `ai_model_config` where `id` = 'Memory_mem_report_only';

INSERT INTO `ai_model_provider` VALUES ('SYSTEM_Memory_mem_report_only', 'Memory', 'mem_report_only', 'Report chat history only', '[]', 4, 1, NOW(), 1, NOW());
INSERT INTO `ai_model_config` VALUES ('Memory_mem_report_only', 'Memory', 'mem_report_only', 'Report chat history only', 0, 1, '{"type": "mem_report_only"}', NULL, 'Reports chat history only; does not summarize memories', 3, NULL, NULL, NULL, NULL);
