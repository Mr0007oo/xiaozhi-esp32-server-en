-- Update the model provider table
UPDATE `ai_model_provider` SET fields = '[{"key": "host", "type": "string", "label": "Service address"}, {"key": "port", "type": "number", "label": "Port"}, {"key": "type", "type": "string", "label": "Service type"}, {"key": "is_ssl", "type": "boolean", "label": "Use SSL"}, {"key": "api_key", "type": "string", "label": "API key"}, {"key": "output_dir", "type": "string", "label": "Output directory"}]' WHERE id = 'SYSTEM_ASR_FunASRServer';

-- Update the model configuration table
UPDATE `ai_model_config` SET 
config_json = '{"host": "127.0.0.1", "port": 10096, "type": "fun_server", "is_ssl": true, "api_key": "none", "output_dir": "tmp/"}',
`doc_link` = 'https://github.com/modelscope/FunASR/blob/main/runtime/docs/SDK_advanced_guide_online_zh.md',
`remark` = 'Deploy FunASR independently and use its API service by running the following five commands:
Command 1: mkdir -p ./funasr-runtime-resources/models
Command 2: sudo docker run -p 10096:10095 -it --privileged=true -v $PWD/funasr-runtime-resources/models:/workspace/models registry.cn-hangzhou.aliyuncs.com/funasr_repo/funasr:funasr-runtime-sdk-online-cpu-0.1.12
After running the previous command, you will enter the container. Run command 3: cd FunASR/runtime
Remain in the container and run command 4: nohup bash run_server_2pass.sh --download-model-dir /workspace/models --vad-dir damo/speech_fsmn_vad_zh-cn-16k-common-onnx --model-dir damo/speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-onnx  --online-model-dir damo/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-online-onnx  --punc-dir damo/punc_ct-transformer_zh-cn-common-vad_realtime-vocab272727-onnx --lm-dir damo/speech_ngram_lm_zh-cn-ai-wesp-fst --itn-dir thuduj12/fst_itn_zh --hotword /workspace/models/hotwords.txt > log.txt 2>&1 &
After running the previous command, run command 5 in the container: tail -f log.txt
After the fifth command, model download logs will appear. Once the download is complete, the service is ready to connect.
These instructions use CPU inference. For GPU usage, see https://github.com/modelscope/FunASR/blob/main/runtime/docs/SDK_advanced_guide_online_zh.md' WHERE `id` = 'ASR_FunASRServer';

-- FishSpeech configuration documentation
UPDATE `ai_model_config` SET 
`doc_link` = 'https://github.com/Mr0007oo/xiaozhi-esp32-server-en/blob/main/docs/fish-speech-integration.md',
`remark` = 'FishSpeech configuration:
1. Deploy the FishSpeech service locally.
2. Custom voices are supported.
3. Inference runs locally and does not require an internet connection.
4. Output files are saved in the tmp/ directory.
5. See the guide at https://github.com/Mr0007oo/xiaozhi-esp32-server-en/blob/main/docs/fish-speech-integration.md' WHERE `id` = 'TTS_FishSpeech';
