-- Add an api_key placeholder to the Ollama LLM configuration for use with an authentication gateway or Ollama Cloud
UPDATE `ai_model_config`
SET `config_json` = JSON_SET(`config_json`, '$.api_key', 'ollama')
WHERE `id` = 'LLM_OllamaLLM' AND JSON_EXTRACT(`config_json`, '$.api_key') IS NULL;

-- Add a password-type api_key field to the Ollama provider
UPDATE `ai_model_provider`
SET `fields` = JSON_ARRAY_APPEND(COALESCE(`fields`, JSON_ARRAY()), '$',
    JSON_OBJECT('key', 'api_key', 'label', 'API key', 'type', 'password'))
WHERE `id` = 'SYSTEM_LLM_ollama'
  AND JSON_SEARCH(`fields`, 'one', 'api_key', NULL, '$[*].key') IS NULL;

-- Add an api_key entry to the configuration instructions
UPDATE `ai_model_config`
SET `remark` = CONCAT(`remark`, '\n4. Enter api_key when using an authentication gateway or Ollama Cloud')
WHERE `id` = 'LLM_OllamaLLM'
  AND `remark` IS NOT NULL AND `remark` NOT LIKE '%api_key%';
