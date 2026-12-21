-- Update the custom TTS interface request definition
update `ai_model_provider` set `fields` =
'[{"key":"url","label":"Service URL","type":"string"},{"key":"method","label":"Request method","type":"string"},{"key":"params","label":"Request parameters","type":"dict","dict_name":"params"},{"key":"headers","label":"Request headers","type":"dict","dict_name":"headers"},{"key":"format","label":"Audio format","type":"string"},{"key":"output_dir","label":"Output directory","type":"string"}]'
where `id` = 'SYSTEM_TTS_custom';

-- Update custom TTS configuration instructions
UPDATE `ai_model_config` SET
`doc_link` = NULL,
`remark` = 'Custom TTS configuration:
1. A custom TTS API service with configurable request parameters can connect to many TTS services.
2. Example using a locally deployed KokoroTTS service:
3. Run with CPU only: docker run -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
4. Run with GPU only: docker run --gpus all -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-gpu:latest
Configuration:
1. Configure request parameters in params using JSON format.
   Example for KokoroTTS: { "input": "{prompt_text}", "speed": 1, "voice": "zm_yunxi", "stream": true, "download_format": "mp3", "response_format": "mp3", "return_download_link": true }
2. Configure request headers in headers.
3. Set the returned audio format.' WHERE `id` = 'TTS_CustomTTS';