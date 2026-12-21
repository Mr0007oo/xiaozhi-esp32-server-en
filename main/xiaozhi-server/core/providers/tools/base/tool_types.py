"""Type definition of tool system"""

from enum import Enum

from dataclasses import dataclass
from typing import Any, Dict, Optional
from plugins_func.register import Action


class ToolType(Enum):
    """Tool type count"""

    SERVER_PLUGIN = "server_plugin"  #Service Plugin
    SERVER_MCP = "server_mcp"  #ServiceMCP
    DEVICE_IOT = "device_iot"  #Device EndIoT
    DEVICE_MCP = "device_mcp"  #Device EndMCP
    MCP_ENDPOINT = "mcp_endpoint"  # MCP endpoint tools


@dataclass
class ToolDefinition:
    """Tool Definition"""

    name: str  #Tool Name
    description: Dict[str, Any]  #Tool DescriptionOpenAIFunction Call Format)
    tool_type: ToolType  #Tool Type
    parameters: Optional[Dict[str, Any]] = None  #Additional parameters
