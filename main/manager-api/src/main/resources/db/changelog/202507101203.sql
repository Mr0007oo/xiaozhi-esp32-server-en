-- OpenAI ASR provider
delete from `ai_model_provider` where id = 'SYSTEM_ASR_OpenaiASR';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_ASR_OpenaiASR', 'ASR', 'openai', 'OpenAI Speech Recognition', '[{"key": "base_url", "type": "string", "label": "Base URL"}, {"key": "model_name", "type": "string", "label": "Model name"}, {"key": "api_key", "type": "string", "label": "API key"}, {"key": "output_dir", "type": "string", "label": "Output directory"}]', 9, 1, NOW(), 1, NOW());


-- OpenAI ASR model configuration
delete from `ai_model_config` where id = 'ASR_OpenaiASR';
INSERT INTO `ai_model_config` VALUES ('ASR_OpenaiASR', 'ASR', 'OpenaiASR', 'OpenAI Speech Recognition', 0, 1, '{\"type\": \"openai\", \"api_key\": \"\", \"base_url\": \"https://api.openai.com/v1/audio/transcriptions\", \"model_name\": \"gpt-4o-mini-transcribe\", \"output_dir\": \"tmp/\"}', NULL, NULL, 9, NULL, NULL, NULL, NULL);

-- Groq ASR model configuration
delete from `ai_model_config` where id = 'ASR_GroqASR';
INSERT INTO `ai_model_config` VALUES ('ASR_GroqASR', 'ASR', 'GroqASR', 'Groq Speech Recognition', 0, 1, '{\"type\": \"openai\", \"api_key\": \"\", \"base_url\": \"https://api.groq.com/openai/v1/audio/transcriptions\", \"model_name\": \"whisper-large-v3-turbo\", \"output_dir\": \"tmp/\"}', NULL, NULL, 10, NULL, NULL, NULL, NULL);


-- Update OpenAI ASR configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://platform.openai.com/docs/api-reference/audio/createTranscription',
`remark` = 'OpenAI ASR configuration:
1. Create an organization on the OpenAI platform and obtain an api_key.
2. Supports speech recognition in Chinese, English, Japanese, Korean, and other languages; see https://platform.openai.com/docs/guides/speech-to-text
3. An internet connection is required.
4. Output files are saved in the tmp/ directory.
Application steps:
**OpenAI ASR application steps:**
1. Sign in to OpenAI Platform: https://auth.openai.com/log-in
2. Create an API key: https://platform.openai.com/settings/organization/api-keys
3. Choose gpt-4o-transcribe or GPT-4o mini Transcribe as the model.
' WHERE `id` = 'ASR_OpenaiASR';

-- Update Groq ASR configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://console.groq.com/docs/speech-to-text',
`remark` = 'Groq ASR configuration:
1. Sign in to the Groq Console: https://console.groq.com/home
2. Create an API key: https://console.groq.com/keys
3. Choose whisper-large-v3-turbo or whisper-large-v3 as the model (distil-whisper-large-v3-en supports English transcription only).
' WHERE `id` = 'ASR_GroqASR';