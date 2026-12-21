-- Add the Alibaba Cloud Model Studio Paraformer real-time speech recognition service configuration
delete from `ai_model_provider` where id = 'SYSTEM_ASR_AliyunBLStream';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_ASR_AliyunBLStream', 'ASR', 'aliyunbl_stream', 'Alibaba Cloud Model Studio Paraformer Real-Time Speech Recognition', '[{"key":"api_key","label":"API key","type":"password"},{"key":"model","label":"Model name","type":"string"},{"key":"format","label":"Audio format","type":"string"},{"key":"sample_rate","label":"Sample rate","type":"number"},{"key":"output_dir","label":"Output directory","type":"string"}]', 18, 1, NOW(), 1, NOW());

delete from `ai_model_config` where id = 'ASR_AliyunBLStream';
INSERT INTO `ai_model_config` VALUES ('ASR_AliyunBLStream', 'ASR', 'AliyunBLStream', 'Alibaba Cloud Model Studio Paraformer Real-Time Speech Recognition', 0, 1, '{"type": "aliyunbl_stream", "api_key": "", "model": "paraformer-realtime-v2", "format": "pcm", "sample_rate": 16000, "disfluency_removal_enabled": false, "semantic_punctuation_enabled": false, "max_sentence_silence": 200, "multi_threshold_mode_enabled": false, "punctuation_prediction_enabled": true, "inverse_text_normalization_enabled": true, "output_dir": "tmp/"}', 'https://help.aliyun.com/zh/model-studio/websocket-for-paraformer-real-time-service', 'Supports multiple languages, hotword customization, semantic sentence segmentation, and other advanced features', 21, NULL, NULL, NULL, NULL);

-- Update the Alibaba Cloud Model Studio Paraformer model configuration documentation
UPDATE `ai_model_config` SET
`doc_link` = 'https://help.aliyun.com/zh/model-studio/websocket-for-paraformer-real-time-service',
`remark` = 'Alibaba Cloud Model Studio Paraformer real-time speech recognition configuration:
1. Sign in to Alibaba Cloud Model Studio: https://bailian.console.aliyun.com/
2. Create an API key: https://bailian.console.aliyun.com/#/api-key
3. Supported models: paraformer-realtime-v2 (recommended), paraformer-realtime-8k-v2, paraformer-realtime-v1, and paraformer-realtime-8k-v1.
4. Features:
   - Multiple languages (including Chinese and dialects, English, Japanese, Korean, German, French, and Russian).
   - Hotword customization (vocabulary_id parameter); see https://help.aliyun.com/zh/model-studio/custom-hot-words?
   - Semantic and VAD sentence segmentation (semantic_punctuation_enabled parameter).
   - Automatic punctuation, ITN, filler-word filtering, and more.
5. Parameter details:
   - model: Model name; paraformer-realtime-v2 is recommended.
   - sample_rate: Sample rate (Hz); v2 supports arbitrary rates, v1 supports only 16000, and 8k versions support only 8000.
   - semantic_punctuation_enabled: false enables low-latency VAD segmentation; true enables more accurate semantic segmentation.
   - max_sentence_silence: VAD segmentation silence threshold (200-6000 ms).
' WHERE `id` = 'ASR_AliyunBLStream';


-- Update the Doubao streaming ASR provider and add configuration fields
delete from `ai_model_provider` where id = 'SYSTEM_ASR_DoubaoStreamASR';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_ASR_DoubaoStreamASR', 'ASR', 'doubao_stream', 'Volcengine Streaming Speech Recognition', '[{"key":"appid","label":"Application ID","type":"string"},{"key":"access_token","label":"Access token","type":"string"},{"key":"cluster","label":"Cluster","type":"string"},{"key":"boosting_table_name","label":"Hotword file name","type":"string"},{"key":"correct_table_name","label":"Replacement word file name","type":"string"},{"key":"output_dir","label":"Output directory","type":"string"},{"key":"end_window_size","label":"Silence detection duration (ms)","type":"number"},{"key":"enable_multilingual","label":"Enable multilingual recognition mode","type":"boolean"},{"key":"language","label":"Language code","type":"string"}]', 3, 1, NOW(), 1, NOW());
UPDATE `ai_model_config` SET 
`remark` = 'Doubao ASR configuration:
1. Standard Doubao ASR is charged per request, while streaming Doubao ASR is charged by usage time.
2. Per-request billing is generally cheaper, but streaming Doubao ASR uses large-model technology and provides better results.
3. Create an application in the Volcengine console and obtain the appid and access_token.
4. Chinese speech recognition is supported.
5. An internet connection is required.
6. Output files are saved in the tmp/ directory.
Application steps:
1. Visit https://console.volcengine.com/speech/app
2. Create a new application.
3. Obtain the appid and access_token.
4. Enter these values in the configuration file.
To configure hotwords, see https://www.volcengine.com/docs/6561/155738
To enable multilingual recognition, leave language empty. The model then supports Chinese, English, Shanghainese, Minnan, Sichuan, Shaanxi, and Cantonese. For other languages, see https://www.volcengine.com/docs/6561/1354869
' WHERE `id` = 'ASR_DoubaoStreamASR';

