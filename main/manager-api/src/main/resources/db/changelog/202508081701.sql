-- Add the Index-TTS-vLLM streaming TTS provider
delete from `ai_model_provider` where id = 'SYSTEM_TTS_IndexStreamTTS';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_TTS_IndexStreamTTS', 'TTS', 'index_stream', 'Index-TTS-vLLM Streaming Speech Synthesis', '[{"key":"api_url","label":"API service URL","type":"string"},{"key":"voice","label":"Default voice","type":"string"},{"key":"audio_format","label":"Audio format","type":"string"},{"key":"output_dir","label":"Output directory","type":"string"}]', 16, 1, NOW(), 1, NOW());

-- Add the Index-TTS-vLLM streaming TTS model configuration
delete from `ai_model_config` where id = 'TTS_IndexStreamTTS';
INSERT INTO `ai_model_config` VALUES ('TTS_IndexStreamTTS', 'TTS', 'IndexStreamTTS', 'Index-TTS-vLLM Streaming Speech Synthesis', 0, 1, '{\"type\": \"index_stream\", \"api_url\": \"http://127.0.0.1:11996/tts\", \"voice\": \"jay_klee\", \"audio_format\": \"pcm\", \"output_dir\": \"tmp/\"}', NULL, NULL, 19, NULL, NULL, NULL, NULL);

-- Update the Index-TTS-vLLM streaming TTS configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://github.com/Ksuriuri/index-tts-vllm',
`remark` = 'Index-TTS-vLLM streaming TTS configuration:
1. Index-TTS-vLLM is a vLLM inference service based on the Index-TTS project that provides streaming speech synthesis.
2. Multiple natural-sounding voices are supported for a variety of voice interaction scenarios.
3. Deploy the Index-TTS-vLLM service first, then configure the API URL.
4. Supports low-latency, real-time streaming synthesis.
5. Custom voices can be registered in the project assets directory.
Deployment steps:
1. Clone the project: git clone https://github.com/Ksuriuri/index-tts-vllm.git
2. Install dependencies: pip install -r requirements.txt
3. Start the service: python app.py
4. The service runs at http://127.0.0.1:11996 by default.
5. To add other voices, register them in the project assets directory.
6. Supports multiple audio formats, including pcm, wav, and mp3.
For more configuration details, see https://github.com/Ksuriuri/index-tts-vllm/blob/master/README.md
' WHERE `id` = 'TTS_IndexStreamTTS';

-- Add Index-TTS-vLLM streaming TTS voices
delete from `ai_tts_voice` where tts_model_id = 'TTS_IndexStreamTTS';
-- Default voice
INSERT INTO `ai_tts_voice` VALUES ('TTS_IndexStreamTTS_0001', 'TTS_IndexStreamTTS', 'Jay Klee', 'jay_klee', 'Mandarin and English', NULL, NULL, NULL, NULL, 1, NULL, NULL, NULL, NULL);
