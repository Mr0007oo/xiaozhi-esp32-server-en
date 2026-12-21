-- Update the HuoshanDoubleStreamTTS provider configuration, replacing separate parameters with JSON dictionary configuration
-- Combine speech_rate, loudness_rate, pitch, emotion, emotion_scale, and other parameters into the audio_params, additions, and mix_speaker JSON dictionaries

UPDATE `ai_model_provider`
SET `fields` = '[
  {"key": "ws_url", "type": "string", "label": "WebSocket URL"},
  {"key": "appid", "type": "string", "label": "Application ID"},
  {"key": "access_token", "type": "string", "label": "Access token"},
  {"key": "resource_id", "type": "string", "label": "Resource ID"},
  {"key": "speaker", "type": "string", "label": "Default voice"},
  {"key": "enable_ws_reuse", "type": "boolean", "label": "Enable connection reuse", "default": true},
  {"key": "audio_params", "type": "dict", "label": "Audio output configuration"},
  {"key": "additions", "type": "dict", "label": "Advanced text processing configuration"},
  {"key": "mix_speaker", "type": "dict", "label": "Mixing control configuration"}
]'
WHERE `id` = 'SYSTEM_TTS_HSDSTTS';

-- Update existing configurations and migrate the old separate parameters to the new JSON dictionary structure
UPDATE `ai_model_config`
SET `config_json` = JSON_SET(
    `config_json`,
    '$.audio_params', JSON_OBJECT(
        'speech_rate', CAST(COALESCE(NULLIF(JSON_UNQUOTE(JSON_EXTRACT(`config_json`, '$.speech_rate')), ''), '0') AS SIGNED),
        'loudness_rate', CAST(COALESCE(NULLIF(JSON_UNQUOTE(JSON_EXTRACT(`config_json`, '$.loudness_rate')), ''), '0') AS SIGNED)
    ),
    '$.additions', JSON_OBJECT(
        'aigc_metadata', JSON_OBJECT(),
        'cache_config', JSON_OBJECT(),
        'post_process', JSON_OBJECT(
            'pitch', CAST(COALESCE(NULLIF(JSON_UNQUOTE(JSON_EXTRACT(`config_json`, '$.pitch')), ''), '0') AS SIGNED)
        )
    ),
    '$.mix_speaker', JSON_OBJECT()
)
WHERE `id` = 'TTS_HuoshanDoubleStreamTTS';

-- Remove the old separate parameter fields
UPDATE `ai_model_config`
SET `config_json` = JSON_REMOVE(
    `config_json`,
    '$.speech_rate',
    '$.loudness_rate',
    '$.pitch',
    '$.emotion',
    '$.emotion_scale'
)
WHERE `id` = 'TTS_HuoshanDoubleStreamTTS';

-- Update documentation links and remarks
UPDATE `ai_model_config` SET
`doc_link` = 'https://www.volcengine.com/docs/6561/1329505',
`remark` = 'Volcengine bidirectional streaming TTS configuration:
1. Visit https://www.volcengine.com/ to register and activate a Volcengine account.
2. Visit https://console.volcengine.com/speech/service/10007 to activate the speech synthesis model and purchase a voice.
3. Obtain appid and access_token at the bottom of the page.
4. The resource ID is fixed: volc.service_type.10029 (large-model speech synthesis and mixing).
5. Connection reuse: Enable WebSocket connection reuse; defaults to true to reduce connection overhead. Note: idle connections count toward concurrency limits while the device is listening.

Detailed parameter documentation: https://www.volcengine.com/docs/6561/1329505
[audio_params] Audio output configuration - users may add any audio parameters supported by Volcengine.
  - speech_rate: Speech rate (-50~100), default 0
  - loudness_rate: Volume (-50~100), default 0
  - emotion: Emotion type (supported by some voices only); possible values: neutral, happy, sad, angry, fearful, disgusted, surprised
  - emotion_scale: Emotion intensity (1~5), default 4
  Example: {"speech_rate": 10, "loudness_rate": 5, "emotion": "happy", "emotion_scale": 4}

[additions] Advanced text processing configuration - users may add any advanced parameters supported by Volcengine.
  - post_process.pitch: Pitch (-12~12), default 0
  - aigc_metadata: AIGC metadata configuration
  - cache_config: Cache configuration
  Example: {"post_process": {"pitch": 2}, "aigc_metadata": {}, "cache_config": {}}

[mix_speaker] Mixing control configuration - mixes multiple voices (TTS 1.0 only)
  Example:
    {"speakers": [
      {"source_speaker": "zh_male_bvlazysheep","mix_factor": 0.3}, 
      {"source_speaker": "BV120_streaming","mix_factor": 0.3}, 
      {"source_speaker": "zh_male_ahu_conversation_wvae_bigtts","mix_factor": 0.4}
    ]}

Notes:
- Multi-emotion voice parameters (emotion, emotion_scale) are supported by some voices only.
- Related voice list: https://www.volcengine.com/docs/6561/1257544
- Users may add more parameters based on the Volcengine API documentation.
- Mixing is mainly intended for voices in Doubao Speech Synthesis Model 1.0; set req_params.speaker to custom_mix_bigtts when using it.
'
WHERE `id` = 'TTS_HuoshanDoubleStreamTTS';
