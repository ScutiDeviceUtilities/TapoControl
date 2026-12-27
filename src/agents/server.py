"""An MCP server inside the app: this computer only, and only with the key."""
import asyncio
import hmac
import json
import logging
import socket
from collections.abc import Callable
from typing import Any

import uvicorn
from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import CallToolResult, ListToolsResult, TextContent, ToolAnnotations
from mcp.types import Tool as McpTool
from PySide6.QtCore import QObject, Signal, Slot
from starlette.responses import PlainTextResponse

from agents.tools import ToolBox, Waiting, input_schema
from web.bridge import ApiError

HOST = "127.0.0.1"
LONGEST_WAIT_S = 25
ASK_EVERY_S = 0.2

log = logging.getLogger(__name__)


class KeyCheck:
    """ASGI wrapper: refuses every request without the key."""

    def __init__(self, app, key: Callable[[], str | None]) -> None:
        self._app = app
        self._key = key

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and not self._allowed(dict(scope["headers"]).get(b"authorization", b"")):
            answer = PlainTextResponse("Wrong or missing key", 401, {"WWW-Authenticate": "Bearer"})
            return await answer(scope, receive, send)
        await self._app(scope, receive, send)

    def _allowed(self, header: bytes) -> bool:
        key = self._key()
        return bool(key) and hmac.compare_digest(header, f"Bearer {key}".encode())


class McpServer(QObject):
    changed = Signal()
    _run_here = Signal(object)

    def __init__(
        self, name: str, instructions: str, box: ToolBox, key: Callable[[], str | None], runner, port: int,
        parent: QObject | None = None,
    ) -> None:
        """`runner` is core.async_runner. `key` is asked on every request, from its thread."""
        super().__init__(parent)
        self.name = name
        self.url = f"http://{HOST}:{port}/mcp"
        self.running = False
        self.error = ""
        self._instructions = instructions
        self._box = box
        self._key = key
        self._runner = runner
        self._port = port
        self._server: uvicorn.Server | None = None
        self._run_here.connect(self._run)

    def follow_switch(self) -> None:
        """Starts or stops the server as the overall switch says."""
        if self._server is not None:
            self._server.should_exit = not self._box.enabled
        elif self._box.enabled:
            self._start()
        self.changed.emit()

    def _start(self) -> None:
        self.error = ""
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # Windows lets another program share a port unless it is taken this way.
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            listener.bind((HOST, self._port))
        except OSError as error:
            listener.close()
            log.error("MCP server: port %s: %s", self._port, error)
            self.error = f"Port {self._port} is used by another program. Close it, then switch this off and on."
            return
        config = uvicorn.Config(
            self._app(), log_config=None, access_log=False, lifespan="on", ws="none", timeout_graceful_shutdown=1,
        )
        self._server = uvicorn.Server(config)
        self.running = True
        self._runner.submit(self._server.serve(sockets=[listener]), self._ended)

    def _ended(self, _result, error: BaseException | None) -> None:
        self._server = None
        self.running = False
        if error:
            log.error("MCP server ended: %r", error)
            self.error = "The MCP server stopped. Switch it off and on."
        elif self._box.enabled:  # switched on again while it was stopping
            self._start()
        self.changed.emit()

    def _app(self):
        server = Server(
            self.name, instructions=self._instructions, on_list_tools=self._list_tools, on_call_tool=self._call_tool,
        )
        app = server.streamable_http_app(
            stateless_http=True, json_response=True, host=HOST,
            # No web page may ask, so no Origin is allowed.
            transport_security=TransportSecuritySettings(
                allowed_hosts=[f"{HOST}:{self._port}", f"localhost:{self._port}"], allowed_origins=[],
            ),
        )
        return KeyCheck(app, self._key)

    # On the server's thread; the app itself is touched only through _on_qt

    async def _list_tools(self, _context, _params) -> ListToolsResult:
        tools = await self._on_qt(self._box.allowed)
        return ListToolsResult(tools=[
            McpTool(
                name=t.name, title=t.title, description=t.description, input_schema=input_schema(t.run),
                annotations=ToolAnnotations(
                    read_only_hint=t.reads, destructive_hint=not t.reads, open_world_hint=False,
                ),
            )
            for t in tools
        ])

    async def _call_tool(self, _context, params) -> CallToolResult:
        try:
            answer = await self._on_qt(lambda: self._box.call(params.name, params.arguments or {}))
            if isinstance(answer, Waiting):
                answer = await self._wait(answer)
        except ApiError as error:
            return CallToolResult(content=[TextContent(type="text", text=str(error))], is_error=True)
        except Exception:
            log.exception("Tool %s failed", params.name)
            return CallToolResult(content=[TextContent(type="text", text="Something went wrong.")], is_error=True)
        text = json.dumps(answer, ensure_ascii=False)
        return CallToolResult(content=[TextContent(type="text", text=text)], structured_content=answer)

    async def _wait(self, waiting: Waiting) -> dict:
        for _ in range(int(LONGEST_WAIT_S / ASK_EVERY_S)):
            if await self._on_qt(waiting.done):
                return await self._on_qt(waiting.result)
            await asyncio.sleep(ASK_EVERY_S)
        raise ApiError("failed", "Sent, but not confirmed in time. Read the state again before you repeat it.")

    async def _on_qt(self, work: Callable[[], Any]) -> Any:
        loop = asyncio.get_running_loop()
        future = loop.create_future()

        def settle(setter: Callable, value: Any) -> None:
            if not future.done():
                setter(value)

        def run() -> None:
            try:
                value, setter = work(), future.set_result
            except Exception as error:
                value, setter = error, future.set_exception
            loop.call_soon_threadsafe(settle, setter, value)

        self._run_here.emit(run)
        return await future

    @Slot(object)
    def _run(self, work: Any) -> None:
        work()
