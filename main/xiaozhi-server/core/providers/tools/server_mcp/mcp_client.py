"""ServiceMCPClient"""

from __future__ import annotations

from datetime import timedelta
import asyncio
import os
import shutil
import concurrent.futures
from contextlib import AsyncExitStack
from typing import Optional, List, Dict, Any

import httpx2
from mcp import ClientSession, StdioServerParameters, Implementation
from mcp.types import PaginatedRequestParams
from mcp.client.session import SamplingFnT, ElicitationFnT, ListRootsFnT, LoggingFnT, MessageHandlerFnT
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.dispatcher import ProgressFnT  #mcp 2.x: From mcp.shared.session Move

from config.logger import setup_logging
from core.utils.util import sanitize_tool_name

TAG = __name__

# with mcp SDK Yes. _RELIST_PAGE_CAP Alignment; repeater cursors cannot stop servers that return each time to the new cursor
MAX_TOOL_LIST_PAGES = 100

# Turn page time budget (sec), stay _init_server Yes. 10 Second timeout
TOOL_LIST_TIME_BUDGET = 8.0


class ServerMCPClient:
    """ServiceMCPClient for connection and managementMCPServices"""

    def __init__(self, config: Dict[str, Any]):
        """Initialize ServiceMCPClient

        Args:
            config: MCPService Configuration Dictionary
        """
        self.logger = setup_logging()
        self.config = config

        self._worker_task: Optional[asyncio.Task] = None
        self._init_error: Optional[Exception] = None
        self._ready_evt = asyncio.Event()
        self._shutdown_evt = asyncio.Event()

        self.session: Optional[ClientSession] = None
        self.tools: List = []  #Original Tool Object
        self.tools_dict: Dict[str, Any] = {}
        self.name_mapping: Dict[str, str] = {}
        self.discovery_complete = False

    async def initialize(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """InitializeMCPClient Connection"""
        if self._worker_task:
            return

        self._init_error = None
        self._worker_task = asyncio.create_task(
            self._worker(read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info), name="ServerMCPClientWorker"
        )
        await self._ready_evt.wait()

        # It's not working. _worker_task.done() Adjudication: The drop-and-discussion transfer level is also required. await, The mission was not over.
        if self._init_error is not None:
            raise self._init_error

        self.logger.bind(tag=TAG).info(
            f"ServiceMCPClient connected, Available Tools: {[name for name in self.name_mapping.values()]}"
        )

    async def cleanup(self):
        """ClearMCPClient resources"""
        if not self._worker_task:
            return

        self._shutdown_evt.set()
        try:
            await asyncio.wait_for(self._worker_task, timeout=20)
        except (asyncio.TimeoutError, Exception) as e:
            self.logger.bind(tag=TAG).error(f"ServiceMCPClient close error: {e}")
        finally:
            self._worker_task = None

    def has_tool(self, name: str) -> bool:
        """Check to include specified tools

        Args:
            name: Tool Name

        Returns:
            bool: Whether to include the tool
        """
        return name in self.tools_dict

    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Definition of acquiring all available tools

        Returns:
            List[Dict[str, Any]]: Tool Definition List
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for name, tool in self.tools_dict.items()
        ]

    async def call_tool(self, name: str, arguments: dict, read_timeout_seconds: timedelta | None = None, progress_callback: ProgressFnT | None = None, *, meta: dict[str, Any] | None = None) -> Any:
        """Call specified tool

        Args:
            name: Tool Name
            arguments: Tool parameters
            read_timeout_seconds:
            progress_callback: Progressback Function
            meta:

        Returns:
            Any: Tool implementation results

        Raises:
            RuntimeError: Throw the client when it is not initialized
        """
        if not self.session:
            raise RuntimeError("ServiceMCPClient not initialized")

        # The manager has interpreted the visible name of the model as the original name of the service.
        loop = self._worker_task.get_loop()
        coro = self.session.call_tool(name, arguments=arguments, read_timeout_seconds=read_timeout_seconds, progress_callback=progress_callback, meta=meta)

        if loop is asyncio.get_running_loop():
            return await coro

        fut: concurrent.futures.Future = asyncio.run_coroutine_threadsafe(coro, loop)
        return await asyncio.wrap_future(fut)

    def is_connected(self) -> bool:
        """InspectionMCPClient Connect Normal

        Returns:
            bool: If client is connected and working, returnTrue, Otherwise returnFalse
        """
        # Check if there is a job.
        if self._worker_task is None:
            return False

        # Check whether the job has been completed or cancelled
        if self._worker_task.done():
            return False

        # Check if a session exists
        if self.session is None:
            return False

        # All checks are through.
        return True

    async def _worker(self, read_timeout_seconds: timedelta | None = None,
             sampling_callback: SamplingFnT | None = None,
             elicitation_callback: ElicitationFnT | None = None,
             list_roots_callback: ListRootsFnT | None = None,
             logging_callback: LoggingFnT | None = None,
             message_handler: MessageHandlerFnT | None = None,
             client_info: Implementation | None = None):
        """MCPClient working arrangements"""
        async with AsyncExitStack() as stack:
            try:
                # Create StdioClient
                if "command" in self.config:
                    cmd = (
                        shutil.which("npx")
                        if self.config["command"] == "npx"
                        else self.config["command"]
                    )
                    env = {**os.environ, **self.config.get("env", {})}
                    params = StdioServerParameters(
                        command=cmd,
                        args=self.config.get("args", []),
                        env=env,
                    )
                    stdio_r, stdio_w = await stack.enter_async_context(
                        stdio_client(params)
                    )
                    read_stream, write_stream = stdio_r, stdio_w

                # CreateSSEClient
                elif "url" in self.config:
                    headers = dict(self.config.get("headers", {}))
                    # TODO Compatible with old versions
                    if "API_ACCESS_TOKEN" in self.config:
                        headers["Authorization"] = f"Bearer {self.config['API_ACCESS_TOKEN']}"
                        self.logger.bind(tag=TAG).warning(f"You're using old and outdated configurations. API_ACCESS_TOKEN , Please..mcp_server_settings.jsonGeneralAPI_ACCESS_TOKENSet directly inheadersMedium, For example: 'Authorization': 'Bearer API_ACCESS_TOKEN'")
                   
                    # Based ontransportType selects a different client, default toSSE
                    transport_type = self.config.get("transport", "sse")

                    if transport_type == "streamable-http" or transport_type == "http":
                        # Use Streamable HTTP Transfer
                        # mcp 2.x: headers/timeout Change from http_client Load, output from 3 Form To 2 Division
                        http_client = httpx2.AsyncClient(
                            headers=headers,
                            timeout=httpx2.Timeout(
                                self.config.get("timeout", 30),
                                read=self.config.get("sse_read_timeout", 60 * 5),
                            ),
                        )
                        stack.push_async_callback(http_client.aclose)

                        http_r, http_w = await stack.enter_async_context(
                            streamable_http_client(
                                url=self.config["url"],
                                http_client=http_client,
                                terminate_on_close=self.config.get("terminate_on_close", True),
                            )
                        )
                        read_stream, write_stream = http_r, http_w
                    else:
                        # Use traditional SSE Transfer
                        sse_r, sse_w = await stack.enter_async_context(
                            sse_client(
                                url=self.config["url"],
                                headers=headers,
                                timeout=self.config.get("timeout", 5),
                                sse_read_timeout=self.config.get("sse_read_timeout", 60 * 5)
                            )
                        )
                        read_stream, write_stream = sse_r, sse_w

                else:
                    raise ValueError("MCPClient configuration must contain'command'or'url'")

                self.session = await stack.enter_async_context(
                    ClientSession(
                        read_stream=read_stream,
                        write_stream=write_stream,
                        read_timeout_seconds=read_timeout_seconds,
                        sampling_callback=sampling_callback,
                        elicitation_callback=elicitation_callback,
                        list_roots_callback=list_roots_callback,
                        logging_callback=logging_callback,
                        message_handler=message_handler,
                        client_info=client_info
                    )
                )
                await self.session.initialize()

                # Press nextCursor Unified registration after full partial page
                self.tools = []
                self.discovery_complete = False
                cursor = None
                seen_cursors = set()
                loop = asyncio.get_running_loop()
                deadline = loop.time() + TOOL_LIST_TIME_BUDGET
                for _ in range(MAX_TOOL_LIST_PAGES):
                    params = (PaginatedRequestParams(cursor=cursor)
                              if cursor else None)
                    page = await self.session.list_tools(params=params)
                    self.tools.extend(page.tools)
                    cursor = page.next_cursor
                    # Empty CursorNone or ""）It means no next page.
                    if not cursor:
                        self.discovery_complete = True
                        break
                    if cursor in seen_cursors:
                        # Cursor return rings indicate that the server page break is problematic, cut but keep the retrieved page
                        self.logger.bind(tag=TAG).warning(
                            f"MCPTool List returns a duplicate cursor, Press acquired {len(self.tools)} Tool registration"
                        )
                        break
                    seen_cursors.add(cursor)
                    if loop.time() >= deadline:
                        self.logger.bind(tag=TAG).warning(
                            f"MCPTool List Overwrite {TOOL_LIST_TIME_BUDGET:g} sec, "
                            f"Press acquired {len(self.tools)} Tool registration"
                        )
                        break
                else:
                    self.logger.bind(tag=TAG).warning(
                        f"MCPTool List More {MAX_TOOL_LIST_PAGES} Page, Interrupted, "
                        f"Together {len(self.tools)} A tool"
                    )
                for t in self.tools:
                    sanitized = sanitize_tool_name(t.name)
                    self.tools_dict[sanitized] = t
                    self.name_mapping[sanitized] = t.name

                self._ready_evt.set()

                # Hanging up to close
                await self._shutdown_evt.wait()

            except Exception as e:
                self.logger.bind(tag=TAG).error(f"ServiceMCPClient working process error: {e}")
                # I'm not sure what I'm talking about.initialize() It's a field to judge success or failure.
                self._init_error = e
                self._ready_evt.set()
                raise
