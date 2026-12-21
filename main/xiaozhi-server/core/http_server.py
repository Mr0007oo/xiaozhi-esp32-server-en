import asyncio
from aiohttp import web
from config.logger import setup_logging
from core.api.ota_handler import OTAHandler
from core.api.vision_handler import VisionHandler

TAG = __name__


class SimpleHttpServer:
    def __init__(self, config: dict):
        self.config = config
        self.logger = setup_logging()
        self.ota_handler = OTAHandler(config)
        self.vision_handler = VisionHandler(config)

    def _get_websocket_url(self, local_ip: str, port: int) -> str:
        """AccesswebsocketAddress

        Args:
            local_ip: LocalIPAddress
            port: Port Number

        Returns:
            str: websocketAddress
        """
        server_config = self.config["server"]
        websocket_config = server_config.get("websocket")

        if websocket_config and "你" not in websocket_config:
            return websocket_config
        else:
            return f"ws://{local_ip}:{port}/xiaozhi/v1/"

    async def start(self):
        try:
            server_config = self.config["server"]
            read_config_from_api = self.config.get("read_config_from_api", False)
            host = server_config.get("ip", "0.0.0.0")
            port = int(server_config.get("http_port", 8003))

            if port:
                app = web.Application()

                if read_config_from_api:
                    from core.api.shared_mcp_handler import SharedMcpHandler

                    app.router.add_get('/internal/shared-mcp/catalog', SharedMcpHandler(self.config).get,
                                       allow_head=False)
                else:
                    # If the smart console is not on, it's just a single module running, then it needs to be simple.OTAInterface for distributionwebsocketInterface
                    app.add_routes(
                        [
                            web.get("/xiaozhi/ota/", self.ota_handler.handle_get),
                            web.post("/xiaozhi/ota/", self.ota_handler.handle_post),
                            web.options(
                                "/xiaozhi/ota/", self.ota_handler.handle_options
                            ),
                            # Download interface only data/bin/*.bin Download
                            web.get(
                                "/xiaozhi/ota/download/{filename}",
                                self.ota_handler.handle_download,
                            ),
                            web.options(
                                "/xiaozhi/ota/download/{filename}",
                                self.ota_handler.handle_options,
                            ),
                        ]
                    )
                # Add route
                app.add_routes(
                    [
                        web.get("/mcp/vision/explain", self.vision_handler.handle_get),
                        web.post(
                            "/mcp/vision/explain", self.vision_handler.handle_post
                        ),
                        web.options(
                            "/mcp/vision/explain", self.vision_handler.handle_options
                        ),
                    ]
                )

                # Operation services
                runner = web.AppRunner(app)
                await runner.setup()
                site = web.TCPSite(runner, host, port)
                await site.start()

                # Maintain service running
                while True:
                    await asyncio.sleep(3600)  #Every 1 Check it once in an hour.
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"HTTPServer startup failed: {e}")
            import traceback

            self.logger.bind(tag=TAG).error(f"Error Stack: {traceback.format_exc()}")
            raise
