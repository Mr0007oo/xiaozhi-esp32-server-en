# Deployment Architecture
![See the full-module architecture diagram](../docs/images/deploy2.png)
<a id="option-1-run-all-modules-with-docker"></a>
# Option 1: Run All Modules with Docker
Starting with version `0.8.2`, the Docker image released for this project supports only `x86` architecture. To deploy on an `arm64` CPU, follow [this guide](docker-build.md) to build an `arm64` image locally.

## Quick start with the repository Compose file

The repository root [`docker-compose.yml`](../docker-compose.yml) runs the server, control panel/API, MySQL, and Redis. To use it:

1. Copy `.env.example` to `.env` and set a unique `MYSQL_ROOT_PASSWORD`.
2. Create `data` and `models/SenseVoiceSmall` directories beside the Compose file. Download the SenseVoiceSmall `model.pt` into `models/SenseVoiceSmall` if using local speech recognition.
3. Copy `main/xiaozhi-server/config_from_api.yaml` to `data/.config.yaml` and configure `manager-api.url` to `http://web:8002/xiaozhi`.
4. Start the stack with `docker compose up -d`, then register the first user in the control panel.
5. In Parameter Management, copy the `server.secret` value into `manager-api.secret` in `data/.config.yaml`, then restart the server with `docker compose restart server`.

The control panel is available at `http://localhost:8002`; the device WebSocket and HTTP services use ports 8000 and 8003. The web/API container connects to MySQL and Redis over the internal Compose network; neither database is published to the host.

## 1. Install Docker

