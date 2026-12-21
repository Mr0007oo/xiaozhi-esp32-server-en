-- Add the Alibaba Cloud Model Studio streaming TTS provider
delete from `ai_model_provider` where id = 'SYSTEM_TTS_AliBLStreamTTS';
INSERT INTO `ai_model_provider` (`id`, `model_type`, `provider_code`, `name`, `fields`, `sort`, `creator`, `create_date`, `updater`, `update_date`) VALUES
('SYSTEM_TTS_AliBLStreamTTS', 'TTS', 'alibl_stream', 'Alibaba Cloud Model Studio Streaming Speech Synthesis', '[{"key":"api_key","label":"API key","type":"string"},{"key":"output_dir","label":"Output directory","type":"string"},{"key":"model","label":"Model","type":"string"},{"key":"voice","label":"Voice","type":"string"},{"key":"format","label":"Audio format","type":"string"},{"key":"sample_rate","label":"Sample rate","type":"number"},{"key": "volume", "type": "number", "label": "Volume"},{"key": "rate", "type": "number", "label": "Speech rate"},{"key": "pitch", "type": "number", "label": "Pitch"}]', 19, 1, NOW(), 1, NOW());

-- Add the Alibaba Cloud Model Studio streaming TTS model configuration
delete from `ai_model_config` where id = 'TTS_AliBLStreamTTS';
INSERT INTO `ai_model_config` VALUES ('TTS_AliBLStreamTTS', 'TTS', 'AliBLStreamTTS', 'Alibaba Cloud Model Studio Streaming Speech Synthesis', 0, 1, '{\"type\": \"alibl_stream\", \"appkey\": \"\", \"output_dir\": \"tmp/\", \"model\": \"cosyvoice-v2\", \"voice\": \"longcheng_v2\", \"format\": \"pcm\", \"sample_rate\": 24000, \"volume\": 50, \"rate\": 1, \"pitch\": 1}', NULL, NULL, 22, NULL, NULL, NULL, NULL);

-- Update the Alibaba Cloud Model Studio streaming TTS configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://bailian.console.aliyun.com/?apiKey=1#/api-key',
`remark` = 'Alibaba Cloud Model Studio streaming TTS:
1. Visit https://bailian.console.aliyun.com/?apiKey=1#/api-key to create a project and obtain the appkey.
2. Supports low-latency, real-time streaming synthesis.
3. Supports multiple voice options and audio parameter adjustments.
4. Supports CosyVoice-V3 large-model voices at an affordable price (0.4 yuan per 10,000 characters).
5. Volume, speech rate, and pitch can be adjusted in real time.
6. To use the CosyVoice-V3 model and certain restricted voices, contact Alibaba Cloud Model Studio customer support to apply.
' WHERE `id` = 'TTS_AliBLStreamTTS';

-- Add Alibaba Cloud Model Studio streaming TTS voices
delete from `ai_tts_voice` where tts_model_id = 'TTS_AliBLStreamTTS';

-- Voice assistants
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0001', 'TTS_AliBLStreamTTS', 'Long Xiaochun - Sophisticated, Positive Female Voice', 'longxiaochun_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 1, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0002', 'TTS_AliBLStreamTTS', 'Long Xiaoxia - Steady, Authoritative Female Voice', 'longxiaoxia_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 2, NULL, NULL, NULL, NULL);

-- Livestream sales
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0003', 'TTS_AliBLStreamTTS', 'Long Anran - Lively, Textured Female Voice', 'longanran', 'Mandarin and English', NULL, NULL, NULL, NULL, 3, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0004', 'TTS_AliBLStreamTTS', 'Long Anxuan - Classic Livestream Female Voice', 'longanxuan', 'Mandarin and English', NULL, NULL, NULL, NULL, 4, NULL, NULL, NULL, NULL);

-- Social companionship
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0005', 'TTS_AliBLStreamTTS', 'Long Han - Warm, Devoted Male Voice', 'longhan_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 5, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0006', 'TTS_AliBLStreamTTS', 'Long Yan - Warm, Gentle Female Voice', 'longyan_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 6, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0007', 'TTS_AliBLStreamTTS', 'Long Feifei - Sweet, Expressive Female Voice', 'longfeifei_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 7, NULL, NULL, NULL, NULL);

-- Dialects
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0008', 'TTS_AliBLStreamTTS', 'Long Laotie - Straightforward Northeastern Male Voice', 'longlaotie_v2', 'Northeastern Mandarin and English', NULL, NULL, NULL, NULL, 8, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0009', 'TTS_AliBLStreamTTS', 'Long Jiayi - Sophisticated Cantonese Female Voice', 'longjiayi_v2', 'Cantonese and English', NULL, NULL, NULL, NULL, 9, NULL, NULL, NULL, NULL);

-- Children's voices
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0010', 'TTS_AliBLStreamTTS', 'Long Jielidou - Sunny, Mischievous Male Voice', 'longjielidou_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 10, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0011', 'TTS_AliBLStreamTTS', 'Long Ling - Youthful, Deadpan Female Voice', 'longling_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 11, NULL, NULL, NULL, NULL);

-- Poetry recitation
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0012', 'TTS_AliBLStreamTTS', 'Li Bai - Classical Poet Voice', 'libai_v2', 'Mandarin and English', NULL, NULL, NULL, NULL, 12, NULL, NULL, NULL, NULL);

-- International marketing
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0013', 'TTS_AliBLStreamTTS', 'Loong Eva - Sophisticated British English Female Voice', 'loongeva_v2', 'British English', NULL, NULL, NULL, NULL, 13, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0014', 'TTS_AliBLStreamTTS', 'Loong Brian - Steady British English Male Voice', 'loongbrian_v2', 'British English', NULL, NULL, NULL, NULL, 14, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0015', 'TTS_AliBLStreamTTS', 'Loong Kyong - Korean Female Voice', 'loongkyong_v2', 'Korean', NULL, NULL, NULL, NULL, 15, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0016', 'TTS_AliBLStreamTTS', 'Loong Tomoka - Japanese Female Voice', 'loongtomoka_v2', 'Japanese', NULL, NULL, NULL, NULL, 16, NULL, NULL, NULL, NULL);
INSERT INTO `ai_tts_voice` VALUES ('TTS_AliBLStreamTTS_0017', 'TTS_AliBLStreamTTS', 'Loong Tomoya - Japanese Male Voice', 'loongtomoya_v2', 'Japanese', NULL, NULL, NULL, NULL, 17, NULL, NULL, NULL, NULL);