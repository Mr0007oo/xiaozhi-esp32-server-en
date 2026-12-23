[![Banners](docs/images/banner1.png)](https://github.com/Mr0007oo/xiaozhi-esp32-server-en)

<h1 align="center">Xiaozhi Backend Service xiaozhi-esp32-server</h1>

<p align="center">
This project develops a hardware and software system for intelligent terminals based on human-AI symbiosis theory and technology.<br/>It provides backend services for the open-source intelligent hardware project
<a href="https://github.com/78/xiaozhi-esp32">xiaozhi-esp32</a>.<br/>
Implemented in Python, Java, and Vue according to the <a href="https://ccnphfhqs21z.feishu.cn/wiki/M0XiwldO9iJwHikpXD5cEx71nKh">Xiaozhi communication protocol</a>.<br/>
Supports MQTT+UDP, WebSocket, MCP endpoints, voiceprint recognition, and knowledge bases.
</p>

<p align="center">
<a href="./docs/FAQ.md">FAQ</a>
· <a href="https://github.com/Mr0007oo/xiaozhi-esp32-server-en/issues">Report an Issue</a>
· <a href="./README.md#deployment-guide">Deployment Guide</a>
· <a href="https://github.com/Mr0007oo/xiaozhi-esp32-server-en/releases">Release Notes</a>
</p>

<p align="center">
  <a href="./README.md"><img alt="README in Chinese" src="https://img.shields.io/badge/Chinese-DBEDFA"></a>
  <a href="./docs/readme/README_en.md"><img alt="README in English" src="https://img.shields.io/badge/English-DFE0E5"></a>
  <a href="./docs/readme/README_vi.md"><img alt="Tiếng Việt" src="https://img.shields.io/badge/Tiếng Việt-DFE0E5"></a>
  <a href="./docs/readme/README_de.md"><img alt="Deutsch" src="https://img.shields.io/badge/Deutsch-DFE0E5"></a>
  <a href="./docs/readme/README_pt_BR.md"><img alt="Português (Brasil)" src="https://img.shields.io/badge/Português (Brasil)-DFE0E5"></a>
  <a href="./docs/readme/README_es.md"><img alt="Español" src="https://img.shields.io/badge/Español-DFE0E5"></a>
  <a href="https://github.com/Mr0007oo/xiaozhi-esp32-server-en/releases">
    <img alt="GitHub Contributors" src="https://img.shields.io/github/v/release/Mr0007oo/xiaozhi-esp32-server-en?logo=docker" />
  </a>
  <a href="https://github.com/Mr0007oo/xiaozhi-esp32-server-en/blob/main/LICENSE">
    <img alt="GitHub pull requests" src="https://img.shields.io/badge/license-MIT-white?labelColor=black" />
  </a>
  <a href="https://github.com/Mr0007oo/xiaozhi-esp32-server-en">
    <img alt="stars" src="https://img.shields.io/github/stars/Mr0007oo/xiaozhi-esp32-server-en?color=ffcb47&labelColor=black" />
  </a>
</p>

<p align="center">
Spearheaded by Professor Siyuan Liu's Team (South China University of Technology)
</br>
Developed under the leadership of Professor Siyuan Liu's team (South China University of Technology)
</br>
<img src="./docs/images/hnlg.jpg" alt="South China University of Technology" width="50%">
</p>

---

## Who Should Use This Project 👥

This project requires an ESP32 hardware device. It is a good fit if you have purchased ESP32-compatible hardware, successfully connected it to the backend service deployed by Xia Ge, and want to set up your own
`xiaozhi-esp32` backend service.

Want to see it in action? Check out the videos 🎥

<table>
  <tr>
    <td>
      <a href="https://www.bilibili.com/video/BV1FMFyejExX" target="_blank">
        <picture>
          <img alt="Response speed demonstration" src="docs/images/demo9.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1vchQzaEse" target="_blank">
        <picture>
          <img alt="How to optimize response speed" src="docs/images/demo6.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1WEcxzFEAT" target="_blank">
        <picture>
          <img alt="Xiaozhi digital human with voice wake-up support" src="docs/images/demo8.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1CKVz6UEuB" target="_blank">
        <picture>
          <img alt="Device-to-device calling" src="docs/images/demo0.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1C1tCzUEZh" target="_blank">
        <picture>
          <img alt="Complex healthcare scenario" src="docs/images/demo1.png" /></picture>
      </a>
    </td>
  </tr>
  <tr>
    <td>
      <a href="https://www.bilibili.com/video/BV1VC96Y5EMH" target="_blank">
        <picture>
          <img alt="Play music, check the weather, and hear the news" src="docs/images/demo7.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV12J7WzBEaH" target="_blank">
        <picture>
          <img alt="Real-time interruption" src="docs/images/demo10.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1Co76z7EvK" target="_blank">
        <picture>
          <img alt="Identify objects from photos" src="docs/images/demo12.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1pNXWYGEx1" target="_blank">
        <picture>
          <img alt="Control home appliances" src="docs/images/demo5.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1TJ7WzzEo6" target="_blank">
        <picture>
          <img alt="Multi-command tasks" src="docs/images/demo11.png" /></picture>
      </a>
    </td>
  </tr>
  <tr>
    <td>
      <a href="https://www.bilibili.com/video/BV1ZQKUzYExM" target="_blank">
        <picture>
          <img alt="MCP endpoint" src="docs/images/demo13.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1zUW5zJEkq" target="_blank">
        <picture>
          <img alt="MQTT command delivery" src="docs/images/demo4.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1Exu3zqEDe" target="_blank">
        <picture>
          <img alt="Voiceprint recognition" src="docs/images/demo14.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV1CDKWemEU6" target="_blank">
        <picture>
          <img alt="Custom voice" src="docs/images/demo2.png" /></picture>
      </a>
    </td>
    <td>
      <a href="https://www.bilibili.com/video/BV12yA2egEaC" target="_blank">
        <picture>
          <img alt="Speak in Cantonese" src="docs/images/demo3.png" /></picture>
      </a>
    </td>
  </tr>
</table>

---

## Warning ⚠️

1. This is open-source software. The project has no commercial relationship with any third-party API provider it connects to (including speech recognition, large language model, and speech synthesis platforms) and makes no guarantees about their service quality or the security of funds.
Users should prioritize providers holding the relevant business licenses and carefully read their service agreements and privacy policies. This software does not host account credentials, process payments, or assume responsibility for losses of prepaid funds.

2. This project is not feature-complete and has not undergone a cybersecurity assessment. Do not use it in production. If you deploy it on a public network for learning, make sure to apply appropriate security protections.

---

## Deployment Guide

![Banners](docs/images/banner2.png)

This project offers two deployment options. Choose the one that best fits your needs:

#### 🚀 Choose a Deployment Option
| Option | Features | Use Case | Deployment Guide | Requirements | Video Tutorial |
|---------|------|---------|---------|---------|---------|
| **Minimal Installation** | Intelligent conversation and single-agent management | Low-spec environments; data is stored in configuration files, with no database required | [① Docker](./docs/Deployment.md#%E6%96%B9%E5%BC%8F%E4%B8%80docker%E5%8F%AA%E8%BF%90%E8%A1%8Cserver) / [② Source deployment](./docs/Deployment.md#%E6%96%B9%E5%BC%8F%E4%BA%8C%E6%9C%AC%E5%9C%B0%E6%BA%90%E7%A0%81%E5%8F%AA%E8%BF%90%E8%A1%8Cserver)| Running `FunASR` locally uses more memory; using APIs for all components keeps resource usage low | - |
| **Full-Module Installation** | Intelligent conversation, multi-user and multi-agent management, and the control panel UI | Full-featured experience with data stored in a database | [① Docker](./docs/Deployment_all.md#%E6%96%B9%E5%BC%8F%E4%B8%80docker%E8%BF%90%E8%A1%8C%E5%85%A8%E6%A8%A1%E5%9D%97) / [② Source deployment](./docs/Deployment_all.md#%E6%96%B9%E5%BC%8F%E4%BA%8C%E6%9C%AC%E5%9C%B0%E6%BA%90%E7%A0%81%E8%BF%90%E8%A1%8C%E5%85%A8%E6%A8%A1%E5%9D%97) / [③ Automatic source update guide](./docs/dev-ops-integration.md) | Running `FunASR` locally uses more memory and requires database resources; using APIs for all components keeps resource usage low | [Video: launch from source locally](https://www.bilibili.com/video/BV1wBJhz4Ewe) |

For FAQs and related tutorials, see [this page](./docs/FAQ.md).

> 💡 Note: The test platform below runs the latest code. You can flash a device to test it if needed. It supports six concurrent connections, and its data is cleared daily.

```
Control panel: https://2662r3426b.vicp.fun
Control panel (H5): https://2662r3426b.vicp.fun/h5/index.html

Service test tool: https://2662r3426b.vicp.fun/test/
OTA endpoint: https://2662r3426b.vicp.fun/xiaozhi/ota/
WebSocket endpoint: wss://2662r3426b.vicp.fun/xiaozhi/v1/
```

#### 🚩 Configuration Guide and Recommendations
> [!Note]
> This project offers two configuration profiles:
> 
> 1. `Starter (all free)` profile: suitable for personal and home use. Every component uses a free option, with no additional charges.
> 
> 2. `Streaming` profile: suitable for demonstrations, training, or more than two concurrent connections. It uses streaming processing for faster responses and a better experience.
> 
> Starting with version `0.5.2`, the project supports streaming configuration. Response times are about `2.5 seconds` faster than in earlier versions, significantly improving the user experience.

| Component | Starter (all free) profile | Streaming profile |
|:---:|:---:|:---:|
| ASR (speech recognition) | FunASR (local) | 👍XunfeiStreamASR (iFlytek streaming) |
| LLM (large language model) | glm-4-flash (Zhipu) | 👍qwen-flash (Alibaba Cloud Bailian) |
| VLLM (vision language model) | glm-4v-flash (Zhipu) | 👍qwen3.5-flash (Alibaba Cloud Bailian) |
| TTS (speech synthesis) | EdgeTTS (Microsoft) | 👍HuoshanDoubleStreamTTS (Volcano Engine streaming) |
| Intent recognition | function_call | function_call |
| Memory | mem_local_short (local short-term memory) | mem_local_short (local short-term memory) |

For component latency measurements, see the [Xiaozhi component performance report](https://github.com/xinnan-tech/xiaozhi-performance-research). You can reproduce its tests in your own environment using the methods described in the report.

#### 🌐 Multilingual response language

Automatic and manual per-device response-language switching with Kokoro TTS is
documented in [Multilingual response language](./docs/multilingual-response-language.md).

#### 🔧 Testing Tools
The following tools help you validate the system and choose suitable models:

| Tool | Location | How to Use | Description |
|:---:|:---|:---:|:---:|
| Audio interaction test tool | main》digital-human》index.html | Install dependencies in `main/digital-human` as described in its README, run `python start.py`, then visit `http://127.0.0.1:8006/index.html` | Tests audio playback and reception, and verifies that audio processing on the Python side is working properly |
| Model response test tool | main》xiaozhi-server》performance_tester.py | Run `python performance_tester.py` | Measures response times for core components, including ASR (speech recognition), LLM (large language model), VLLM (vision language model), and TTS (speech synthesis) |

> 💡 Note: Model speed tests only include models for which a key has been configured.

---
## Feature List ✨
### Implemented ✅
![Full-module installation architecture diagram](docs/images/deploy2.png)
| Feature | Description |
|:---:|:---|
| Core architecture | MQTT+UDP gateway, WebSocket, and HTTP server, with full control-panel management and authentication |
| Voice interaction | Streaming ASR (speech recognition), streaming TTS (speech synthesis), and VAD (voice activity detection), with multilingual recognition and speech processing |
| Voiceprint recognition | Registration, management, and recognition of multiple users' voiceprints; runs in parallel with ASR, identifies speakers in real time, and passes identities to the LLM for personalized responses |
| Intelligent conversation | Supports multiple LLMs (large language models) |
| Visual perception | Supports multiple VLLMs (vision language models) for multimodal interaction |
| Intent recognition | Supports external LLM-based intent recognition and autonomous LLM function calling, with a pluggable intent-processing mechanism |
| Memory system | Supports local short-term memory, mem0ai API-based memory, and PowerMem intelligent memory, including memory summarization |
| Knowledge base | Supports RAGFlow and lets the LLM decide when to query the knowledge base before responding |
| Tool calling | Supports client-side IoT and MCP protocols, server-side MCP, MCP endpoints, and custom tool functions |
| Command delivery | Uses MQTT to send MCP commands from the control panel to ESP32 devices |
| Admin console | Web interface for user, system, and device management; supports Simplified Chinese, Traditional Chinese, English, German, Vietnamese, and Brazilian Portuguese |
| Testing tools | Model response performance and audio interaction testing tools |
| Deployment | Docker and local deployment, with comprehensive configuration-file management |
| Plugin system | Extensible features and custom plugin development; newly added plugin files load automatically the next time a device connects, while changes to already loaded plugin code require a service restart |

### In Development 🚧

For the development roadmap and progress, [click here](https://github.com/users/xinnan-tech/projects/3). For FAQs and related tutorials, see [this page](./docs/FAQ.md).

If you are a software developer, please read this [open letter to developers](docs/contributor_open_letter.md). We welcome you to join us!

---

## Product Ecosystem 👬
Xiaozhi is an ecosystem. While using this project, you may also want to explore other [great projects in the ecosystem](https://github.com/78/xiaozhi-esp32/blob/main/README_zh.md#%E7%9B%B8%E5%85%B3%E5%BC%80%E6%BA%90%E9%A1%B9%E7%9B%AE).

---

## Supported Platforms and Components 📋
### LLMs (Large Language Models)

| Integration Method | Supported Platforms | Free Platforms |
|:---:|:---:|:---:|
| OpenAI API | Alibaba Cloud Bailian, Volcano Engine, DeepSeek, Zhipu, Gemini, iFlytek, LM Studio | Zhipu, Gemini |
| Ollama API | Ollama | - |
| Dify API | Dify | - |
| FastGPT API | FastGPT | - |
| Coze API | Coze | - |
| Xinference API | Xinference | - |
| Home Assistant API | Home Assistant | - |

In practice, any LLM that supports the OpenAI API can be integrated.

---

### VLLMs (Vision Language Models)

| Integration Method | Supported Platforms | Free Platforms |
|:---:|:---:|:---:|
| OpenAI API | Alibaba Cloud Bailian, Zhipu ChatGLM VLLM, iFlytek | Zhipu ChatGLM VLLM |

In practice, any VLLM that supports the OpenAI API can be integrated.

---

### TTS (Speech Synthesis)

| Integration Method | Supported Platforms | Free Platforms |
|:---:|:---:|:---:|
| API | EdgeTTS, iFlytek, Volcano Engine, Tencent Cloud, Alibaba Cloud and Bailian, CosyVoiceSiliconflow, TTS302AI, CozeCnTTS, CustomTTS, OpenAITTS, MinimaxTTS | EdgeTTS, CosyVoiceSiliconflow (some options) |
| Local service | FishSpeech, GPT_SOVITS_V2, GPT_SOVITS_V3, IndexStreamTTS, PaddleSpeechTTS | IndexStreamTTS, PaddleSpeechTTS, FishSpeech, GPT_SOVITS_V2, GPT_SOVITS_V3 |

---

### VAD (Voice Activity Detection)

| Type | Platform | Integration Method | Pricing | Notes |
|:---:|:---------:|:----:|:----:|:--:|
| VAD | SileroVAD | Local | Free | |

---

### ASR (Speech Recognition)

| Integration Method | Supported Platforms | Free Platforms |
|:---:|:---:|:---:|
| Local | FunASR, SherpaASR, SherpaParaformerASR, VoskASR | FunASR, SherpaASR, SherpaParaformerASR, VoskASR |
| API | FunASRServer, Volcano Engine, iFlytek, Tencent Cloud, Alibaba Cloud and Bailian, Baidu Cloud, OpenAI ASR, GroqASR, Qwen3ASRFlash | FunASRServer |

---

### Voiceprint Recognition

| Integration Method | Supported Platforms | Free Platforms |
|:---:|:---:|:---:|
| API | Voiceprint recognition service (voiceprint-api) | - |

Voiceprint recognition requires a separately deployed [voiceprint-api](https://github.com/xinnan-tech/voiceprint-api) service (based on 3D-Speaker) and depends on MySQL. See the [voiceprint recognition setup guide](./docs/voiceprint-integration.md).

---

### Memory Storage

| Type | Platform | Integration Method | Pricing | Notes |
|:------:|:---------------:|:----:|:---------:|:--:|
| Memory | mem0ai | API | 1,000 requests/month | |
| Memory | [powermem](./docs/powermem-integration.md) | Local summarization | Depends on the LLM and database | Open source from OceanBase; supports intelligent retrieval |
| Memory | mem_local_short | Local summarization | Free | |
| Memory | nomem | No-memory mode | Free | |
| Memory | mem_report_only | Report only | Free | Reports chat history without summarizing it as memory |

---

### Intent Recognition

| Type | Platform | Integration Method | Pricing | Notes |
|:------:|:-------------:|:----:|:-------:|:---------------------:|
| Intent | intent_llm | API | Billed according to the LLM | Uses an LLM for general-purpose intent recognition |
| Intent | function_call | API | Billed according to the LLM | Uses LLM function calling for fast, effective intent handling |
| Intent | nointent | No-intent mode | Free | Skips intent recognition and returns the conversation response directly |

---

### RAG (Retrieval-Augmented Generation)

| Type | Platform | Integration Method | Pricing | Notes |
|:------:|:-------------:|:----:|:-------:|:---------------------:|
| RAG | ragflow | API | Charged based on tokens used for chunking and tokenization | Uses RagFlow retrieval-augmented generation for more accurate responses |

---

## Acknowledgments 🙏

| Logo | Project / Organization | Description |
|:---:|:---:|:---|
| <img src="./docs/images/logo_bailing.png" width="160"> | [Bailing Voice Chatbot](https://github.com/wwbin2017/bailing) | This project was inspired by and built on the [Bailing Voice Chatbot](https://github.com/wwbin2017/bailing). |
| <img src="./docs/images/logo_tenclass.png" width="160"> | [Tenclass](https://www.tenclass.com/) | Thanks to [Tenclass](https://www.tenclass.com/) for defining standard communication protocols, multi-device compatibility solutions, and high-concurrency practices for the Xiaozhi ecosystem, and for providing end-to-end technical documentation for this project. |
| <img src="./docs/images/logo_xuanfeng.png" width="160"> | [Xuanfeng Technology](https://github.com/Eric0308) | Thanks to [Xuanfeng Technology](https://github.com/Eric0308) for contributing the implementation of the function-calling framework, MCP communication protocol, and pluggable invocation mechanism. Its standardized command orchestration and dynamic extensibility significantly improve interaction efficiency and functionality for frontend (IoT) devices. |
| <img src="./docs/images/logo_junsen.png" width="160"> | [huangjunsen](https://github.com/huangjunsen0406) | Thanks to [huangjunsen](https://github.com/huangjunsen0406) for contributing the `mobile control panel` module, enabling efficient control and real-time interaction across mobile platforms and greatly improving usability and management efficiency on mobile devices. |
| <img src="./docs/images/logo_huiyuan.png" width="160"> | [Huiyuan Design](http://ui.kwd988.net/) | Thanks to [Huiyuan Design](http://ui.kwd988.net/) for providing professional visual design solutions and bringing its experience serving over a thousand companies to improve this project's user experience. |
| <img src="./docs/images/logo_qinren.png" width="160"> | [Xi'an Qinren Information Technology](https://www.029app.com/) | Thanks to [Xi'an Qinren Information Technology](https://www.029app.com/) for refining this project's visual design system and ensuring a consistent, extensible design across use cases. |
| <img src="./docs/images/logo_contributors.png" width="160"> | [Code Contributors](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/graphs/contributors) | Thanks to [all contributors](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/graphs/contributors) for helping make this project more robust and capable. |


<a href="https://www.star-history.com/?repos=Mr0007oo%2Fxiaozhi-esp32-server-en&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=Mr0007oo/xiaozhi-esp32-server-en&type=date&theme=dark&legend=top-left&sealed_token=cQovHKgZjqEnQ-svfYfN392irNvGuq-6pyv4cA8nd2jQEhQLz1ETV4YHTVk2UZyLMFbCQuZA7jduRh3YbeK5WPYaRLrfmIimGQa3lram652jJL9oQk-UuSZA5H6L4dPIhZc8KCc-Ur_UAUNbly7TePpnTR2otGknBLCOjOliD4fk1st6z7tPEDVjSRx5" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=Mr0007oo/xiaozhi-esp32-server-en&type=date&legend=top-left&sealed_token=cQovHKgZjqEnQ-svfYfN392irNvGuq-6pyv4cA8nd2jQEhQLz1ETV4YHTVk2UZyLMFbCQuZA7jduRh3YbeK5WPYaRLrfmIimGQa3lram652jJL9oQk-UuSZA5H6L4dPIhZc8KCc-Ur_UAUNbly7TePpnTR2otGknBLCOjOliD4fk1st6z7tPEDVjSRx5" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=Mr0007oo/xiaozhi-esp32-server-en&type=date&legend=top-left&sealed_token=cQovHKgZjqEnQ-svfYfN392irNvGuq-6pyv4cA8nd2jQEhQLz1ETV4YHTVk2UZyLMFbCQuZA7jduRh3YbeK5WPYaRLrfmIimGQa3lram652jJL9oQk-UuSZA5H6L4dPIhZc8KCc-Ur_UAUNbly7TePpnTR2otGknBLCOjOliD4fk1st6z7tPEDVjSRx5" />
 </picture>
</a>