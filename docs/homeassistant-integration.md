# Xiaozhi ESP32 Open-Source Server and Home Assistant Integration Guide

[TOC]

-----

## Introduction

This guide explains how to integrate ESP32 devices with Home Assistant.

## Prerequisites

- `HomeAssistant` is installed and configured.
- The model used in this guide is the free ChatGLM, which supports function calls.

## Before You Begin (Required)

### 1. Find the Home Assistant Network Address

Open your Home Assistant network address in a browser. For example, if the HA address is 192.168.4.7 and the port is the default 8123, open:

```
http://192.168.4.7:8123
```

> To find the HA IP address manually (**only if xiaozhi-esp32-server and HA are on the same network, such as the same Wi-Fi network**):
>
> 1. Open the Home Assistant frontend.
>
> 2. Click **Settings** → **System** → **Network** in the lower-left corner.
>
> 3. Scroll to the bottom to the `Home Assistant website` section. Under `local network`, click the `eye` button to view the current IP address (such as `192.168.1.10`) and network interface. Click `copy link` to copy the address.
>
>    ![image-20250504051716417](images/image-ha-integration-01.png)

Alternatively, if you have configured a directly accessible Home Assistant OAuth address, you can open it in a browser:

```
http://homeassistant.local:8123
```

### 2. Get an Access Token from `Home Assistant`

Sign in to `Home Assistant`, click `Profile` from the avatar in the lower-left corner, then open the `Security` tab. Scroll down to `Long-Lived Access Tokens`, generate an API key, and copy it somewhere safe. The key is shown only once and is needed for the methods below. Tip: save the generated QR code image so you can scan it later to retrieve the API key.

## Method 1: Community-Contributed Home Assistant Controls

### Overview

- If you add devices later, you must manually restart the `xiaozhi-esp32-server` to update the device information. **Important.**

- Make sure you have integrated `Xiaomi Home` into Home Assistant and imported your Xiaomi Home devices into `HomeAssistant`.

- Make sure the `xiaozhi-esp32-server` control panel is working.

- In this example, the `xiaozhi-esp32-server` control panel and `HomeAssistant` run on the same machine but use different ports. The version is `0.3.10`.

  ```
  http://192.168.4.7:8002
  ```


### Configuration Steps

#### 1. Sign in to `HomeAssistant` and Make a List of Devices to Control

Sign in to `HomeAssistant`, click `Settings` in the lower-left corner, open `Devices & Services`, and then click `Entities` at the top.

Search the entities for a switch you want to control. When the results appear, click one to open its switch interface.

Try turning the switch on and off. If it responds, it is connected correctly.

Next, click the settings button on the switch panel to find its `entity ID`.

Use a text editor to create an entry in this format:

Location + English comma + device name + English comma + `entity ID` + English semicolon

For example, if you are at the office and have a toy lamp with the entity ID `switch.cuco_cn_460494544_cp1_on_p_2_1`, add this entry:

```
Office,Toy Lamp,switch.cuco_cn_460494544_cp1_on_p_2_1;
```

If you want to control two lights, the final list might look like this:

```
Office,Toy Lamp,switch.cuco_cn_460494544_cp1_on_p_2_1;
Office,Desk Lamp,switch.iot_cn_831898993_socn1_on_p_2_1;
```

Save this text, which we will refer to as the "device list"; you will need it later.

#### 2. Sign in to the `Control Panel`

![image-20250504051716417](images/image-ha-integration-06.png)

Sign in to the `control panel` with an administrator account. Under `Agent Management`, find your agent and click `Configure Role`.

Set intent recognition to `External LLM Intent Recognition` or `LLM Function Calling`. An `Edit Functions` button will appear on the right. Click it to open the `Function Management` dialog.

In the `Function Management` dialog, select `Home Assistant Device Status Query` and `Home Assistant Device Status Update`.

After selecting them, click `Home Assistant Device Status Query` under `Selected Functions`, then configure your `HomeAssistant` address, access token, and device list in `Parameter Configuration`.

When finished, click `Save Configuration`. The `Function Management` dialog closes; then save the agent configuration.

After saving, wake the device to use the controls.

#### 3. Wake the Device and Control It

Try saying, "Turn on the XXX light," to the ESP32.

## Method 2: Use the Home Assistant Voice Assistant as an LLM Tool

### Overview

