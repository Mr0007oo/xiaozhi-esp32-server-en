# Frequently Asked Questions ❓

### 1. Why does Xiaozhi recognize my speech as Korean, Japanese, or English? 🇰🇷

Check whether `models/SenseVoiceSmall` contains the `model.pt` file. If it does not, download it; see [Download the speech recognition model](Deployment.md#model-files).

### 2. Why does "TTS task error: file not found" appear? 📁

Check that the `libopus` and `ffmpeg` libraries were installed correctly with `conda`.

If they are not installed, install them:

```
conda install conda-forge::libopus
conda install conda-forge::ffmpeg
```

### 3. Why does TTS often fail or time out? ⏰

If `EdgeTTS` often fails, check whether you are using a proxy. If so, try disabling it and testing again.
If you are using Volcengine's Doubao TTS and it often fails, consider switching to a paid plan because the test plan supports only two concurrent requests.

### 4. Why can I connect to my self-hosted server over Wi-Fi but not over 4G? 🔐

Cause: Xia Ge's firmware requires a secure connection when using 4G.

There are two possible solutions. Choose either one:

1. Modify the code. See this video: https://www.bilibili.com/video/BV18MfTYoE85

2. Configure an SSL certificate with Nginx. See this guide: https://icnt94i5ctj4.feishu.cn/docx/GnYOdMNJOoRCljx1ctecsj9cnRe

### 5. How can I improve Xiaozhi's response time? ⚡

The default configuration is designed to keep costs low. Beginners should first use the default free models to get the system running, then optimize it for speed.
To improve response time, try changing the components. Starting with version `0.5.2`, the project supports streaming configurations, which reduce response time by about `2.5 seconds` compared with earlier versions and significantly improve the user experience.

| Module | Starter (all free) | Streaming |
|:---:|:---:|:---:|
| ASR (speech recognition) | FunASR (local) | 👍XunfeiStreamASR (iFlytek streaming) |
| LLM (large language model) | glm-4-flash (Zhipu) | 👍qwen-flash (Alibaba Cloud Bailian) |
| VLLM (vision model) | glm-4v-flash (Zhipu) | 👍qwen3.5-flash (Alibaba Cloud Bailian) |
| TTS (speech synthesis) | EdgeTTS (Microsoft) | 👍HuoshanDoubleStreamTTS (Volcengine streaming) |
| Intent recognition | function_call | function_call |
| Memory | mem_local_short (local short-term memory) | mem_local_short (local short-term memory) |

For performance measurements of each component, see the [Xiaozhi component performance report](https://github.com/xinnan-tech/xiaozhi-performance-research). You can follow its test methods to benchmark your own environment.

### 6. Why does Xiaozhi interrupt me when I speak slowly or pause? 🗣️

In the configuration file, find the section below and increase the value of `min_silence_duration_ms` (for example, change it to `1000`):

```yaml
VAD:
  SileroVAD:
    threshold: 0.5
    model_dir: models/snakers4_silero-vad
    min_silence_duration_ms: 700  # Increase this value if you pause for longer while speaking.
```

### 7. Deployment Guides
1. [Minimal deployment](./Deployment.md)<br/>
2. [Full-module deployment](./Deployment_all.md)<br/>
3. [Deploy the MQTT gateway to enable MQTT+UDP](./mqtt-gateway-integration.md)<br/>
4. [Automatically pull the latest code, build, and start the project](./dev-ops-integration.md)<br/>
5. [Integrate with Nginx](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/issues/791)<br/>
6. [Build a custom Docker image after modifying the code](./docker-build.md)<br/>

### 8. Firmware Build Guides
1. [Build Xiaozhi firmware yourself](./firmware-build.md)<br/>
2. [Change the OTA address in firmware compiled by Xia Ge](./firmware-setting.md)<br/>
3. [Configure automatic firmware OTA updates for a single-module deployment](./ota-upgrade-guide.md)<br/>

### 9. Extension Guides
1. [Enable phone number registration in the control panel](./ali-sms-integration.md)<br/>
2. [Integrate Home Assistant for smart home control](./homeassistant-integration.md)<br/>
3. [Enable vision models for object recognition from photos](./mcp-vision-integration.md)<br/>
4. [Deploy an MCP endpoint](./mcp-endpoint-enable.md)<br/>
5. [Connect to an MCP endpoint](./mcp-endpoint-integration.md)<br/>
6. [Retrieve device information through MCP methods](./mcp-get-device-info.md)<br/>
7. [Enable voiceprint recognition](./voiceprint-integration.md)<br/>
8. [Configure news plugin sources](./newsnow_plugin_config.md)<br/>
9. [Integrate the Ragflow knowledge base](./ragflow-integration.md)<br/>
10. [Deploy a context source](./context-provider-integration.md)<br/>
11. [Integrate PowerMem smart memory](./powermem-integration.md)<br/>
12. [Configure the weather plugin](./weather-integration.md)<br/>
13. [Enable the device-calling plugin](./device-call-guide.md)<br/>
14. [Enable web search](./web-search-integration.md)<br/>
15. [Enable WebSocket heartbeat keep-alive](./websocket-ping-guide.md)<br/>

### 10. Digital Human Guides
1. [Start the digital-human application](./digital-human-wakeword.md)<br/>
2. [Deploy digital-human on an N100 mini PC](./all-in-one-digital-human-setup.md)<br/>

### 11. Voice Cloning and Local Speech Deployment Guides
1. [Clone a voice in the control panel](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [Deploy and integrate local index-tts](./index-stream-integration.md)<br/>
3. [Deploy and integrate local fish-speech](./fish-speech-integration.md)<br/>
4. [Deploy and integrate local PaddleSpeech](./paddlespeech-deploy.md)<br/>

### 12. Performance Testing Guides
1. [Test the speed of each component](./performance_tester.md)<br/>
2. [View regularly published test results](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>

### 13. More Questions? Send Us Feedback 💬

You can submit your questions as [issues](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/issues).
