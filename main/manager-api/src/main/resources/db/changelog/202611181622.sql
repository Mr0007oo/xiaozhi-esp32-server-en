-- Add a chat_template_kwargs field (dict, rendered as a JSON text box in the UI) to the LLM OpenAI interface configuration form
-- Used to pass chat template control parameters (such as enable_thinking) to self-hosted OpenAI-compatible backends such as vLLM/SGLang
-- Note: Cloud services such as DashScope do not recognize this field; it is only for self-hosted backends
UPDATE `ai_model_provider`
SET `fields` = '[{"key":"base_url","label":"Base URL","type":"string"},{"key":"model_name","label":"Model name","type":"string"},{"key":"api_key","label":"API key","type":"string"},{"key":"temperature","label":"Temperature","type":"number"},{"key":"max_tokens","label":"Maximum tokens","type":"number"},{"key":"top_p","label":"top_p value","type":"number"},{"key":"top_k","label":"top_k value","type":"number"},{"key":"frequency_penalty","label":"Frequency penalty","type":"number"},{"key":"chat_template_kwargs","label":"Template variables (JSON)","type":"dict"}]'
WHERE `id` = 'SYSTEM_LLM_openai';
