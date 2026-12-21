import json
import copy
from aiohttp import web
from config.logger import setup_logging
from core.api.base_handler import BaseHandler
from core.utils.util import get_vision_url, is_valid_image_file
from core.utils.vllm import create_instance
from config.config_loader import get_private_config_from_api
from core.utils.auth import AuthToken
import base64
from typing import Tuple, Optional
from plugins_func.register import Action

TAG = __name__

# Set the maximum file size to 5 MB.
MAX_FILE_SIZE = 5 * 1024 * 1024


class VisionHandler(BaseHandler):
    def __init__(self, config: dict):
        super().__init__(config)
        # Initialization authentication tool
        self.auth = AuthToken(config["server"]["auth_key"])

    def _create_error_response(self, message: str) -> dict:
        """Create a uniform error response format"""
        return {"success": False, "message": message}

    def _verify_auth_token(self, request) -> Tuple[bool, Optional[str]]:
        """Authenticationtoken"""
        # Test Mode: Allow specific test tokens or skip validation
        auth_header = request.headers.get("Authorization", "")
        client_id = request.headers.get("Client-Id", "")

        # Allow testing client to skip authentication
        if client_id == "web_test_client":
            device_id = request.headers.get("Device-Id", "test_device")
            return True, device_id

        if not auth_header.startswith("Bearer "):
            return False, None

        token = auth_header[7:]  #Remove"Bearer "Prefix
        return self.auth.verify_token(token)

    async def handle_post(self, request):
        """Process MCP Vision POST Request"""
        response = None  #InitializeresponseVariables
        try:
            # Authenticationtoken
            is_valid, token_device_id = self._verify_auth_token(request)
            if not is_valid:
                response = web.Response(
                    text=json.dumps(
                        self._create_error_response("Invalid authenticationtokenortokenExpired")
                    ),
                    content_type="application/json",
                    status=401,
                )
                return response

            # Read the device ID from the request headers.
            device_id = request.headers.get("Device-Id", "")
            client_id = request.headers.get("Client-Id", "")
            if device_id != token_device_id:
                raise ValueError("EquipmentIDwithtokenNot Match")
            # Parsingmultipart/form-dataRequest
            reader = await request.multipart()

            # ReadquestionFields
            question_field = await reader.next()
            if question_field is None:
                raise ValueError("Missing problem field")
            question = await question_field.text()
            self.logger.bind(tag=TAG).debug(f"Question: {question}")

            # Read photo files
            image_field = await reader.next()
            if image_field is None:
                raise ValueError("Image file missing")

            # Read photo data
            image_data = await image_field.read()
            if not image_data:
                raise ValueError("Photo data is empty")

            # Check File Size
            if len(image_data) > MAX_FILE_SIZE:
                raise ValueError(
                    f"Image exceeds the maximum allowed size of {MAX_FILE_SIZE/1024/1024} MB"
                )

            # Check File Format
            if not is_valid_image_file(image_data):
                raise ValueError(
                    "Unsupported file format, upload a valid photo file (support)JPEG、PNG、GIF、BMP、TIFF、WEBPFormat)"
                )

            # Convert Picture tobase64Encode
            image_base64 = base64.b64encode(image_data).decode("utf-8")

            # If the brain console is turned on, get the model configuration from the brain console.
            current_config = copy.deepcopy(self.config)
            read_config_from_api = current_config.get("read_config_from_api", False)
            if read_config_from_api:
                current_config = await get_private_config_from_api(
                    current_config,
                    device_id,
                    client_id,
                )

            select_vllm_module = current_config["selected_module"].get("VLLM")
            if not select_vllm_module:
                raise ValueError("You have not set the default visual analysis module")

            vllm_type = (
                select_vllm_module
                if "type" not in current_config["VLLM"][select_vllm_module]
                else current_config["VLLM"][select_vllm_module]["type"]
            )

            if not vllm_type:
                raise ValueError(f"Unable to findVLLMModule-specific suppliers{vllm_type}")

            vllm = create_instance(
                vllm_type, current_config["VLLM"][select_vllm_module]
            )

            result = vllm.response(question, image_base64)

            return_json = {
                "success": True,
                "action": Action.RESPONSE.name,
                "response": result,
            }

            response = web.Response(
                text=json.dumps(return_json, separators=(",", ":")),
                content_type="application/json",
            )
        except ValueError as e:
            self.logger.bind(tag=TAG).error(f"MCP Vision POSTRequest abnormal.: {e}")
            return_json = self._create_error_response(str(e))
            response = web.Response(
                text=json.dumps(return_json, separators=(",", ":")),
                content_type="application/json",
            )
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"MCP Vision POSTRequest abnormal.: {e}")
            return_json = self._create_error_response("Error while processing request")
            response = web.Response(
                text=json.dumps(return_json, separators=(",", ":")),
                content_type="application/json",
            )
        finally:
            if response:
                self._add_cors_headers(response)
            return response

    async def handle_get(self, request):
        """Process MCP Vision GET Request"""
        try:
            vision_explain = get_vision_url(self.config)
            if vision_explain and len(vision_explain) > 0 and "null" != vision_explain:
                message = (
                    f"MCP vision endpoint is available. Vision analysis URL: {vision_explain}"
                )
            else:
                message = "MCP vision endpoint is unavailable. Set server.vision_explain in data/.config.yaml."

            response = web.Response(text=message, content_type="text/plain")
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"MCP Vision GETRequest abnormal.: {e}")
            return_json = self._create_error_response("Internal server error")
            response = web.Response(
                text=json.dumps(return_json, separators=(",", ":")),
                content_type="application/json",
            )
        finally:
            self._add_cors_headers(response)
            return response