- This method has one major drawback: **you cannot use the `function_call` plugin features from the Xiaozhi open-source ecosystem**, because Home Assistant takes over intent recognition when used as Xiaozhi's LLM tool. However, **you get the native Home Assistant control experience without changing Xiaozhi's chat capabilities**. If this limitation is a concern, use [Method 3](#method-3-use-home-assistant-mcp-service-recommended), which is also supported by Home Assistant and provides access to more of its features.

### Configuration Steps

#### 1. Configure the Home Assistant LLM Voice Assistant

**Configure the Home Assistant voice assistant or LLM tool beforehand.**

#### 2. Get the Home Assistant Voice Assistant Agent ID

1. Open Home Assistant and click `Developer Tools` on the left.
2. In `Developer Tools`, click the `Actions` tab (step 1 in the illustration). In the `Action` selector, find or enter `conversation.process` and select `Conversation: Process` (step 2 in the illustration).

![image-20250504043539343](images/image-ha-integration-02.png)

3. Check the `Agent` option. In the enabled `Conversation Agent` field, select the voice assistant configured in Step 1. In the example, the assistant is named `ZhipuAi`.

![image-20250504043854760](images/image-ha-integration-03.png)

4. After selecting it, click `Switch to YAML mode` at the lower-left of the form.

![image-20250504043951126](images/image-ha-integration-04.png)

5. Copy the `agent-id` value. For example, the value shown here is `01JP2DYMBDF7F4ZA2DMCF2AGX2` (for reference only).

![image-20250504044046466](images/image-ha-integration-05.png)

6. Open `config.yaml` for the Xiaozhi open-source server, `xiaozhi-esp32-server`. Under the LLM configuration, find Home Assistant and set its network address, API key, and the `agent_id` you just retrieved.
7. In `config.yaml`, set `LLM` under `selected_module` to `HomeAssistant` and `Intent` to `nointent`.
8. Restart the Xiaozhi open-source server, `xiaozhi-esp32-server`, to use it.

<a id="method-3-use-home-assistant-mcp-service-recommended"></a>
## Method 3: Use the Home Assistant MCP Service (Recommended)

### Overview

- First integrate the Home Assistant [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/).

- Like Method 2, this is an official Home Assistant solution. Unlike Method 2, it lets you use community-contributed plugins from the Xiaozhi open-source server, `xiaozhi-esp32-server`, and any LLM that supports function calls.

### Configuration Steps

#### 1. Install the Home Assistant MCP Integration

Integration website: [Model Context Protocol Server](https://www.home-assistant.io/integrations/mcp_server/).

Alternatively, follow these manual steps:

> - Go to **[Settings > Devices & Services](https://my.home-assistant.io/redirect/integrations)** in Home Assistant.
>
> - In the lower-right corner, select **[Add Integration](https://my.home-assistant.io/redirect/config_flow_start?domain=mcp_server)**.
>
> - Select **Model Context Protocol Server** from the list.
>
> - Follow the on-screen instructions to complete setup.

#### 2. Configure MCP Settings for the Xiaozhi Open-Source Server

Open the `data` directory and find `.mcp_server_settings.json`.

If `.mcp_server_settings.json` is missing from `data`:
- Copy `mcp_server_settings.json` from the root of the `xiaozhi-server` directory into `data` and rename it to `.mcp_server_settings.json`.
- Or [download this file](https://github.com/Mr0007oo/xiaozhi-esp32-server-en/blob/main/main/xiaozhi-server/mcp_server_settings.json) into `data` and rename it to `.mcp_server_settings.json`.


Edit this entry under `"mcpServers"`:

```json
"Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://YOUR_HA_HOST/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "YOUR_API_ACCESS_TOKEN"
      }
},
```

Notes:

1. **Replace the configuration values:**
   - Replace `YOUR_HA_HOST` in `args` with your HA server address. If the address already includes `http://` or `https://` (for example, `http://192.168.1.101:8123`), enter only `192.168.1.101:8123`.
   - Replace `YOUR_API_ACCESS_TOKEN` for `API_ACCESS_TOKEN` under `env` with the API key you obtained earlier.
2. **If this is the last entry in `"mcpServers"`, remove the trailing comma `,`** to avoid a parsing error.

**The final configuration should look like this:**

```json
 "mcpServers": {
    "Home Assistant": {
      "command": "mcp-proxy",
      "args": [
        "http://192.168.1.101:8123/mcp_server/sse"
      ],
      "env": {
        "API_ACCESS_TOKEN": "abcd.efghi.jkl"
      }
    }
  }
```

#### 3. Configure the Xiaozhi Open-Source Server

1. **Choose an LLM that supports `function_call` as Xiaozhi's chat assistant (do not select Home Assistant as the LLM tool).** This guide uses the free ChatGLM, which supports function calls but may be unstable at times. For better reliability, use `DoubaoLLM` with the model name `doubao-1-5-pro-32k-250115`.

2. Open `config.yaml` for the Xiaozhi open-source server, `xiaozhi-esp32-server`, configure your LLM, and set `Intent` to `function_call` under `selected_module`.

3. Restart the Xiaozhi open-source server, `xiaozhi-esp32-server`, to use the integration.