If Docker is not installed on your computer, follow this [Docker installation guide](https://www.runoob.com/docker/ubuntu-docker-install.html).

There are two ways to install all modules with Docker. You can [use the setup script](./Deployment_all.md#11-setup-script) (created by [@VanillaNahida](https://github.com/VanillaNahida)); it automatically downloads the required files and configuration. Alternatively, you can set everything up from scratch using [manual deployment](./Deployment_all.md#12-manual-deployment).



<a id="11-setup-script"></a>
### 1.1 Setup Script
For a simpler deployment, see the [video tutorial](https://www.bilibili.com/video/BV17bbvzHExd/). The written instructions follow:
> [!NOTE]  
> Currently, one-click deployment is supported only on Ubuntu servers. Other systems have not been tested and may have unexpected issues.

Connect to the server using SSH and run the following script as root:
```bash
sudo bash -c "$(wget -qO- https://ghfast.top/https://raw.githubusercontent.com/Mr0007oo/xiaozhi-esp32-server-en/main/docker-setup.sh)"
```

The script automatically:
> 1. Installs Docker
> 2. Configures a registry mirror
> 3. Downloads/pulls the images
> 4. Downloads the speech recognition model
> 5. Guides you through server configuration
>

After the script completes and you perform the basic configuration, follow the three essential steps in [4. Run the Program](#4-run-the-program) and [5. Restart xiaozhi-esp32-server](#5-restart-xiaozhi-esp32-server). Once those three settings are complete, the service is ready to use.

<a id="12-manual-deployment"></a>
### 1.2 Manual Deployment

#### 1.2.1 Create Directories

After installation, choose a directory for this project's configuration files. For example, create a directory named `xiaozhi-server`.

Inside `xiaozhi-server`, create `data` and `models` directories, then create a `SenseVoiceSmall` directory inside `models`.

The final directory structure should look like this:

```
xiaozhi-server
  ├─ data
  ├─ models
     ├─ SenseVoiceSmall
```

#### 1.2.2 Download the Speech Recognition Model

The default ASR model for speech-to-text is `SenseVoiceSmall`. Since the model is large, you must download it separately. Place the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either download source below.

- Option 1: Download [SenseVoiceSmall from ModelScope](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt).
- Option 2: Download [SenseVoiceSmall from Baidu Netdisk](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna). Extraction code:
  `qvna`


#### 1.2.3 Download the Configuration Files

Download these two configuration files from the project repository: `docker-compose_all.yaml` and `config_from_api.yaml`.

##### 1.2.3.1 Download `docker-compose_all.yaml`

Open [this link](../main/xiaozhi-server/docker-compose_all.yml) in a browser.

On the right side of the page, find the `RAW` button and the download icon beside it. Click the download icon to download `docker-compose_all.yml` into your `xiaozhi-server` directory.

Alternatively, run `wget https://raw.githubusercontent.com/Mr0007oo/xiaozhi-esp32-server-en/refs/heads/main/main/xiaozhi-server/docker-compose_all.yml` to download it.

After downloading it, return to this guide and continue.

##### 1.2.3.2 Download `config_from_api.yaml`

Open [this link](../main/xiaozhi-server/config_from_api.yaml) in a browser.

On the right side of the page, find the `RAW` button and the download icon beside it. Click the download icon to download `config_from_api.yaml` into the `data` directory under `xiaozhi-server`, then rename the file to `.config.yaml`.

Alternatively, run `wget https://raw.githubusercontent.com/Mr0007oo/xiaozhi-esp32-server-en/refs/heads/main/main/xiaozhi-server/config_from_api.yaml` to download and save it.

After downloading the configuration file, verify that the contents of `xiaozhi-server` look like this:

```
xiaozhi-server
  ├─ docker-compose_all.yml
  ├─ data
    ├─ .config.yaml
  ├─ models
     ├─ SenseVoiceSmall
       ├─ model.pt
```

If your directory structure matches the example above, continue. Otherwise, check whether you missed a step.

## 2. Back Up Data

If you have previously run the control panel and it contains your API keys, copy the important data out of it first. The upgrade process may overwrite existing data.

## 3. Remove Old Images and Containers
Open a terminal or command prompt, change to your `xiaozhi-server` directory, and run:

```
docker compose -f docker-compose_all.yml down

docker stop xiaozhi-esp32-server
docker rm xiaozhi-esp32-server

docker stop xiaozhi-esp32-server-web
docker rm xiaozhi-esp32-server-web

docker stop xiaozhi-esp32-server-db
docker rm xiaozhi-esp32-server-db

docker stop xiaozhi-esp32-server-redis
docker rm xiaozhi-esp32-server-redis

docker rmi ghcr.io/mr0007oo/xiaozhi-esp32-server-en:server_latest
docker rmi ghcr.io/mr0007oo/xiaozhi-esp32-server-en:web_latest
```

<a id="4-run-the-program"></a>
## 4. Run the Program
Run the following command to start the new containers:

```
docker compose -f docker-compose_all.yml up -d
```

Then run the following command to view the logs:

```
docker logs -f xiaozhi-esp32-server-web
```

The following output indicates that the `control panel` started successfully:

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

At this point, only the `control panel` is running. If `xiaozhi-esp32-server` reports an error on port 8000, ignore it for now.

Open the `control panel` in a browser at http://127.0.0.1:8002 and register the first user. This first user is the super administrator; all subsequent users are regular users. Regular users can bind devices and configure agents, while the super administrator can manage models, users, and parameters.

Next, complete three important tasks:

### Important Task 1

Sign in to the control panel as the super administrator. In the top menu, open `Parameter Management` and find the first entry, whose parameter code is `server.secret`. Copy its value from `Parameter Value`.

The `server.secret` value is important: it allows the `Server` to connect to `manager-api`. A new random `server.secret` is generated each time the manager module is deployed from scratch.

After copying the `Parameter Value`, open `.config.yaml` in the `data` directory under `xiaozhi-server`. It should look like this:

```
manager-api:
  url:  http://127.0.0.1:8002/xiaozhi
  secret: your-server.secret-value
```
1. Copy the `Parameter Value` for `server.secret` from the `control panel` into the `secret` field in `.config.yaml`.

2. Since this is a Docker deployment, change `url` to `http://xiaozhi-esp32-server-web:8002/xiaozhi`.

3. Since this is a Docker deployment, change `url` to `http://xiaozhi-esp32-server-web:8002/xiaozhi`.

4. Since this is a Docker deployment, change `url` to `http://xiaozhi-esp32-server-web:8002/xiaozhi`.

The result should look like this:
```
manager-api:
  url: http://xiaozhi-esp32-server-web:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

After saving, continue with Important Task 2.

### Important Task 2

Sign in to the control panel as the super administrator. In the top menu, open `Model Configuration`, then click `Large Language Models` in the left sidebar. Find the first entry, `Zhipu AI`, and click `Edit`.
In the dialog, enter the API key for your `Zhipu AI` account in the `API Key` field, then save.

<a id="5-restart-xiaozhi-esp32-server"></a>
## 5. Restart `xiaozhi-esp32-server`

Open a terminal or command prompt and run:
```
docker restart xiaozhi-esp32-server
docker logs -f xiaozhi-esp32-server
```
Logs similar to the following indicate that the Server started successfully:

```
25-02-23 12:01:09[core.websocket_server] - INFO - WebSocket address:      ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======The address above uses the WebSocket protocol; do not open it in a browser=======
25-02-23 12:01:09[core.websocket_server] - INFO - To test WebSocket, start the digital-human module and use the browser-based interactive test
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

For a full-module deployment, you need to configure two important endpoints on the ESP32.

OTA endpoint:
```
http://your-host-LAN-IP:8002/xiaozhi/ota/
```

WebSocket endpoint:
```
ws://your-host-IP:8000/xiaozhi/v1/
```

### Important Task 3

Sign in to the control panel as the super administrator. In the top menu, open `Parameter Management`, find the `server.websocket` parameter, and enter your `WebSocket endpoint`.

Find the `server.ota` parameter and enter your `OTA endpoint`.

You can now configure your ESP32 device. Either build the ESP32 firmware yourself or use firmware compiled by Xia Ge, version 1.6.1 or later.

1. [Build your own ESP32 firmware](firmware-build.md).

2. [Configure a custom server with firmware compiled by Xia Ge](firmware-setting.md).


<a id="option-2-run-all-modules-from-source"></a>
# Option 2: Run All Modules from Source

## 1. Install MySQL

If MySQL is already installed locally, create a database named `xiaozhi_esp32_server`.

```sql
CREATE DATABASE xiaozhi_esp32_server CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

If MySQL is not installed, you can run it with Docker:

```
docker run --name xiaozhi-esp32-server-db -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -e MYSQL_DATABASE=xiaozhi_esp32_server -e MYSQL_INITDB_ARGS="--character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci" -e TZ=Asia/Shanghai -d mysql:latest
```

## 2. Install Redis

If Redis is not installed, you can run it with Docker:

```
docker run --name xiaozhi-esp32-server-redis -d -p 6379:6379 redis
```

## 3. Run the `manager-api` Application

3.1 Install JDK 21 and configure the JDK environment variables.

3.2 Install Maven and configure the Maven environment variables.

3.3 Install the Java-related extensions in Visual Studio Code.

3.4 Open the `manager-api` module in Visual Studio Code.

Configure the database connection in `src/main/resources/application-dev.yml`:

```
spring:
  datasource:
    username: root
    password: 123456
```
Configure the Redis connection in `src/main/resources/application-dev.yml`:
```
spring:
    data:
      redis:
        host: localhost
        port: 6379
        password:
        database: 0
```

3.5 Run the main application.

This is a Spring Boot project. To start it, open `Application.java` and run the `Main` method.

```
File path:
src/main/java/xiaozhi/AdminApplication.java
```

The following output indicates that `manager-api` started successfully:

```
2025-xx-xx 22:11:12.445 [main] INFO  c.a.d.s.b.a.DruidDataSourceAutoConfigure - Init DruidDataSource
2025-xx-xx 21:28:53.873 [main] INFO  xiaozhi.AdminApplication - Started AdminApplication in 16.057 seconds (process running for 17.941)
http://localhost:8002/xiaozhi/doc.html
```

## 4. Run the `manager-web` Application

4.1 Install Node.js.

4.2 Open the `manager-web` module in Visual Studio Code.

In a terminal, change to the `manager-web` directory:

```
npm install
```
Then start it:
```
npm run serve
```

If your `manager-api` endpoint is not `http://localhost:8002`, update the URL in `main/manager-web/.env.development` during development.

After the application starts, open the `control panel` in a browser at http://127.0.0.1:8001 and register the first user. This first user is the super administrator; all subsequent users are regular users. Regular users can bind devices and configure agents, while the super administrator can manage models, users, and parameters.


**Important:** After registering, sign in to the control panel as the super administrator. In the top menu, open `Model Configuration`, then click `Large Language Models` in the left sidebar. Find the first entry, `Zhipu AI`, and click `Edit`. In the dialog, enter the API key for your `Zhipu AI` account in the `API Key` field, then save.

**Important:** After registering, sign in to the control panel as the super administrator. In the top menu, open `Model Configuration`, then click `Large Language Models` in the left sidebar. Find the first entry, `Zhipu AI`, and click `Edit`. In the dialog, enter the API key for your `Zhipu AI` account in the `API Key` field, then save.

**Important:** After registering, sign in to the control panel as the super administrator. In the top menu, open `Model Configuration`, then click `Large Language Models` in the left sidebar. Find the first entry, `Zhipu AI`, and click `Edit`. In the dialog, enter the API key for your `Zhipu AI` account in the `API Key` field, then save.

<a id="5-install-the-python-environment"></a>
## 5. Install the Python Environment

This project uses `conda` to manage dependencies. If you cannot install `conda`, install `libopus` and `ffmpeg` for your operating system.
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

## 6. Install Project Dependencies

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

### 7. Download the Speech Recognition Model

The default ASR model for speech-to-text is `SenseVoiceSmall`. Since the model is large, you must download it separately. Place the `model.pt` file in the `models/SenseVoiceSmall` directory. Choose either download source below.

- Option 1: Download [SenseVoiceSmall from ModelScope](https://modelscope.cn/models/iic/SenseVoiceSmall/resolve/master/model.pt).
- Option 2: Download [SenseVoiceSmall from Baidu Netdisk](https://pan.baidu.com/share/init?surl=QlgM58FHhYv1tFnUT_A8Sg&pwd=qvna). Extraction code:
  `qvna`

## 8. Configure the Project

Sign in to the control panel as the super administrator. In the top menu, open `Parameter Management` and find the first entry, whose parameter code is `server.secret`. Copy its value from `Parameter Value`.

The `server.secret` value is important: it allows the `Server` to connect to `manager-api`. A new random `server.secret` is generated each time the manager module is deployed from scratch.

If the `data` directory does not exist in `xiaozhi-server`, create it.
If it does not contain a `.config.yaml` file, copy `config_from_api.yaml` from the `xiaozhi-server` directory into `data` and rename it to `.config.yaml`.

After copying the `Parameter Value`, open `.config.yaml` in the `data` directory under `xiaozhi-server`. It should look like this:

```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: your-server.secret-value
```

Copy the `Parameter Value` for `server.secret` from the `control panel` into the `secret` field in `.config.yaml`.

The result should look like this:
```
manager-api:
  url: http://127.0.0.1:8002/xiaozhi
  secret: 12345678-xxxx-xxxx-xxxx-123456789000
```

## 9. Run the Project

```
# Make sure to run this from the xiaozhi-server directory
conda activate xiaozhi-esp32-server
python app.py
```

Logs similar to the following indicate that the service started successfully:

```
25-02-23 12:01:09[core.websocket_server] - INFO - Server is running at ws://xxx.xx.xx.xx:8000/xiaozhi/v1/
25-02-23 12:01:09[core.websocket_server] - INFO - =======The address above uses the WebSocket protocol; do not open it in a browser=======
25-02-23 12:01:09[core.websocket_server] - INFO - To test WebSocket, start the digital-human module and use the browser-based interactive test
25-02-23 12:01:09[core.websocket_server] - INFO - =======================================================
```

For a full-module deployment, you need to configure two important endpoints.

OTA endpoint:
```
http://your-computer-LAN-IP:8002/xiaozhi/ota/
```

WebSocket endpoint:
```
ws://your-computer-LAN-IP:8000/xiaozhi/v1/
```

Make sure to enter both endpoint addresses in the control panel; they affect the WebSocket address provided to devices and the automatic upgrade feature.

1. Sign in to the control panel as the super administrator. In the top menu, open `Parameter Management`, find the `server.websocket` parameter, and enter your `WebSocket endpoint`.

2. Find the `server.ota` parameter and enter your `OTA endpoint`.


You can now configure your ESP32 device. Either build the ESP32 firmware yourself or use firmware compiled by Xia Ge, version 1.6.1 or later.

1. [Build your own ESP32 firmware](firmware-build.md).

2. [Configure a custom server with firmware compiled by Xia Ge](firmware-setting.md).

# Frequently Asked Questions
Here are some frequently asked questions:

## Frequently Asked Questions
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
7. [Configure news plugin sources](./newsnow_plugin_config.md)<br/>
8. [Use the weather plugin](./weather-integration.md)<br/>
## Voice Cloning and Local Speech Deployment Guides
1. [Clone a voice in the control panel](./huoshan-streamTTS-voice-cloning.md)<br/>
2. [Deploy and integrate local index-tts](./index-stream-integration.md)<br/>
3. [Deploy and integrate local fish-speech](./fish-speech-integration.md)<br/>
4. [Deploy and integrate local PaddleSpeech](./paddlespeech-deploy.md)<br/>
## Performance Testing Guides
1. [Test the speed of each component](./performance_tester.md)<br/>
2. [View regularly published test results](https://github.com/xinnan-tech/xiaozhi-performance-research)<br/>
