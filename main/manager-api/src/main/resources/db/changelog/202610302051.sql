-- PaddleSpeechTTS: Restrict the console protocol to websocket only (matching the xiaozhi-server implementation)

UPDATE `ai_model_provider`
SET `fields` = JSON_ARRAY(
    JSON_OBJECT('key', 'protocol', 'label', 'Protocol type', 'type', 'string', 'options', JSON_ARRAY('websocket')),
    JSON_OBJECT('key', 'url', 'label', 'Service URL', 'type', 'string'),
    JSON_OBJECT('key', 'spk_id', 'label', 'Voice', 'type', 'int'),
    JSON_OBJECT('key', 'sample_rate', 'label', 'Sample rate', 'type', 'float'),
    JSON_OBJECT('key', 'speed', 'label', 'Speech rate', 'type', 'float'),
    JSON_OBJECT('key', 'volume', 'label', 'Volume', 'type', 'float'),
    JSON_OBJECT('key', 'save_path', 'label', 'Save path', 'type', 'string')
)
WHERE `id` = 'SYSTEM_TTS_PaddleSpeechTTS';

UPDATE `ai_model_config`
SET `remark` = 'PaddleSpeechTTS configuration:
1. PaddleSpeech is an open-source speech synthesis tool from Baidu PaddlePaddle, supporting local offline deployment and model training. PaddlePaddle framework: https://www.paddlepaddle.org.cn/
2. Only the WebSocket protocol is currently supported for streaming (see deployment documentation: https://github.com/Mr0007oo/xiaozhi-esp32-server-en/blob/main/docs/paddlespeech-deploy.md).
3. Deploy the paddlespeech service locally before use. By default, it runs at ws://127.0.0.1:8092/paddlespeech/tts/streaming.
4. Supports custom speakers, speech rate, volume, and sample rate.
'
WHERE `id` = 'TTS_PaddleSpeechTTS';
