-- Add the Aliyun streaming ASR provider
delete from `ai_model_provider` where id = 'SYSTEM_ASR_AliyunStreamASR';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_ASR_AliyunStreamASR', 'ASR', 'aliyun_stream', 'Aliyun Speech Recognition (Streaming)', '[{"key":"appkey","label":"Application AppKey","type":"string"},{"key":"token","label":"Temporary token","type":"string"},{"key":"access_key_id","label":"AccessKey ID","type":"string"},{"key":"access_key_secret","label":"AccessKey Secret","type":"string"},{"key":"host","label":"Service address","type":"string"},{"key":"max_sentence_silence","label":"Sentence boundary detection time","type":"number"},{"key":"output_dir","label":"Output directory","type":"string"}]', 6, 1, NOW(), 1, NOW());

-- Add the Aliyun streaming ASR model configuration
delete from `ai_model_config` where id = 'ASR_AliyunStreamASR';
INSERT INTO `ai_model_config` VALUES ('ASR_AliyunStreamASR', 'ASR', 'AliyunStreamASR', 'Aliyun Speech Recognition (Streaming)', 0, 1, '{\"type\": \"aliyun_stream\", \"appkey\": \"\", \"token\": \"\", \"access_key_id\": \"\", \"access_key_secret\": \"\", \"host\": \"nls-gateway-cn-shanghai.aliyuncs.com\", \"max_sentence_silence\": 800, \"output_dir\": \"tmp/\"}', NULL, NULL, 8, NULL, NULL, NULL, NULL);

-- Update Aliyun streaming ASR configuration instructions
UPDATE `ai_model_config` SET 
`doc_link` = 'https://nls-portal.console.aliyun.com/',
`remark` = 'Aliyun streaming ASR configuration:
1. Standard Aliyun ASR performs one-shot recognition, while streaming ASR performs real-time streaming recognition.
2. Streaming ASR has lower latency and better responsiveness, making it suitable for voice interaction.
3. Create an application in the Aliyun Intelligent Speech Interaction console and obtain authentication credentials.
4. Supports real-time Chinese speech recognition, punctuation prediction, and inverse text normalization.
5. Requires a network connection; output files are saved in the tmp/ directory.
Application steps:
1. Visit https://nls-portal.console.aliyun.com/ to activate the Intelligent Speech Interaction service.
2. Visit https://nls-portal.console.aliyun.com/applist to create a project and obtain appkey.
3. Visit https://nls-portal.console.aliyun.com/overview to obtain a temporary token (or configure access_key_id and access_key_secret to obtain one automatically).
4. For dynamic token management, configuring access_key_id and access_key_secret is recommended.
5. The max_sentence_silence parameter controls sentence boundary detection time (milliseconds); default is 800 ms.
For more parameter details, see https://help.aliyun.com/zh/isi/developer-reference/real-time-speech-recognition
' WHERE `id` = 'ASR_AliyunStreamASR';
