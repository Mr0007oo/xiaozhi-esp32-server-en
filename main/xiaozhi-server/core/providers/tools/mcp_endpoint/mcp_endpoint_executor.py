"""MCP endpoint tool executor"""

from typing import Dict, Any, Optional
from config.logger import setup_logging
from ..base import ToolType, ToolDefinition, ToolExecutor
from plugins_func.register import Action, ActionResponse
from core.utils.voiceprint_provider import SpeakerIdentification
from .mcp_endpoint_handler import call_mcp_endpoint_tool
from .mcp_endpoint_policy import MCPEndpointPolicyError, load_disabled_tools
from .mcp_speaker import should_forward_speaker, speaker_call_meta

TAG = __name__
logger = setup_logging()


class MCPEndpointExecutor(ToolExecutor):
    """MCP endpoint tool executor"""

    def __init__(self, conn):
        self.conn = conn
        # Load disabled tools for this connection. If loading fails, disable the
        # entire endpoint rather than treating the policy as an empty set.
        # Older management versions may omit the setting; that remains compatible.
        self._policy_failed = False
        try:
            self._disabled_tools = load_disabled_tools(getattr(conn, "config", None))
        except MCPEndpointPolicyError as e:
            self._policy_failed = True
            self._disabled_tools = frozenset()
            logger.bind(tag=TAG).warning(
                f"Failed to load MCP endpoint disable policy; disabling the entire source: {e}"
            )

    def _original_name(self, tool_name: str) -> str:
        """Restore model-visible names to the original tools/list names (disable policy matches original names)."""
        client = getattr(self.conn, "mcp_endpoint_client", None)
        if client is not None:
            return client.name_mapping.get(tool_name, tool_name)
        return tool_name

    def _is_disabled(self, tool_name: str) -> bool:
        if self._policy_failed:
            return True
        return self._original_name(tool_name) in self._disabled_tools

    async def execute(
        self, conn, tool_name: str, arguments: Dict[str, Any], speaker: Optional[SpeakerIdentification] = None
    ) -> ActionResponse:
        """Execute an MCP endpoint tool. speaker identifies the current speaker."""
        # Send tools/call Previous recheck: disabled (including unverifiable strategy) directly intercept
        if self._is_disabled(tool_name):
            return ActionResponse(
                action=Action.NOTFOUND,
                response=f"Tool {tool_name} is disabled; no call was made",
            )

        if not hasattr(conn, "mcp_endpoint_client") or not conn.mcp_endpoint_client:
            return ActionResponse(
                action=Action.ERROR,
                response="MCP endpoint client is not initialized",
            )

        if not await conn.mcp_endpoint_client.is_ready():
            return ActionResponse(
                action=Action.ERROR,
                response="MCP endpoint client is not ready",
            )

        try:
            # Convert parameters to JSON. Speaker identity is sent in _meta, not in the tool arguments.
            import json

            meta = None
            if speaker is not None and should_forward_speaker(
                getattr(conn, "config", None)
            ):
                meta = speaker_call_meta(speaker.speaker_id, speaker.name)

            args_str = json.dumps(arguments) if arguments else "{}"

            # Call the MCP endpoint tool
            result = await call_mcp_endpoint_tool(
                conn.mcp_endpoint_client, tool_name, args_str, meta=meta
            )

            resultJson = None
            if isinstance(result, str):
                try:
                    resultJson = json.loads(result)
                except Exception as e:
                    pass

            # The big visual model goes through twice.LLMProcess
            if (
                resultJson is not None
                and isinstance(resultJson, dict)
                and "action" in resultJson
            ):
                return ActionResponse(
                    action=Action[resultJson["action"]],
                    response=resultJson.get("response", ""),
                )

            return ActionResponse(action=Action.REQLLM, result=str(result))

        except ValueError as e:
            return ActionResponse(action=Action.NOTFOUND, response=str(e))
        except Exception as e:
            return ActionResponse(action=Action.ERROR, response=str(e))

    def get_tools(self) -> Dict[str, ToolDefinition]:
        """Get all enabled MCP endpoint tools"""
        if (
            not hasattr(self.conn, "mcp_endpoint_client")
            or not self.conn.mcp_endpoint_client
        ):
            return {}

        tools = {}
        mcp_tools = self.conn.mcp_endpoint_client.get_available_tools()

        for tool in mcp_tools:
            func_def = tool.get("function", {})
            tool_name = func_def.get("name", "")

            if tool_name and not self._is_disabled(tool_name):
                tools[tool_name] = ToolDefinition(
                    name=tool_name, description=tool, tool_type=ToolType.MCP_ENDPOINT
                )

        return tools

    def has_tool(self, tool_name: str) -> bool:
        """Check whether an MCP endpoint tool exists and is enabled"""
        if (
            not hasattr(self.conn, "mcp_endpoint_client")
            or not self.conn.mcp_endpoint_client
        ):
            return False

        if self._is_disabled(tool_name):
            return False

        return self.conn.mcp_endpoint_client.has_tool(tool_name)
