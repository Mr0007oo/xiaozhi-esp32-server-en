-- VLLM model configuration
delete from `ai_model_config` where id = 'VLLM_QwenVLVLLM';
INSERT INTO `ai_model_config` VALUES ('VLLM_QwenVLVLLM', 'VLLM', 'QwenVLVLLM', 'Qwen Vision Model', 0, 1, '{\"type\": \"openai\", \"model_name\": \"qwen2.5-vl-3b-instruct\", \"base_url\": \"https://dashscope.aliyuncs.com/compatible-mode/v1\", \"api_key\": \"your api_key\"}', NULL, NULL, 2, NULL, NULL, NULL, NULL);

-- Update documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://bailian.console.aliyun.com/?tab=api#/api/?type=model&url=https%3A%2F%2Fhelp.aliyun.com%2Fdocument_detail%2F2845564.html&renderType=iframe',
`remark` = 'Qwen vision model configuration:
1. Visit https://bailian.console.aliyun.com/?tab=model#/api-key
2. Register and obtain an API key
3. Enter it in the configuration file' WHERE `id` = 'VLLM_QwenVLVLLM';

-- Remove parameters; these two parameters have been moved to the Python configuration file
delete from `sys_params` where id  in (113,114);
