import json
import time
from typing import Dict, Any

from core.handle.textMessageHandler import TextMessageHandler
from core.handle.textMessageType import TextMessageType

TAG = __name__


class PingMessageHandler(TextMessageHandler):
    """PingMessage processor to maintainWebSocketConnection"""

    @property
    def message_type(self) -> TextMessageType:
        return TextMessageType.PING

    async def handle(self, conn, msg_json: Dict[str, Any]) -> None:
        """
        ProcessPINGMessage, sendPONGResponse
        Message format:{"type": "ping"}
        Args:
            conn: WebSocketConnect objects
            msg_json: PINGMessage.JSONData
        """
        # Check if enabled.WebSocketHeart beat function
        enable_websocket_ping = conn.config.get("enable_websocket_ping", False)
        if not enable_websocket_ping:
            conn.logger.debug(f"WebSocket heartbeat is disabled; ignoring PING message.")
            return

        try:
            conn.logger.debug(f"Received PING message; sending PONG response.")
            conn.last_activity_time = time.time() * 1000
            # ConstructPONGReply Message
            pong_message = {
                "type": "pong",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            }

            # SendPONGResponse
            await conn.websocket.send(json.dumps(pong_message))

        except Exception as e:
            conn.logger.error(f"Error processing the PING message: {e}")
