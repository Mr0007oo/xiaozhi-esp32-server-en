delete from `ai_model_config` where id = 'LLM_XunfeiSparkLLM';
INSERT INTO `ai_model_config` VALUES ('LLM_XunfeiSparkLLM', 'LLM', 'Xunfei Spark', 'Xunfei Spark', 0, 1, '{"type": "openai", "model_name": "generalv3.5", "base_url": "https://spark-api-open.xf-yun.com/v1", "api_password": "your api_password", "temperature": 0.5, "max_tokens": 2048, "top_p": 1.0, "frequency_penalty": 0.0}', 'https://www.xfyun.cn/doc/spark/HTTP%E8%B0%83%E7%94%A8%E6%96%87%E6%A1%A3.html', 'Xunfei Spark supports multi-turn conversations, text generation, and more.', 14, NULL, NULL, NULL, NULL);

-- Update the Xunfei Spark model configuration documentation
UPDATE `ai_model_config` SET
`doc_link` = 'https://www.xfyun.cn/doc/spark/HTTP%E8%B0%83%E7%94%A8%E6%96%87%E6%A1%A3.html',
`remark` = 'Xunfei Spark model configuration:
1. Sign in to the Xunfei Open Platform at https://www.xfyun.cn/. Each model has its own api_password; check the password for the selected model when changing models.
2. Create a Spark model application to obtain an API password.
3. Parameters:
   - api_password: API password obtained after creating an application on the Xunfei Open Platform.
   - model_name: Model name; supports versions such as generalv3.5 and generalv3.
   - base_url: API URL; defaults to https://spark-api-open.xf-yun.com/v1
   - temperature: Controls generation randomness; range 0–1, default 0.5.
   - max_tokens: Maximum output tokens; default 2048.
   - top_p: Nucleus sampling parameter controlling vocabulary diversity; default 1.0.
   - frequency_penalty: Reduces repeated content; default 0.0.
4. Each model has its own api_password; check the password for the selected model when changing models.
' WHERE `id` = 'LLM_XunfeiSparkLLM';