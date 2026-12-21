import asyncio
import json
from typing import Dict, Any

from core.handle.textMessageHandler import TextMessageHandler
from core.handle.textMessageType import TextMessageType
from core.providers.tools.device_mcp import handle_mcp_message

TAG = __name__

class ServerTextMessageHandler(TextMessageHandler):
    """MCPMessage Processor"""

    @property
    def message_type(self) -> TextMessageType:
        return TextMessageType.SERVER

    async def handle(self, conn, msg_json: Dict[str, Any]) -> None:
        # If Configure FromAPIIf read, verifysecret
        if not conn.read_config_from_api:
            return
        # AccesspostRequestedsecret
        post_secret = msg_json.get("content", {}).get("secret", "")
        secret = conn.config["manager-api"].get("secret", "")
        # IfsecretIf not matched, return
        if post_secret != secret:
            await conn.websocket.send(
                json.dumps(
                    {
                        "type": "server",
                        "status": "error",
                        "message": "Server key authentication failed",
                    }
                )
            )
            return
        # Dynamic Update Configuration
        if msg_json["action"] == "update_config":
            try:
                # UpdateWebSocketServerConfigure
                if not conn.server:
                    await conn.websocket.send(
                        json.dumps(
                            {
                                "type": "server",
                                "status": "error",
                                "message": "Could not close temporary folder: %s",
                                "content": {"action": "update_config"},
                            }
                        )
                    )
                    return

                if not await conn.server.update_config():
                    await conn.websocket.send(
                        json.dumps(
                            {
                                "type": "server",
                                "status": "error",
                                "message": "Failed to update server configuration",
                                "content": {"action": "update_config"},
                            }
                        )
                    )
                    return

                # Send Successful Response
                await conn.websocket.send(
                    json.dumps(
                        {
                            "type": "server",
                            "status": "success",
                            "message": "Configure update successful",
                            "content": {"action": "update_config"},
                        }
                    )
                )
            except Exception as e:
                conn.logger.bind(tag=TAG).error(f"Update configuration failed: {str(e)}")
                await conn.websocket.send(
                    json.dumps(
                        {
                            "type": "server",
                            "status": "error",
                            "message": f"Update configuration failed: {str(e)}",
                            "content": {"action": "update_config"},
                        }
                    )
                )
        # Restart Server
        elif msg_json["action"] == "restart":
            await conn.handle_restart(msg_json)