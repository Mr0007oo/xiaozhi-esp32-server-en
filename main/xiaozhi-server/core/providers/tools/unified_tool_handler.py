"""Unified tool processor"""

import json
from typing import Dict, List, Any, Optional
from config.logger import setup_logging
from plugins_func.loadplugins import auto_import_modules

from .base import ToolType
from plugins_func.register import Action, ActionResponse
from .unified_tool_manager import ToolManager
from .server_plugins import ServerPluginExecutor
from .server_mcp import ServerMCPExecutor
from .device_iot import DeviceIoTExecutor
from .device_mcp import DeviceMCPExecutor
from .mcp_endpoint import MCPEndpointExecutor
from core.handle.sendAudioHandle import send_display_message


class UnifiedToolHandler:
    """Unified tool processor"""

    def __init__(self, conn):
        self.conn = conn
        self.config = conn.config
        self.logger = setup_logging()

        # Create Tool Manager
        self.tool_manager = ToolManager(conn)

        # Create a variety of implementers
        self.server_plugin_executor = ServerPluginExecutor(conn)
        self.server_mcp_executor = ServerMCPExecutor(conn)
        self.device_iot_executor = DeviceIoTExecutor(conn)
        self.device_mcp_executor = DeviceMCPExecutor(conn)
        self.mcp_endpoint_executor = MCPEndpointExecutor(conn)

        # Register Executor
        self.tool_manager.register_executor(
            ToolType.SERVER_PLUGIN, self.server_plugin_executor
        )
        self.tool_manager.register_executor(
            ToolType.SERVER_MCP, self.server_mcp_executor
        )
        self.tool_manager.register_executor(
            ToolType.DEVICE_IOT, self.device_iot_executor
        )
        self.tool_manager.register_executor(
            ToolType.DEVICE_MCP, self.device_mcp_executor
        )
        self.tool_manager.register_executor(
            ToolType.MCP_ENDPOINT, self.mcp_endpoint_executor
        )

        # Initialization sign
        self.finish_init = False

    async def _initialize(self):
        """Initiation of step"""
        try:
            # Auto-import plugin module
            auto_import_modules("plugins_func.functions")

            # Initialize ServiceMCP
            await self.server_mcp_executor.initialize()

            # Initialize the MCP endpoint
            await self._initialize_mcp_endpoint()

            # InitializeHome Assistant（(if required)
            self._initialize_home_assistant()

            self.finish_init = True
            self.logger.debug("Initiation of unified tool processor completed")

            # Output list of all currently supported tools
            self.current_support_functions()

        except Exception as e:
            self.logger.error(f"Initiation of unified tool processor failed: {e}")

    async def _initialize_mcp_endpoint(self):
        """Initialize the MCP endpoint"""
        try:
            from .mcp_endpoint import connect_mcp_endpoint

            # Get the MCP endpoint URL from configuration
            mcp_endpoint_url = self.config.get("mcp_endpoint", "")

            if (
                mcp_endpoint_url
                and "你的" not in mcp_endpoint_url
                and mcp_endpoint_url != "null"
            ):
                self.logger.info(f"Initializing MCP endpoint: {mcp_endpoint_url}")
                mcp_endpoint_client = await connect_mcp_endpoint(
                    mcp_endpoint_url, self.conn
                )

                if mcp_endpoint_client:
                    # Store the MCP endpoint client on the connection object
                    self.conn.mcp_endpoint_client = mcp_endpoint_client
                    self.logger.info("MCP endpoint initialized successfully")
                else:
                    self.logger.warning("MCPInitialization of endpoints failed")

        except Exception as e:
            self.logger.error(f"Failed to initialize the MCP endpoint: {e}")

    def _initialize_home_assistant(self):
        """InitializeHome AssistantPhrasing"""
        try:
            from plugins_func.functions.hass_init import append_devices_to_prompt

            append_devices_to_prompt(self.conn)
        except ImportError:
            pass  #Ignore import error
        except Exception as e:
            self.logger.error(f"InitializeHome AssistantFailed: {e}")

    def get_functions(self) -> List[Dict[str, Any]]:
        """Function description for getting all tools"""
        return self.tool_manager.get_function_descriptions()

    def current_support_functions(self) -> List[str]:
        """List of functions to get current support"""
        func_names = self.tool_manager.get_supported_tool_names()
        self.logger.info(f"List of currently supported functions: {func_names}")
        return func_names

    def upload_functions_desc(self):
        """Refresh Function Description List"""
        self.tool_manager.refresh_tools()
        self.logger.info("Function description list refreshed")

    def has_tool(self, tool_name: str) -> bool:
        """Check for specified tools"""
        return self.tool_manager.has_tool(tool_name)

    async def handle_llm_function_call(
        self, conn, function_call_data: Dict[str, Any], speaker=None
    ) -> Optional[ActionResponse]:
        """ProcessLLMfunction.speaker: This round of people talking."""
        try:
            # Process multifunctional calls
            if "function_calls" in function_call_data:
                responses = []
                for call in function_call_data["function_calls"]:
                    result = await self.tool_manager.execute_tool(
                        call["name"], call.get("arguments", {}), speaker=speaker
                    )
                    responses.append(result)
                return self._combine_responses(responses)

            # Process a single function call
            function_name = function_call_data["name"]
            arguments = function_call_data.get("arguments", {})

            # IfargumentsIt's a string. Try to resolve toJSON
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments) if arguments else {}
                except json.JSONDecodeError:
                    self.logger.error(f"Could not parse function parameters: {arguments}")
                    return ActionResponse(
                        action=Action.ERROR,
                        response="Could not parse function parameters",
                    )

            self.logger.debug(f"Call Functions: {function_name}, Parameters: {arguments}")

            # Send Tool Call Display to Device
            try:
                await send_display_message(self.conn, f"% {function_name}")
            except Exception as e:
                self.logger.warning(f"Could not close temporary folder: %s: {e}")

            # Execute Tool Call
            result = await self.tool_manager.execute_tool(
                function_name, arguments, speaker=speaker
            )
            return result

        except Exception as e:
            self.logger.error(f"Error processing function call: {e}")
            return ActionResponse(action=Action.ERROR, response=str(e))

    def _combine_responses(self, responses: List[ActionResponse]) -> ActionResponse:
        """Merge multiple function call responses"""
        if not responses:
            return ActionResponse(action=Action.NONE, response="No response")

        # If there is any error, return the first error
        for response in responses:
            if response.action == Action.ERROR:
                return response

        # Merge all successful responses
        contents = []
        responses_text = []

        for response in responses:
            if response.content:
                contents.append(response.content)
            if response.response:
                responses_text.append(response.response)

        # Determine final action type
        final_action = Action.RESPONSE
        for response in responses:
            if response.action == Action.REQLLM:
                final_action = Action.REQLLM
                break

        return ActionResponse(
            action=final_action,
            result="; ".join(contents) if contents else None,
            response="; ".join(responses_text) if responses_text else None,
        )

    async def register_iot_tools(self, descriptors: List[Dict[str, Any]]):
        """RegistrationIoTDevice Tool"""
        self.device_iot_executor.register_iot_tools(descriptors)
        self.tool_manager.refresh_tools()
        self.logger.info(f"Registered.{len(descriptors)}individualIoTTools for equipment")

    def get_tool_statistics(self) -> Dict[str, int]:
        """Access to tool statistics"""
        return self.tool_manager.get_tool_statistics()

    async def cleanup(self):
        """Clearing resources"""
        try:
            await self.server_mcp_executor.cleanup()

            # Clear the MCP endpoint connection
            if (
                hasattr(self.conn, "mcp_endpoint_client")
                and self.conn.mcp_endpoint_client
            ):
                await self.conn.mcp_endpoint_client.close()

            self.logger.info("Toolprocessor cleanup completed")
        except Exception as e:
            self.logger.error(f"Toolprocessor cleanup failed: {e}")
