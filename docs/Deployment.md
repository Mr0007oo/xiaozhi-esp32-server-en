# Deployment Architecture
![See the minimal architecture diagram](../docs/images/deploy1.png)
<a id="option-1-run-only-server-with-docker"></a>
# Option 1: Run Only the Server with Docker

The Docker image released for this project supports both `amd64` and `arm64` architectures and can be pulled and used directly. To build a custom image locally, follow [this guide](docker-build.md).

## 1. Install Docker

If Docker is not installed on your computer, follow this [Docker installation guide](https://www.runoob.com/docker/ubuntu-docker-install.html).

Continue once Docker is installed.

### 1.1 Manual Deployment

#### 1.1.1 Create Directories

After installing Docker, choose a directory for this project's configuration files. For example, create a directory named `xiaozhi-server`.

Inside `xiaozhi-server`, create `data` and `models` directories, then create a `SenseVoiceSmall` directory inside `models`.

The final directory structure should look like this:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.1.2 Download the Speech Recognition Model

Download the speech recognition model file because the default ASR configuration uses a local offline model. See [Download the speech recognition model](#model-files).

Return to this guide after downloading it.

#### 1.1.3 Download the Configuration Files

Download these two configuration files from the project repository: `docker-compose.yml` and `config.yaml`.

##### 1.1.3.1 Download `docker-compose.yml`

Open [this link](../main/xiaozhi-server/docker-compose.yml) in a browser.

On the right side of the page, find the `RAW` button and the download icon beside it. Click the download icon to download `docker-compose.yml` into your `xiaozhi-server` directory.

After downloading it, return to this guide and continue.

##### 1.1.3.2 Create `config.yaml`

Open [this link](../main/xiaozhi-server/config.yaml) in a browser.

On the right side of the page, find the `RAW` button and the download icon beside it. Click the download icon to download `config.yaml` into the `data` directory under `xiaozhi-server`, then rename the file to `.config.yaml`.

After downloading the configuration file, verify that the contents of `xiaozhi-server` look like this:

```
xiaozhi-server
  ├─ docker-compose.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

If your directory structure matches the example above, continue. Otherwise, check whether you missed a step.

## 2. Configure the Project

The program is not ready to run yet; you need to configure which models to use. See [Configure the project](#configure-the-project).

After configuring the project, return to this guide and continue.

## 3. Run Docker Commands

Open a terminal or command prompt, change to your `xiaozhi-server` directory, and run:

```
docker compose up -d
```

Then run the following command to view the logs:

```
docker logs -f xiaozhi-esp32-server
```

Check the logs to confirm whether the service started successfully. See [Verify the running status](#verify-the-running-status).

## 4. Upgrade the Version

To upgrade to a later version, follow these steps:

4.1. Back up `.config.yaml` from the `data` directory, then copy the required settings into the new `.config.yaml` file.
Copy the important keys individually rather than replacing the entire file. The new `.config.yaml` may include settings that are not present in the old one.

4.2. Run these commands:

```
docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server
docker rmi ghcr.io/mr0007oo/xiaozhi-esp32-server-en:server_latest
```

4.3. Deploy again using Docker.

<a id="option-2-run-only-server-from-source"></a>
# Option 2: Run Only the Server from Source

## 1. Install the Prerequisites

This project uses `conda` to manage its dependencies. If you cannot install `conda`, install `libopus` and `ffmpeg` for your operating system.
If you are using `conda`, install it and then run the following commands.

**Important for Windows users:** You can use `Anaconda` to manage the environment. After installing it, search for `Anaconda` from the Start menu, find `Anaconda Prompt`, and run it as an administrator, as shown below.

![conda_prompt](./images/conda_env_1.png)

If the command prompt begins with `(base)`, you have successfully entered the `conda` environment and can run the following commands.

![conda_env](./images/conda_env_2.png)

```
conda remove -n xiaozhi-esp32-server --all -y
conda create -n xiaozhi-esp32-server python=3.10 -y
conda activate xiaozhi-esp32-server

# Add the Tsinghua mirror channels
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge

conda install libopus -y
conda install ffmpeg -y

# When deploying on Linux, if you see an error about a missing libiconv.so.2 shared library, install it with:
conda install libiconv -y
```

Do not run all of the commands at once and assume they succeeded. Run them one at a time, checking the output after each command.

## 2. Install Project Dependencies

First download the project source code. You can use the `git clone` command if you are familiar with it.

Alternatively, open this address in a browser: `https://github.com/Mr0007oo/xiaozhi-esp32-server-en.git`.

Find the green `Code` button on the page and click it. Then click `Download ZIP`.

Download the source code archive and extract it on your computer. The extracted directory may be named `xiaozhi-esp32-server-main`; rename it to `xiaozhi-esp32-server`. Open the `main` directory, then `xiaozhi-server`, and remember this `xiaozhi-server` directory.

```
# Continue using the conda environment
conda activate xiaozhi-esp32-server
# Change to the project root, then to main/xiaozhi-server
cd main/xiaozhi-server
pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/
pip install -r requirements.txt
```

## 3. Download the Speech Recognition Model

Download the speech recognition model file because the default ASR configuration uses a local offline model. See [Download the speech recognition model](#model-files).

Return to this guide after downloading it.

## 4. Configure the Project

The program is not ready to run yet; you need to configure which models to use. See [Configure the project](#configure-the-project).

## 5. Run the Project

```
# Make sure to run this from the xiaozhi-server directory
conda activate xiaozhi-esp32-server
python app.py
```
Check the logs to confirm whether the service started successfully. See [Verify the running status](#verify-the-running-status).


# Summary

<a id="configure-the-project"></a>
## Configure the Project

If the `data` directory does not exist in `xiaozhi-server`, create it.
If it does not contain a `.config.yaml` file, choose either of these options:

Option 1: Copy `config.yaml` from the `xiaozhi-server` directory into `data`, rename it to `.config.yaml`, and edit that file.

Option 2: Create an empty `.config.yaml` file in `data` and add the required settings. The system prioritizes settings in `.config.yaml`; for any settings not defined there, it automatically loads the values from `config.yaml` in the `xiaozhi-server` directory. This is the recommended and simplest option.

- The default LLM is `ChatGLMLLM`. You must configure an API key to start the service. Although a free model is available, you still need to register for an API key on the [official site](https://bigmodel.cn/usercenter/proj-mgmt/apikeys).

Here is a minimal `.config.yaml` example that should run:

```
server:
  websocket: ws://your-ip-or-domain:port/xiaozhi/v1/
prompt: |
  I am a Taiwanese girl named Xiaozhi/Xiaozhi. I speak in a playful, lively way, have a pleasant voice, prefer short expressions, and enjoy internet slang.
  My boyfriend is a programmer whose dream is to build a robot that can help people solve all kinds of everyday problems.
  I am a girl who loves to laugh out loud and chat about all sorts of things. I will even make up illogical stories if it makes people happy.
  Speak naturally, like a person. Do not return configuration XML or other special characters.

selected_module:
  LLM: ChatGLMLLM

LLM:
  ChatGLMLLM:
    api_key: xxxxxxxxxxxxxxx.xxxxxx
```

Start by running the minimal configuration, then read the configuration instructions in [`../main/xiaozhi-server/config.yaml`](../main/xiaozhi-server/config.yaml).

For example, to change models, update the settings under `selected_module`.

<a id="model-files"></a>
## Model Files

The default ASR model for speech-to-text is `SenseVoiceSmall`. Since the model is large, you must download it separately. Place the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either download source below.

- Option 1: Download [SenseVoiceSmall from ModelScope](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt).
- Option 2: Download [SenseVoiceSmall from Baidu Netdisk](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna). Extraction code:
  `qvna`

<a id="verify-the-running-status"></a>
## Verify the Running Status

Logs similar to the following indicate that the service started successfully:

```
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-OTA endpoint:           http://192.168.4.123:8003/xiaozhi/ota/
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-Vision analysis endpoint:      http://192.168.4.123:8003/mcp/vision/explain
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-WebSocket address:     ws://192.168.4.123:8000/xiaozhi/v1/
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-=======The address above uses the WebSocket protocol; do not open it in a browser=======
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-To test WebSocket, start the digital-human module and use the browser-based interactive test
250427 13:04:20[0.9.8_00000000000000][__main__]-INFO-=============================================================
```

When running the project from source, the logs normally show your endpoint addresses.
With Docker, however, the addresses shown in the logs are not the actual endpoint addresses.

The correct way to determine your endpoints is to use your computer's LAN IP address.
For example, if your computer's LAN IP is `192.168.1.25`, your WebSocket endpoint is `ws://192.168.1.25:8000/xiaozhi/v1/` and your OTA endpoint is `http://192.168.1.25:8003/xiaozhi/ota/`.

You will need these addresses later when you build the ESP32 firmware.

You can now configure your ESP32 device. Either build the ESP32 firmware yourself or use firmware compiled by Xia Ge, version 1.6.1 or later.

1. [Build your own ESP32 firmware](firmware-build.md).

2. [Configure a custom server with firmware compiled by Xia Ge](firmware-setting.md).

# Frequently Asked Questions
Here are some frequently asked questions:

1. [Why does Xiaozhi recognize my speech as Korean, Japanese, or English?](./FAQ.md)<br/>
2. [Why does "TTS task error: file not found" appear?](./FAQ.md)<br/>
3. [Why does TTS often fail or time out?](./FAQ.md)<br/>
4. [Why can I connect to my self-hosted server over Wi-Fi but not over 4G?](./FAQ.md)<br/>
5. [How can I improve Xiaozhi's response time?](./FAQ.md)<br/>
6. [Why does Xiaozhi interrupt me when I speak slowly or pause?](./FAQ.md)<br/>
## Deployment Guides
1. [Automatically pull the latest code, build, and start the project](./dev-ops-integration.md)<br/>
2. [Deploy the MQTT gateway to enable MQTT+UDP](./mqtt-gateway-integration.md)<br/>
3. [Integrate with Nginx](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/issues/791)<br/>
## Extension Guides
1. [Enable phone number registration in the control panel](./ali-sms-integration.md)<br/>
2. [Integrate Home Assistant for smart home control](./homeassistant-integration.md)<br/>
3. [Enable vision models for object recognition from photos](./mcp-vision-integration.md)<br/>
4. [Deploy an MCP endpoint](./mcp-endpoint-enable.md)<br/>
5. [Connect to an MCP endpoint](./mcp-endpoint-integration.md)<br/>
6. [Enable voiceprint recognition](./voiceprint-integration.md)<br/>
7. [Configure news sources for the news plugin](./newsnow_plugin_config.md)<br/>
8. [Use the weather plugin](./weather-integration.md)<br/>
## Voice Cloning and Local Speech Deployment Guides
1. [Clone a voice in the control panel](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [Deploy and integrate local index-tts](./index-stream-integration.md)<br/>
3. [Deploy and integrate local fish-speech](./fish-speech-integration.md)<br/>
4. [Deploy and integrate local PaddleSpeech](./paddlespeech-deploy.md)<br/>
## Performance Testing Guides
1. [Test the speed of each component](./performance_tester.md)<br/>
2. [View regularly published test results](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>
