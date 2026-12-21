import httpx
from config.logger import setup_logging
from plugins_func.functions.hass_init import initialize_hass_handler
from plugins_func.register import register_function, ToolType, ActionResponse, Action
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler

TAG = __name__
logger = setup_logging()

hass_get_state_function_desc = {
    "type": "function",
    "function": {
        "name": "hass_get_state",
        "description": "AccesshomeassistantThe state of the device,Including query light, color, color temperature,Volume of Media Player,Suspension and continuation of operation of equipment",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Equipment to operateid,homeassistantLee.entity_id",
                }
            },
            "required": ["entity_id"],
        },
    },
}

hass_set_state_function_desc = {
    "type": "function",
    "function": {
        "name": "hass_set_state",
        "description": "SettingshomeassistantThe state of the device,Including switch, switch.,Adjust light, color, color temperature,Adjust the player's volume,Suspension, continuation, silent operation of equipment",
        "parameters": {
            "type": "object",
            "properties": {
                "state": {
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "Action required,Open Device:turn_on,Shutdown of equipment:turn_off,Increase Brightness:brightness_up,Lightened:brightness_down,Set Brightness:brightness_value,Increase Volume:volume_up,Lower Volume:volume_down,Set Volume:volume_set,Set colour temperature:set_kelvin,Set Colour:set_color,Equipment paused:pause,Equipment continues.:continue,Mute/Cancel Mute:volume_mute",
                        },
                        "input": {
                            "type": "integer",
                            "description": "Only set volume,Only when setting brightness,Valid value is1-100,Corresponds to volume and brightness1%-100%",
                        },
                        "is_muted": {
                            "type": "string",
                            "description": "Only if silent operations are set,The value for setting silence istrue,The value for unsitting isfalse",
                        },
                        "rgb_color": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "Only if colour is set,Here's the target color.rgbValue",
                        },
                    },
                    "required": ["type"],
                },
                "entity_id": {
                    "type": "string",
                    "description": "Equipment to operateid,homeassistantLee.entity_id",
                },
            },
            "required": ["state", "entity_id"],
        },
    },
}


@register_function("hass_get_state", hass_get_state_function_desc, ToolType.SYSTEM_CTL)
async def hass_get_state(conn: "ConnectionHandler", entity_id=""):
    try:
        ha_response = await handle_hass_get_state(conn, entity_id)
        return ActionResponse(Action.REQLLM, ha_response, None)
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("AccessHome AssistantState Timeout")
        return ActionResponse(Action.ERROR, "Request timeout", None)
    except Exception as e:
        error_msg = f"ImplementationHome AssistantOperation failed"
        logger.bind(tag=TAG).error(error_msg)
        return ActionResponse(Action.ERROR, error_msg, None)


@register_function("hass_set_state", hass_set_state_function_desc, ToolType.SYSTEM_CTL)
async def hass_set_state(conn: "ConnectionHandler", entity_id="", state=None):
    if state is None:
        state = {}
    try:
        ha_response = await handle_hass_set_state(conn, entity_id, state)
        return ActionResponse(Action.REQLLM, ha_response, None)
    except httpx.TimeoutException:
        logger.bind(tag=TAG).error("SettingsHome AssistantState Timeout")
        return ActionResponse(Action.ERROR, "Request timeout", None)
    except Exception as e:
        error_msg = f"ImplementationHome AssistantOperation failed"
        logger.bind(tag=TAG).error(error_msg)
        return ActionResponse(Action.ERROR, error_msg, None)


