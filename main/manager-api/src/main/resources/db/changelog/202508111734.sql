-- Update the HuoshanDoubleStreamTTS provider to add speech rate, pitch, and other settings
UPDATE `ai_model_provider`
SET fields = '[{"key": "ws_url", "type": "string", "label": "WebSocket URL"}, {"key": "appid", "type": "string", "label": "Application ID"}, {"key": "access_token", "type": "string", "label": "Access token"}, {"key": "resource_id", "type": "string", "label": "Resource ID"}, {"key": "speaker", "type": "string", "label": "Default voice"}, {"key": "speech_rate", "type": "number", "label": "Speech rate (-50~100)"}, {"key": "loudness_rate", "type": "number", "label": "Volume (-50~100)"}, {"key": "pitch", "type": "number", "label": "Pitch (-12~12)"}]'
WHERE id = 'SYSTEM_TTS_HSDSTTS';

UPDATE `ai_model_config` SET 
`doc_link` = 'https://console.volcengine.com/speech/service/10007',
`remark` = 'Volcengine speech synthesis configuration:
1. Visit https://www.volcengine.com/ to register and activate a Volcengine account.
2. Visit https://console.volcengine.com/speech/service/10007 to activate the speech synthesis model and purchase a voice.
3. Obtain appid and access_token at the bottom of the page.
5. The resource ID is fixed: volc.service_type.10029 (large-model speech synthesis and mixing).
6. Speech rate: -50 to 100; optional, defaults to 0.
7. Volume: -50 to 100; optional, defaults to 0.
8. Pitch: -12 to 12; optional, defaults to 0.
9. Enter these values in the configuration file.' WHERE `id` = 'TTS_HuoshanDoubleStreamTTS';