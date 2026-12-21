import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.handle.textMessageHandlerRegistry import TextMessageHandlerRegistry

TAG = __name__


class TextMessageProcessor:
    """Message Processor Main Category"""

    def __init__(self, registry: TextMessageHandlerRegistry):
        self.registry = registry

    async def process_message(self, conn: "ConnectionHandler", message: str) -> None:
        """Main portal for message processing"""
        try:
            # ParsingJSONMessage
            msg_json = json.loads(message)

            # ProcessJSONMessage
            if isinstance(msg_json, dict):
                message_type = msg_json.get("type")

                # Log
                conn.logger.bind(tag=TAG).info(f"Received {message_type} message: {message}")

                # Get and execute the processor
                handler = self.registry.get_handler(message_type)
                if handler:
                    await handler.handle(conn, msg_json)
                else:
                    conn.logger.bind(tag=TAG).error(f"Received message with unknown type: {message}")
            # Handle integer message payloads.
            elif isinstance(msg_json, int):
                conn.logger.bind(tag=TAG).info(f"Received binary message: {message}")
                await conn.websocket.send(message)

        except json.JSONDecodeError:
            # NotJSONMessage sent directly
            conn.logger.bind(tag=TAG).error(f"Failed to parse message: {message}")
            await conn.websocket.send(message)
