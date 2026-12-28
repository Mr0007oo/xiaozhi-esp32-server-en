-- Deepgram Flux multilingual streaming ASR and streaming TTS.
-- API credentials are referenced through a mounted secret file or environment variable;
-- never persist the credential itself in ai_model_config.

INSERT INTO ai_model_provider
    (id, model_type, provider_code, name, fields, sort, creator, create_date, updater, update_date)
VALUES
(
    'SYSTEM_ASR_DeepgramFlux',
    'ASR',
    'deepgram_flux',
    'Deepgram Flux Multilingual Streaming Speech Recognition',
    JSON_ARRAY(
        JSON_OBJECT('key','api_key_file','label','API key file path','type','string','default','/run/secrets/deepgram-api-key'),
        JSON_OBJECT('key','api_key_env','label','API key environment variable','type','string','default','DEEPGRAM_API_KEY'),
        JSON_OBJECT('key','url','label','WebSocket endpoint','type','string','default','wss://api.deepgram.com/v2/listen'),
        JSON_OBJECT('key','model','label','Flux model','type','string','default','flux-general-multi-v1.5'),
        JSON_OBJECT('key','encoding','label','Audio encoding','type','string','default','linear16'),
        JSON_OBJECT('key','sample_rate','label','Sample rate (Hz)','type','number','default',16000),
        JSON_OBJECT('key','auto_language_hints','label','Automatic-mode language hints (comma separated; blank = auto)','type','string','default',''),
        JSON_OBJECT('key','pre_roll_frames','label','Pre-roll frames','type','number','default',10),
        JSON_OBJECT('key','output_dir','label','Temporary output directory','type','string','default','tmp/')
    ),
    30, 1, NOW(), 1, NOW()
)
ON DUPLICATE KEY UPDATE
    provider_code = VALUES(provider_code),
    name = VALUES(name),
    fields = VALUES(fields),
    sort = VALUES(sort),
    updater = VALUES(updater),
    update_date = NOW();

INSERT INTO ai_model_provider
    (id, model_type, provider_code, name, fields, sort, creator, create_date, updater, update_date)
VALUES
(
    'SYSTEM_TTS_DeepgramFlux',
    'TTS',
    'deepgram_flux',
    'Deepgram Flux Streaming Speech Synthesis',
    JSON_ARRAY(
        JSON_OBJECT('key','api_key_file','label','API key file path','type','string','default','/run/secrets/deepgram-api-key'),
        JSON_OBJECT('key','api_key_env','label','API key environment variable','type','string','default','DEEPGRAM_API_KEY'),
        JSON_OBJECT('key','url','label','WebSocket endpoint','type','string','default','wss://api.deepgram.com/v2/speak'),
        JSON_OBJECT('key','model','label','Fallback voice model','type','string','default','flux-sienna-en'),
        JSON_OBJECT('key','default_hindi_voice','label','Default Hindi voice','type','string','default','flux-ajay-hi'),
        JSON_OBJECT('key','default_english_voice','label','Default American English voice','type','string','default','flux-sienna-en'),
        JSON_OBJECT('key','encoding','label','Audio encoding','type','string','default','linear16'),
        JSON_OBJECT('key','sample_rate','label','Sample rate (Hz)','type','number','default',16000),
        JSON_OBJECT('key','speed','label','Speech speed (0.5–1.5)','type','number','default',1.0),
        JSON_OBJECT('key','output_dir','label','Temporary output directory','type','string','default','tmp/')
    ),
    30, 1, NOW(), 1, NOW()
)
ON DUPLICATE KEY UPDATE
    provider_code = VALUES(provider_code),
    name = VALUES(name),
    fields = VALUES(fields),
    sort = VALUES(sort),
    updater = VALUES(updater),
    update_date = NOW();

INSERT INTO ai_model_config
    (id, model_type, model_code, model_name, is_default, is_enabled, config_json,
     doc_link, remark, sort, creator, create_date, updater, update_date)
