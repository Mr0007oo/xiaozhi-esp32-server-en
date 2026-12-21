-- LLM intent recognition configuration
UPDATE `ai_model_config` SET 
`doc_link` = NULL,
`remark` = 'LLM intent recognition configuration:
1. Use a separate LLM for intent recognition.
2. By default, use the model configured in selected_module.LLM.
3. A separate LLM can be configured (such as the free ChatGLMLLM).
4. Highly versatile, but increases processing time.
Configuration:
1. Specify the LLM model in the llm field.
2. If not specified, the model configured in selected_module.LLM is used.' WHERE `id` = 'Intent_intent_llm';

-- Function-call intent recognition configuration
UPDATE `ai_model_config` SET 
`doc_link` = NULL,
`remark` = 'Function-call intent recognition configuration:
1. Use the LLM function_call feature for intent recognition.
2. The selected LLM must support function_call.
3. Tools are called as needed for faster processing.' WHERE `id` = 'Intent_function_call';