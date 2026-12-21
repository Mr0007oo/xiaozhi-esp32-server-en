"""Unified Tool Manager"""

from typing import Dict, List, Optional, Any
from config.logger import setup_logging
from plugins_func.register import Action, ActionResponse
from .base import ToolType, ToolDefinition, ToolExecutor


class ToolManager:
    """Harmonize tool managers and manage all types of tools"""

    def __init__(self, conn):
        self.conn = conn
        self.logger = setup_logging()
        self.executors: Dict[ToolType, ToolExecutor] = {}
        self._cached_tools: Optional[Dict[str, ToolDefinition]] = None
        self._cached_function_descriptions: Optional[List[Dict[str, Any]]] = None

    def register_executor(self, tool_type: ToolType, executor: ToolExecutor):
        """Registration Tool Executor"""
        self.executors[tool_type] = executor
        self._invalidate_cache()
        self.logger.debug(f"Registration Tool Executor: {tool_type.value}")

    def _invalidate_cache(self):
        """Disable Cache"""
        self._cached_tools = None
        self._cached_function_descriptions = None

    def get_all_tools(self) -> Dict[str, ToolDefinition]:
        """Get all tools to define"""
        if self._cached_tools is not None:
            return self._cached_tools

        all_tools = {}
        for tool_type, executor in self.executors.items():
            try:
                tools = executor.get_tools()
                for name, definition in tools.items():
                    if name in all_tools:
                        self.logger.warning(f"Tool Name Conflict: {name}")
                    all_tools[name] = definition
            except Exception as e:
                self.logger.error(f"Access{tool_type.value}Error while using tool: {e}")

        self._cached_tools = all_tools
        return all_tools

    def get_function_descriptions(self) -> List[Dict[str, Any]]:
        """Retrieving function descriptions for all tools (OpenAIFormat)

        Returns a light copy of the cache to prevent the caller from changing the contamination cache in situ.
        """
        if self._cached_function_descriptions is not None:
            return list(self._cached_function_descriptions)

        descriptions = []
        tools = self.get_all_tools()
        for tool_definition in tools.values():
            descriptions.append(tool_definition.description)

        self._cached_function_descriptions = descriptions
        return list(descriptions)

    def has_tool(self, tool_name: str) -> bool:
        """Check for a specified tool"""
        tools = self.get_all_tools()
        return tool_name in tools

    def get_tool_type(self, tool_name: str) -> Optional[ToolType]:
        """Type of acquisition tool"""
        tools = self.get_all_tools()
        tool_def = tools.get(tool_name)
        return tool_def.tool_type if tool_def else None

    async def execute_tool(
        self, tool_name: str, arguments: Dict[str, Any], speaker=None
    ) -> ActionResponse:
        """Implementation tool calls.speaker: This round of people talking."""
        try:
            # Find Tool Type
            tool_type = self.get_tool_type(tool_name)
            if not tool_type:
                return ActionResponse(
                    action=Action.NOTFOUND,
                    response=f"Tools {tool_name} does not exist",
                )

            # Get corresponding implementers
            executor = self.executors.get(tool_type)
            if not executor:
                return ActionResponse(
                    action=Action.ERROR,
                    response=f"Tool Type {tool_type.value} Executor not registered",
                )

            # Implementation tool
            self.logger.info(f"Implementation tool: {tool_name}, Parameters: {arguments}")
            result = await executor.execute(self.conn, tool_name, arguments, speaker=speaker)
            self.logger.debug(f"Tool implementation results: {result}")
            return result

        except Exception as e:
            self.logger.error(f"Implementation tool {tool_name} Error: {e}")
            return ActionResponse(action=Action.ERROR, response=str(e))

    def get_supported_tool_names(self) -> List[str]:
        """The name of the tool to get all support"""
        tools = self.get_all_tools()
        return list(tools.keys())

    def refresh_tools(self):
        """Refresh Tool Cache"""
        self._invalidate_cache()
        self.logger.debug("Tool cache refreshed")

    def get_tool_statistics(self) -> Dict[str, int]:
        """Access to tool statistics"""
        stats = {}
        for tool_type, executor in self.executors.items():
            try:
                tools = executor.get_tools()
                stats[tool_type.value] = len(tools)
            except Exception as e:
                self.logger.error(f"Access{tool_type.value}Error while measuring tools: {e}")
                stats[tool_type.value] = 0
        return stats
