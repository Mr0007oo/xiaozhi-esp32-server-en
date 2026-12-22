-- Add the English and Hindi Edge TTS voices verified against the deployed edge-tts package.
-- Preserve the existing Edge TTS voice records; only replace these IDs when this migration is re-applied manually.
DELETE FROM `ai_tts_voice` WHERE `id` IN ('TTS_EdgeTTS0101', 'TTS_EdgeTTS0102', 'TTS_EdgeTTS0103', 'TTS_EdgeTTS0104', 'TTS_EdgeTTS0105', 'TTS_EdgeTTS0106', 'TTS_EdgeTTS0107', 'TTS_EdgeTTS0108', 'TTS_EdgeTTS0109', 'TTS_EdgeTTS0110', 'TTS_EdgeTTS0111', 'TTS_EdgeTTS0112', 'TTS_EdgeTTS0113', 'TTS_EdgeTTS0114', 'TTS_EdgeTTS0115', 'TTS_EdgeTTS0116', 'TTS_EdgeTTS0117', 'TTS_EdgeTTS0118', 'TTS_EdgeTTS0119', 'TTS_EdgeTTS0120', 'TTS_EdgeTTS0121', 'TTS_EdgeTTS0122', 'TTS_EdgeTTS0123', 'TTS_EdgeTTS0124');

INSERT INTO `ai_tts_voice`
(`id`, `tts_model_id`, `name`, `tts_voice`, `languages`, `voice_demo`, `remark`, `sort`, `creator`, `create_date`, `updater`, `update_date`)
VALUES
('TTS_EdgeTTS0101', 'TTS_EdgeTTS', 'Edge TTS - English (UK) - Hollie', 'en-GB-HollieNeural', 'English (UK)', 'General', 'Friendly, Positive', 20, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0102', 'TTS_EdgeTTS', 'Edge TTS - English (UK) - Oliver', 'en-GB-OliverNeural', 'English (UK)', 'General', 'Friendly, Positive', 21, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0103', 'TTS_EdgeTTS', 'Edge TTS - English (India) - Neerja Expressive', 'en-IN-NeerjaExpressiveNeural', 'English (India)', 'General', 'Friendly, Positive', 22, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0104', 'TTS_EdgeTTS', 'Edge TTS - English (India) - Neerja', 'en-IN-NeerjaNeural', 'English (India)', 'General', 'Friendly, Positive', 23, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0105', 'TTS_EdgeTTS', 'Edge TTS - English (India) - Prabhat', 'en-IN-PrabhatNeural', 'English (India)', 'General', 'Friendly, Positive', 24, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0106', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Ana', 'en-US-AnaNeural', 'English (US)', 'Cartoon, Conversation', 'Cute', 25, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0107', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Andrew Multilingual', 'en-US-AndrewMultilingualNeural', 'English (US, multilingual)', 'Conversation, Copilot', 'Warm, Confident, Authentic, Honest', 26, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0108', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Andrew', 'en-US-AndrewNeural', 'English (US)', 'Conversation, Copilot', 'Warm, Confident, Authentic, Honest', 27, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0109', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Aria', 'en-US-AriaNeural', 'English (US)', 'News, Novel', 'Positive, Confident', 28, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0110', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Ava Multilingual', 'en-US-AvaMultilingualNeural', 'English (US, multilingual)', 'Conversation, Copilot', 'Expressive, Caring, Pleasant, Friendly', 29, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0111', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Ava', 'en-US-AvaNeural', 'English (US)', 'Conversation, Copilot', 'Expressive, Caring, Pleasant, Friendly', 30, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0112', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Brian Multilingual', 'en-US-BrianMultilingualNeural', 'English (US, multilingual)', 'Conversation, Copilot', 'Approachable, Casual, Sincere', 31, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0113', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Brian', 'en-US-BrianNeural', 'English (US)', 'Conversation, Copilot', 'Approachable, Casual, Sincere', 32, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0114', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Christopher', 'en-US-ChristopherNeural', 'English (US)', 'News, Novel', 'Reliable, Authority', 33, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0115', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Emma Multilingual', 'en-US-EmmaMultilingualNeural', 'English (US, multilingual)', 'Conversation, Copilot', 'Cheerful, Clear, Conversational', 34, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0116', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Emma', 'en-US-EmmaNeural', 'English (US)', 'Conversation, Copilot', 'Cheerful, Clear, Conversational', 35, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0117', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Eric', 'en-US-EricNeural', 'English (US)', 'News, Novel', 'Rational', 36, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0118', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Guy', 'en-US-GuyNeural', 'English (US)', 'News, Novel', 'Passion', 37, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0119', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Jenny', 'en-US-JennyNeural', 'English (US)', 'General', 'Friendly, Considerate, Comfort', 38, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0120', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Michelle', 'en-US-MichelleNeural', 'English (US)', 'News, Novel', 'Friendly, Pleasant', 39, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0121', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Roger', 'en-US-RogerNeural', 'English (US)', 'News, Novel', 'Lively', 40, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0122', 'TTS_EdgeTTS', 'Edge TTS - English (US) - Steffan', 'en-US-SteffanNeural', 'English (US)', 'News, Novel', 'Rational', 41, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0123', 'TTS_EdgeTTS', 'Edge TTS - Hindi (India) - Madhur', 'hi-IN-MadhurNeural', 'Hindi (India)', 'General', 'Friendly, Positive', 42, NULL, NOW(), NULL, NULL),
('TTS_EdgeTTS0124', 'TTS_EdgeTTS', 'Edge TTS - Hindi (India) - Swara', 'hi-IN-SwaraNeural', 'Hindi (India)', 'General', 'Friendly, Positive', 43, NULL, NOW(), NULL, NULL);
