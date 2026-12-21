import sys
import uuid
import signal
import asyncio
from aioconsole import ainput
from config.settings import load_config
from config.logger import setup_logging
from core.utils.util import get_local_ip, validate_mcp_endpoint
from core.http_server import SimpleHttpServer
from core.websocket_server import WebSocketServer
from core.utils.util import check_ffmpeg_installed
from core.utils.gc_manager import get_gc_manager
from core.handle.helloHandle import preheat_wakeup_audio_cache

TAG = __name__
logger = setup_logging()


async def wait_for_exit() -> None:
    """
    Blocks until Ctrl-C or SIGTERM is received.
    - Unix: Use add_signal_handler
    - Windows: Dependency KeyboardInterrupt
    """
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    if sys.platform != "win32":  #Unix / macOS
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop_event.set)
        await stop_event.wait()
    else:
        # Windows: await one never-completing future.
        # Let KeyboardInterrupt propagate through asyncio.run so worker threads cannot block process exit.
        try:
            await asyncio.Future()
        except KeyboardInterrupt:  #Ctrl‑C
            pass


async def monitor_stdin():
    """Monitor standard input, consumption back keys."""
    while True:
        await ainput()  #Scramble and wait for input.


async def main():
    check_ffmpeg_installed()
    config = await load_config()

    # auth_key priority: server.auth_key > manager-api.secret > generated value.
    # auth_key is used for JWT authentication, including vision and OTA tokens and WebSocket authentication.
    # Do not expose auth_key in messages.
    auth_key = config["server"].get("auth_key", "")
    
    # Authenticate with auth_key, using manager-api.secret as a fallback.
    if not auth_key or len(auth_key) == 0 or "你" in auth_key:
        auth_key = config.get("manager-api", {}).get("secret", "")
        # Authenticate with the secret; generate one if it is missing or invalid.
        if not auth_key or len(auth_key) == 0 or "你" in auth_key:
            auth_key = str(uuid.uuid4().hex)
    
    config["server"]["auth_key"] = auth_key

    # Add a stdin monitoring task.
    stdin_task = asyncio.create_task(monitor_stdin())

    # Warm the audio encoder cache so the first connection can use it.
    asyncio.create_task(preheat_wakeup_audio_cache())

    # Start the global GC manager (cleanup interval: 5 minutes).
    gc_manager = get_gc_manager(interval_seconds=300)
    await gc_manager.start()

    # Start the WebSocket server.
    ws_server = WebSocketServer(config)
    ws_task = asyncio.create_task(ws_server.start())
    # Start the simple HTTP server.
    ota_server = SimpleHttpServer(config)
    ota_task = asyncio.create_task(ota_server.start())

    read_config_from_api = config.get("read_config_from_api", False)
    port = int(config["server"].get("http_port", 8003))
    if not read_config_from_api:
        logger.bind(tag=TAG).info(
            "OTAThe interface is...\t\thttp://{}:{}/xiaozhi/ota/",
            get_local_ip(),
            port,
        )
    logger.bind(tag=TAG).info(
        "The visual analysis is...\thttp://{}:{}/mcp/vision/explain",
        get_local_ip(),
        port,
    )
    mcp_endpoint = config.get("mcp_endpoint", None)
    if mcp_endpoint is not None and "你" not in mcp_endpoint:
        # Validate the MCP endpoint format.
        if validate_mcp_endpoint(mcp_endpoint):
            logger.bind(tag=TAG).info("mcpThe endpoint is...\t{}", mcp_endpoint)
            # Convert the MCP endpoint URL to a callable endpoint.
            mcp_endpoint = mcp_endpoint.replace("/mcp/", "/call/")
            config["mcp_endpoint"] = mcp_endpoint
        else:
            logger.bind(tag=TAG).error("mcpAccess points are out of line")
            config["mcp_endpoint"] = "Your endpoint. websocketAddress"

    # Configure WebSocket access using secure defaults.
    websocket_port = 8000
    server_config = config.get("server", {})
    if isinstance(server_config, dict):
        websocket_port = int(server_config.get("port", 8000))

    logger.bind(tag=TAG).info(
        "WebsocketAddress.\tws://{}:{}/xiaozhi/v1/",
        get_local_ip(),
        websocket_port,
    )

    logger.bind(tag=TAG).info(
        "=======What's the address?websocketProtocol address, no browser access======="
    )
    logger.bind(tag=TAG).info(
        "If you want to testwebsocketPlease start.digital-humanModules, open browser interactive testing"
    )
    logger.bind(tag=TAG).info(
        "=============================================================\n"
    )

    try:
        await wait_for_exit()  #Block until we get an exit signal.
    except asyncio.CancelledError:
        print("Mission canceled, resources cleared....")
    finally:
        # Stop the global GC manager.
        await gc_manager.stop()

        # Cancel all tasks (critical cleanup).
        stdin_task.cancel()
        ws_task.cancel()
        if ota_task:
            ota_task.cancel()

        # Wait for tasks to finish, with a timeout.
        await asyncio.wait(
            [stdin_task, ws_task, ota_task] if ota_task else [stdin_task, ws_task],
            timeout=3.0,
            return_when=asyncio.ALL_COMPLETED,
        )
        print("The server is closed, the program exits.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Manually interrupted, procedure terminated.")