-- Update the Doubao streaming ASR model configuration and add the enable_multilingual default value
UPDATE `ai_model_config` SET
`config_json` = JSON_SET(
    `config_json`, 
    '$.enable_multilingual', false,
    '$.language', 'zh-CN'
)
WHERE `id` = 'ASR_DoubaoStreamASR' 
AND JSON_EXTRACT(`config_json`, '$.enable_multilingual') IS NULL 
AND JSON_EXTRACT(`config_json`, '$.language') IS NULL;


-- Update the HuoshanDoubleStreamTTS provider configuration and add multi-emotion voice parameters
UPDATE `ai_model_provider`
SET `fields` = '[{"key": "ws_url", "type": "string", "label": "WebSocket URL"}, {"key": "appid", "type": "string", "label": "Application ID"}, {"key": "access_token", "type": "string", "label": "Access token"}, {"key": "resource_id", "type": "string", "label": "Resource ID"}, {"key": "speaker", "type": "string", "label": "Default voice"}, {"key": "enable_ws_reuse", "type": "boolean", "label": "Enable connection reuse", "default": true}, {"key": "speech_rate", "type": "number", "label": "Speech rate (-50~100)"}, {"key": "loudness_rate", "type": "number", "label": "Volume (-50~100)"}, {"key": "pitch", "type": "number", "label": "Pitch (-12~12)"}, {"key": "emotion_scale", "type": "number", "label": "Emotion intensity (1-5)"}, {"key": "emotion", "type": "string", "label": "Emotion type"}]'
WHERE `id` = 'SYSTEM_TTS_HSDSTTS';

-- Update default values
UPDATE `ai_model_config` SET
`config_json` = JSON_SET(
    `config_json`,
    '$.emotion', 'neutral',
    '$.emotion_scale', 4
)
WHERE `id` = 'TTS_HuoshanDoubleStreamTTS'
AND JSON_EXTRACT(`config_json`, '$.emotion') IS NULL 
AND JSON_EXTRACT(`config_json`, '$.emotion_scale') IS NULL;

-- Add documentation links and notes
UPDATE `ai_model_config` SET 
`doc_link` = 'https://console.volcengine.com/speech/service/10007',
`remark` = 'Volcengine speech synthesis service configuration:
1. Visit https://www.volcengine.com/ to register and activate a Volcengine account.
2. Visit https://console.volcengine.com/speech/service/10007 to activate the speech synthesis model and purchase a voice.
3. Obtain appid and access_token at the bottom of the page.
5. The resource ID is fixed: volc.service_type.10029 (large-model speech synthesis and mixing).
6. Connection reuse: Enable WebSocket connection reuse; defaults to true to reduce connection overhead. Note: idle connections count toward concurrency limits while the device is listening.
7. Speech rate: -50~100; optional, defaults to 0.
8. Volume: -50~100; optional, defaults to 0.
9. Pitch: -12~12; optional, defaults to 0.
10. Multi-emotion parameters (emotion settings are supported by some voices only):
   Voice list: https://www.volcengine.com/docs/6561/1257544
    - emotion_scale: Emotion intensity; values 1~5, default 4.
    - emotion: Emotion type; possible values: neutral, happy, sad, angry, fearful, disgusted, surprised.
' WHERE `id` = 'TTS_HuoshanDoubleStreamTTS';
