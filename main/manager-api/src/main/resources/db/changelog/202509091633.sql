-- Add the Qwen3-ASR-Flash speech recognition service configuration
delete from `ai_model_provider` where id = 'SYSTEM_ASR_Qwen3Flash';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_ASR_Qwen3Flash', 'ASR', 'qwen3_asr_flash', 'Qwen3-ASR-Flash Speech Recognition', '[{"key":"api_key","label":"API key","type":"password"},{"key":"base_url","label":"Service URL","type":"string"},{"key":"model_name","label":"Model name","type":"string"},{"key":"output_dir","label":"Output directory","type":"string"}]', 17, 1, NOW(), 1, NOW());

delete from `ai_model_config` where id = 'ASR_Qwen3Flash';
INSERT INTO `ai_model_config` VALUES ('ASR_Qwen3Flash', 'ASR', 'Qwen3-ASR-Flash', 'Qwen speech recognition service', 0, 1, '{"type": "qwen3_asr_flash", "api_key": "", "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model_name": "qwen3-asr-flash", "output_dir": "tmp/", "enable_lid": true, "enable_itn": true}', 'https://help.aliyun.com/zh/bailian/', 'Supports multilingual and singing recognition, and noise rejection', 20, NULL, NULL, NULL, NULL);

-- Update the Qwen3-ASR-Flash model configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://bailian.console.aliyun.com/?apiKey=1&tab=doc#/doc/?type=model&url=2979031',
`remark` = 'Qwen3-ASR-Flash configuration:
1. Sign in to the Alibaba Cloud Model Studio platform: https://bailian.console.aliyun.com/
2. Create an API key: https://bailian.console.aliyun.com/#/api-key
3. Qwen3-ASR-Flash is based on the Qwen multimodal foundation model and supports multilingual recognition, singing recognition, noise rejection, and more.
' WHERE `id` = 'ASR_Qwen3Flash';
