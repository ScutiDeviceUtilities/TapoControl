"""The bridge methods behind the MCP page."""
import json
import secrets
from collections.abc import Callable
from typing import Any, Literal

from PySide6.QtGui import QGuiApplication

from agents.server import McpServer
from agents.tools import ToolBox
from web.bridge import ApiError


class Key:
    """The secret an agent shows. Kept in memory too, because every request asks for it."""

    def __init__(self, load: Callable[[], str | None], save: Callable[[str], None]) -> None:
        self._load = load
        self._save = save
        self._value: str | None = None

    def read(self) -> str | None:
        if self._value is None:
            self._value = self._load()
        return self._value

    def renew(self) -> str:
        value = secrets.token_urlsafe(32)
        self._save(value)
        self._value = value
        return value


def connect_text(client: str, name: str, url: str, key: str) -> str:
    if client == "claude":
        return f'claude mcp add --transport http --scope user {name} {url} --header "Authorization: Bearer {key}"'
    if client == "codex":
        return f'[mcp_servers.{name}]\nurl = "{url}"\nhttp_headers = {{ Authorization = "Bearer {key}" }}\n'
    entry = {"type": "http", "url": url, "headers": {"Authorization": f"Bearer {key}"}}
    return json.dumps({"mcpServers": {name: entry}}, indent=2)


def mcp_methods(server: McpServer, box: ToolBox, key: Key) -> dict[str, Callable]:
    def state() -> dict:
        return {
            "enabled": box.enabled, "running": server.running, "error": server.error, "url": server.url,
            "categories": box.state(),
        }

    def set_mcp(on: bool) -> None:
        box.set_enabled(on)
        server.follow_switch()

    def set_mcp_category(category: str, on: bool) -> None:
        box.set_category(category, on)
        server.changed.emit()

    def set_mcp_tool(tool: str, on: bool) -> None:
        box.set_tool(tool, on)
        server.changed.emit()

    def saved(work: Callable[[], Any]) -> Any:
        try:
            return work()
        except Exception:
            raise ApiError("failed", "Windows Credential Manager did not answer. Try again.") from None

    def copy_mcp(client: Literal["claude", "codex", "json"]) -> None:
        """The key goes to the clipboard and never to the page."""
        value = saved(key.read) or saved(key.renew)
        QGuiApplication.clipboard().setText(connect_text(client, server.name, server.url, value))

    def new_mcp_key() -> None:
        saved(key.renew)

    return {
        "mcp": state, "set_mcp": set_mcp, "set_mcp_category": set_mcp_category, "set_mcp_tool": set_mcp_tool,
        "copy_mcp": copy_mcp, "new_mcp_key": new_mcp_key,
    }
