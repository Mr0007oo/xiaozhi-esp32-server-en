"""Service Plugin Tool Executor"""

import asyncio
import functools
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from ..base import ToolType, ToolDefinition, ToolExecutor
from plugins_func.register import all_function_registry, module_func_map, Action, ActionResponse

# Plugin specific thread pool: not needed asyncio Default poolDNS Analysis, AnalysisASR、initialize_modules It's all used.
# Avoids slow plug-in to drag down all the co-ordinates after filling the default pool DNS Parsing and connecting.
_PLUGIN_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="plugin")


class ServerPluginExecutor(ToolExecutor):
    """Service Plugin Tool Executor"""

    def __init__(self, conn: "ConnectionHandler"):
        self.conn = conn
        self.config = conn.config

    async def execute(
        self, conn: "ConnectionHandler", tool_name: str, arguments: Dict[str, Any], speaker=None
    ) -> ActionResponse:
        """Execute Service Plugin Tool"""
        func_item = all_function_registry.get(tool_name)
        if not func_item:
            return ActionResponse(
                action=Action.NOTFOUND, response=f"Plugin Functions {tool_name} does not exist"
            )

        try:
            # Determine how to call according to the type of tool
            func_type = getattr(func_item, "type", None)
            if func_type is not None and func_type.code in [3, 4, 5]:
                # CHANGE_SYS_PROMPT, SYSTEM_CTL, IOT_CTL (Yes.connParameters)
                call = functools.partial(func_item.func, conn, **arguments)
            else:  #WAIT I can't.conn（Ham type No Plugin specified)
                call = functools.partial(func_item.func, **arguments)

            if asyncio.iscoroutinefunction(func_item.func):
                result = await call()
            else:
                # Sync function in loop Direct execution on a linear basis would block the entire cycle of events and place a dedicated thread pool.
                result = await asyncio.get_running_loop().run_in_executor(_PLUGIN_POOL, call)
                # Compatible Synchronization returns the way the program is written
                if asyncio.iscoroutine(result):
                    result = await result

            return result

        except Exception as e:
            return ActionResponse(
                action=Action.ERROR,
                response=str(e),
            )

    def _expand_plugin_names(self, config_functions):
        """Expands the plugin name at the module level to a specific function name.

        A single module can register multiple functions with @register_function.
        If a module name (file name) is used in the configuration, it needs to be expanded to a list of specific functions.
        """
        if not isinstance(config_functions, list):
            try:
                config_functions = list(config_functions)
            except TypeError:
                return []

        expanded = []
        for name in config_functions:
            if name in module_func_map:
                # module name, expand to all registration functions under this module First Name
                expanded.extend(module_func_map[name])
            elif name in all_function_registry:
                # Accurate Match Function Name, Keep Directly
                expanded.append(name)
            else:
                # Unknown name, retain original value (possibly) MCP or other tools)
                expanded.append(name)
        return expanded

    def _get_plugin_description(self, func_name):
        """Retrieving the description of the plugin function gives preference to the exact matching function name, followed by the matching module name."""
        plugins = self.config.get("plugins", {})
        # Accurate Match Function Name
        if func_name in plugins:
            return plugins[func_name].get("description", "")
        # Pass. module_func_map Reverse Find Module Name
        for module_name, func_names in module_func_map.items():
            if func_name in func_names and module_name in plugins:
                return plugins[module_name].get("description", "")
        return ""

    def get_tools(self) -> Dict[str, ToolDefinition]:
        """Access all registered service-end plugins"""
        tools = {}

        # Get the necessary functions
        necessary_functions = ["handle_exit_intent", "get_lunar"]

        # Fetching functions in the configuration
        config_functions = self.config["Intent"][
            self.config["selected_module"]["Intent"]
        ].get("functions", [])

        # Expand the module-level plugin name to a specific function name (dip-down mechanism)
        config_functions = self._expand_plugin_names(config_functions)

        # Merge all required functions
        all_required_functions = list(set(necessary_functions + config_functions))

        for func_name in all_required_functions:
            func_item = all_function_registry.get(func_name)
            if func_item:
                # Fetch description from function registration (support for double-layer search of module and function names)
                fun_description = self._get_plugin_description(func_name)
                if fun_description is not None and len(fun_description) > 0:
                    if "function" in func_item.description and isinstance(
                        func_item.description["function"], dict
                    ):
                        func_item.description["function"][
                            "description"
                        ] = fun_description

                # Public information plugin: update information source description according to configuration
                if func_name == "get_news_from_newsnow":
                    self._init_news_source_description(func_item, func_name)

                tools[func_name] = ToolDefinition(
                    name=func_name,
                    description=func_item.description,
                    tool_type=ToolType.SERVER_PLUGIN,
                )

        return tools

    def has_tool(self, tool_name: str) -> bool:
        """Check for a specified service-end plugin tool"""
        return tool_name in all_function_registry

    def _init_news_source_description(self, func_item, func_name):
        """Parameter description based on configuration of initialised news tool"""
        news_sources = (
            self.config.get("plugins", {})
            .get(func_name, {})
            .get("news_sources", "")
        )
        if not news_sources:
            news_sources = "News.;It's hot.;Associated Press"
        sources_str = news_sources.replace(";", "、")
        try:
            func_item.description["function"]["parameters"]["properties"]["source"][
                "description"
            ] = f"Standard Chinese name of source, For example:{sources_str}Wait..Optional Parameters, Use default source if not available"
        except (KeyError, TypeError):
            pass