VALUES
(
    'ASR_DeepgramFlux',
    'ASR',
    'DeepgramFlux',
    'Deepgram Flux Multilingual Streaming ASR',
    0,
    1,
    JSON_OBJECT(
        'type','deepgram_flux',
        'api_key_file','/run/secrets/deepgram-api-key',
        'api_key_env','DEEPGRAM_API_KEY',
        'url','wss://api.deepgram.com/v2/listen',
        'model','flux-general-multi-v1.5',
        'encoding','linear16',
        'sample_rate',16000,
        'auto_language_hints',JSON_ARRAY(),
        'pre_roll_frames',10,
        'output_dir','tmp/'
    ),
    'https://developers.deepgram.com/docs/flux/quickstart',
    'Streaming multilingual recognition. Auto mode uses Flux language detection; manual Hindi/English preference sends a live Configure language_hints update. Keep the API key in /run/secrets/deepgram-api-key or DEEPGRAM_API_KEY, not in this database row.',
    30, 1, NOW(), 1, NOW()
)
ON DUPLICATE KEY UPDATE
    model_name = VALUES(model_name),
    config_json = VALUES(config_json),
    doc_link = VALUES(doc_link),
    remark = VALUES(remark),
    is_enabled = VALUES(is_enabled),
    sort = VALUES(sort),
    updater = VALUES(updater),
    update_date = NOW();

INSERT INTO ai_model_config
    (id, model_type, model_code, model_name, is_default, is_enabled, config_json,
     doc_link, remark, sort, creator, create_date, updater, update_date)
VALUES
(
    'TTS_DeepgramFlux',
    'TTS',
    'DeepgramFlux',
    'Deepgram Flux Streaming TTS',
    0,
    1,
    JSON_OBJECT(
        'type','deepgram_flux',
        'api_key_file','/run/secrets/deepgram-api-key',
        'api_key_env','DEEPGRAM_API_KEY',
        'url','wss://api.deepgram.com/v2/speak',
        'model','flux-sienna-en',
        'default_hindi_voice','flux-ajay-hi',
        'default_english_voice','flux-sienna-en',
        'encoding','linear16',
        'sample_rate',16000,
        'speed',1.0,
        'output_dir','tmp/'
    ),
    'https://developers.deepgram.com/docs/flux-tts/quickstart',
    'Streaming TTS with per-turn voice selection. Hindi: Ajay, Anjali, Shreya. American English: Sienna, Jordan, Jess, Heather, Cole, Hannah, Cliff. Voice changes open a new model socket at the next sentence boundary. Keep the API key in /run/secrets/deepgram-api-key or DEEPGRAM_API_KEY, not in this database row.',
    30, 1, NOW(), 1, NOW()
)
ON DUPLICATE KEY UPDATE
    model_name = VALUES(model_name),
    config_json = VALUES(config_json),
    doc_link = VALUES(doc_link),
    remark = VALUES(remark),
    is_enabled = VALUES(is_enabled),
    sort = VALUES(sort),
    updater = VALUES(updater),
    update_date = NOW();

INSERT INTO ai_tts_voice
    (id, tts_model_id, name, tts_voice, languages, voice_demo, remark, sort,
     creator, create_date, updater, update_date)
VALUES
    ('TTS_DeepgramFlux_0001','TTS_DeepgramFlux','Ajay (Hindi)','flux-ajay-hi','Hindi (India)',NULL,'Hindi voice',1,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0002','TTS_DeepgramFlux','Anjali (Hindi)','flux-anjali-hi','Hindi (India)',NULL,'Hindi voice',2,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0003','TTS_DeepgramFlux','Shreya (Hindi)','flux-shreya-hi','Hindi (India)',NULL,'Hindi voice',3,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0004','TTS_DeepgramFlux','Sienna (US English)','flux-sienna-en','English (US)',NULL,'American English voice',4,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0005','TTS_DeepgramFlux','Jordan (US English)','flux-jordan-en','English (US)',NULL,'American English voice',5,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0006','TTS_DeepgramFlux','Jess (US English)','flux-jess-en','English (US)',NULL,'American English voice',6,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0007','TTS_DeepgramFlux','Heather (US English)','flux-heather-en','English (US)',NULL,'American English voice',7,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0008','TTS_DeepgramFlux','Cole (US English)','flux-cole-en','English (US)',NULL,'American English voice',8,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0009','TTS_DeepgramFlux','Hannah (US English)','flux-hannah-en','English (US)',NULL,'American English voice',9,1,NOW(),1,NOW()),
    ('TTS_DeepgramFlux_0010','TTS_DeepgramFlux','Cliff (US English)','flux-cliff-en','English (US)',NULL,'American English voice',10,1,NOW(),1,NOW())
ON DUPLICATE KEY UPDATE
    tts_model_id = VALUES(tts_model_id),
    name = VALUES(name),
    tts_voice = VALUES(tts_voice),
    languages = VALUES(languages),
    remark = VALUES(remark),
    sort = VALUES(sort),
    updater = VALUES(updater),
    update_date = NOW();
