import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
TAG = __name__


async def handleAbortMessage(conn: "ConnectionHandler", from_device: bool = True):
    """Deal with breaking news.from_device=True: Equipment information, possibly late, for residual determination;
    False: Service self-interrupted (AEC、Front barge-in）, Direct effect based on current status.
    """
    conn.logger.bind(tag=TAG).info("Abort message received")

    # Residual determination:abort Number of reporting rounds attributed toaudio_flow_control["sentence_id"]）This post is part of our special coverage Syria Protests 2011.
    # Not Available client_is_speaking（Since the start of the new round True）, The cost is that the real interruption of the reflection period can be abandoned.
    if from_device:
        playing_turn = getattr(conn, "audio_flow_control", {}).get("sentence_id")
        if playing_turn is not None and playing_turn != conn.sentence_id:
            return

    # Set to break state, it's automatically interrupted.llm、ttsTasks
    conn.close_after_chat = False
    conn.client_abort = True
    conn.clear_queues()
    # Interrupt client speaking state
    await conn.websocket.send(
        json.dumps({"type": "tts", "state": "stop", "session_id": conn.session_id})
    )
    conn.clearSpeakStatus()
    conn.logger.bind(tag=TAG).info("Abort message received-end")
