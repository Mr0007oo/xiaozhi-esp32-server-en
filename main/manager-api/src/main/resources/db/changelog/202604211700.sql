-- Fix the duplicate provider_code for Doubao Speech Synthesis Model 2.0 and add ASR 2.0 support

-- ==================== Doubao Speech Synthesis Model 2.0 ====================
-- Remove the TTS 2.0 provider (a separate provider is no longer needed)
delete from `ai_model_provider` where id = 'SYSTEM_TTS_HSDSTTS_V2';

-- ==================== Doubao Speech Recognition (Streaming) ====================
-- Update the existing Doubao streaming speech recognition provider: remove the cluster field and add the resource_id field
UPDATE `ai_model_provider` SET `fields` = '[{"key":"appid","type":"string","label":"Application ID"},{"key":"access_token","type":"string","label":"Access token"},{"key":"boosting_table_name","type":"string","label":"Hotword file name"},{"key":"correct_table_name","type":"string","label":"Replacement word file name"},{"key":"output_dir","type":"string","label":"Output directory"},{"key":"end_window_size","type":"number","label":"Silence detection duration (ms)"},{"key":"enable_multilingual","type":"boolean","label":"Enable multilingual recognition mode"},{"key":"language","type":"string","label":"Language code"},{"key":"resource_id","type":"string","label":"Resource ID"}]' WHERE `id` = 'SYSTEM_ASR_DoubaoStreamASR';

-- Update the existing Doubao streaming speech recognition configuration: remove the cluster field and add a default resource_id
UPDATE `ai_model_config` SET `config_json` = JSON_REMOVE(JSON_SET(`config_json`, '$.resource_id', 'volc.bigasr.sauc.duration'), '$.cluster') WHERE `id` = 'ASR_DoubaoStreamASR';

-- ==================== Doubao Speech Recognition Model 2.0 ====================

-- Insert the Doubao Speech Recognition Model 2.0 configuration
delete from `ai_model_config` where id = 'ASR_DoubaoStreamASRV2';
INSERT INTO `ai_model_config` VALUES ('ASR_DoubaoStreamASRV2', 'ASR', 'DoubaoStreamASRV2', 'Doubao Speech Recognition Model 2.0', 0, 1, '{
  "type": "doubao_stream",
  "appid": "",
  "access_token": "",
  "resource_id": "volc.seedasr.sauc.duration",
  "end_window_size": 200,
  "enable_multilingual": false,
  "language": "zh-CN",
  "output_dir": "tmp/"
}', NULL, NULL, 6, NULL, NULL, NULL, NULL);

-- Doubao Speech Recognition Model 2.0 configuration documentation
UPDATE `ai_model_config` SET
`doc_link` = 'https://www.volcengine.com/docs/6561/109979',
`remark` = 'Doubao Speech Recognition Model 2.0 configuration (based on Volcengine seed-asr):
1. Visit https://www.volcengine.com/ to register and activate a Volcengine account.
2. Visit https://console.volcengine.com/speech/service/10038 to activate the Doubao streaming speech recognition Model 2.0.
3. Obtain appid and access_token at the bottom of the page.
4. There are two resource IDs: hourly (volc.seedasr.sauc.duration) and concurrent (volc.seedasr.sauc.concurrent).
   - Hourly: fixed to volc.seedasr.sauc.duration (Doubao Speech Recognition Model 2.0).
   - Concurrent: fixed to volc.seedasr.sauc.concurrent (Doubao Speech Recognition Model 2.0).

Detailed parameter documentation: https://www.volcengine.com/docs/6561/109979

Notes:
- Doubao Speech Recognition Model 2.0 uses the volc.seedasr.sauc.duration resource ID, which differs from streaming Doubao Speech Recognition (volc.bigasr.sauc.duration).
- Model 2.0 speech recognition is less expensive; the concurrent resource ID is recommended for high-concurrency scenarios.
' WHERE `id` = 'ASR_DoubaoStreamASRV2';
