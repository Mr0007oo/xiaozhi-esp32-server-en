-- Remove the provider configuration with provider_code linkerai
DELETE FROM `ai_model_provider` WHERE `provider_code` = 'linkerai';

-- Remove the model configuration with model_code LinkeraiTTS
DELETE FROM `ai_model_config` WHERE `model_code` = 'LinkeraiTTS';

-- Remove the TTS voice records associated with LinkeraiTTS
DELETE FROM `ai_tts_voice` WHERE `tts_model_id` = 'TTS_LinkeraiTTS';