async def handle_hass_get_state(conn: "ConnectionHandler", entity_id):
    ha_config = initialize_hass_handler(conn)
    api_key = ha_config.get("api_key")
    base_url = ha_config.get("base_url")
    url = f"{base_url}/api/states/{entity_id}"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
        response = await client.get(url, headers=headers)

    if response.status_code == 200:
        responsetext = "Device Status:" + response.json()["state"] + " "
        logger.bind(tag=TAG).info(f"apiReturn Contents: {response.json()}")

        if "media_title" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "What's playing?:"
                + str(response.json()["attributes"]["media_title"])
                + " "
            )
        volume_level = response.json()["attributes"].get("volume_level")
        if isinstance(volume_level, (int, float)):
            # volume_level Scale 0～1, Conversion to percentage (same) volume_set Yes. 1～100）
            responsetext = responsetext + "Volume is:" + f"{round(volume_level * 100)}%" + " "
        if "color_temp_kelvin" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "The color temperature is...:"
                + str(response.json()["attributes"]["color_temp_kelvin"])
                + " "
            )
        if "rgb_color" in response.json()["attributes"]:
            responsetext = (
                responsetext
                + "rgbThe color is:"
                + str(response.json()["attributes"]["rgb_color"])
                + " "
            )
        brightness = response.json()["attributes"].get("brightness")
        if isinstance(brightness, (int, float)):
            # brightness Scale 0～255, Conversion to percentage (same) brightness_pct Yes. 1～100）, Lights down. 1%
            percent = max(1, round(brightness * 100 / 255)) if brightness > 0 else 0
            responsetext = responsetext + "Brightness:" + f"{percent}%" + " "
        logger.bind(tag=TAG).info(f"Query returns content: {responsetext}")
        return responsetext
    else:
        return f"Toggle Failed, Error Code: {response.status_code}"


async def handle_hass_set_state(conn: "ConnectionHandler", entity_id, state):
    ha_config = initialize_hass_handler(conn)
    api_key = ha_config.get("api_key")
    base_url = ha_config.get("base_url")
    """
    state = { "type":"brightness_up","input":"80","is_muted":"true"}
    """
    domains = entity_id.split(".")
    if len(domains) > 1:
        domain = domains[0]
    else:
        return "Execution failed, wrong deviceid"
    action = ""
    arg = ""
    value = ""
    if state["type"] == "turn_on":
        description = "Device Opened"
        if domain == "cover":
            action = "open_cover"
        elif domain == "vacuum":
            action = "start"
        else:
            action = "turn_on"
    elif state["type"] == "turn_off":
        description = "Device closed"
        if domain == "cover":
            action = "close_cover"
        elif domain == "vacuum":
            action = "stop"
        else:
            action = "turn_off"
    elif state["type"] == "brightness_up":
        description = "The lights are on."
        action = "turn_on"
        arg = "brightness_step_pct"
        value = 10
    elif state["type"] == "brightness_down":
        description = "The lights are dim."
        action = "turn_on"
        arg = "brightness_step_pct"
        value = -10
    elif state["type"] == "brightness_value":
        description = f"Brightness adjusted to{state['input']}"
        action = "turn_on"
        arg = "brightness_pct"
        value = state["input"]
    elif state["type"] == "set_color":
        description = f"Colour adjusted to{state['rgb_color']}"
        action = "turn_on"
        arg = "rgb_color"
        value = state["rgb_color"]
    elif state["type"] == "set_kelvin":
        description = f"Colour temperature adjusted to{state['input']}K"
        action = "turn_on"
        arg = "kelvin"
        value = state["input"]
    elif state["type"] == "volume_up":
        description = "Volume has increased"
        action = state["type"]
    elif state["type"] == "volume_down":
        description = "Volume reduced"
        action = state["type"]
    elif state["type"] == "volume_set":
        description = f"Volume adjusted to{state['input']}"
        action = state["type"]
        arg = "volume_level"
        value = state["input"]
        if state["input"] >= 1:
            value = state["input"] / 100
    elif state["type"] == "volume_mute":
        description = f"Device silent"
        action = state["type"]
        arg = "is_volume_muted"
        value = state["is_muted"]
    elif state["type"] == "pause":
        description = f"Equipment suspended"
        action = state["type"]
        if domain == "media_player":
            action = "media_pause"
        if domain == "cover":
            action = "stop_cover"
        if domain == "vacuum":
            action = "pause"
    elif state["type"] == "continue":
        description = f"Equipment continues."
        if domain == "media_player":
            action = "media_play"
        if domain == "vacuum":
            action = "start"
    else:
        return f"{domain} {state['type']}Function not supported"

    if arg == "":
        data = {
            "entity_id": entity_id,
        }
    else:
        data = {"entity_id": entity_id, arg: value}
    url = f"{base_url}/api/services/{domain}/{action}"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=httpx.Timeout(5.0, connect=3.0)) as client:
        response = await client.post(url, headers=headers, json=data)

    logger.bind(tag=TAG).info(
        f"Set Status:{description},url:{url},return_code:{response.status_code}"
    )
    if response.status_code == 200:
        return description
    else:
        return f"Setup failed, Error Code: {response.status_code}"
