"""The tools an AI agent may use, and the switches that allow them: all, per category and per tool."""
import inspect
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from types import NoneType, UnionType
from typing import Any, Literal, get_args, get_origin

from web.bridge import ApiError, checked

TYPES = {bool: "boolean", int: "integer", float: "number", str: "string"}


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str  # for the agent
    run: Callable  # typed arguments; returns a dict or Waiting
    reads: bool = False


@dataclass(frozen=True)
class Category:
    id: str
    title: str
    hint: str
    tools: Sequence[Tool]
    on: bool = False  # until the user changes it


@dataclass(frozen=True)
class Waiting:
    """A change that takes time: ask `done` until it is true, then answer with `result`."""

    done: Callable[[], bool]
    result: Callable[[], dict]


def _schema(kind: Any) -> dict:
    if isinstance(kind, UnionType):
        return {"anyOf": [_schema(part) for part in get_args(kind)]}
    if get_origin(kind) is Literal:
        return {"enum": list(get_args(kind))}
    if get_origin(kind) is list:
        return {"type": "array", "items": _schema(get_args(kind)[0])}
    return {"type": "null" if kind in (None, NoneType) else TYPES[kind]}


def input_schema(run: Callable) -> dict:
    parameters = inspect.signature(run).parameters.values()
    return {
        "type": "object",
        "properties": {p.name: _schema(p.annotation) for p in parameters},
        "required": [p.name for p in parameters if p.default is p.empty],
        "additionalProperties": False,
    }


class ToolBox:
    """Use on the Qt thread only."""

    def __init__(self, categories: Sequence[Category], load: Callable[[], str], save: Callable[[str], None]) -> None:
        self.categories = categories
        self._save = save
        try:
            saved = json.loads(load() or "{}")
        except ValueError:
            saved = {}
        saved = saved if isinstance(saved, dict) else {}
        # Only a real `true` or `false` counts, so a broken file never allows a tool.
        self.enabled = saved.get("enabled") is True
        self._categories = self._switches(saved.get("categories"), {c.id: c.on for c in categories})
        self._tools = self._switches(saved.get("tools"), {t.name: True for c in categories for t in c.tools})

    @staticmethod
    def _switches(saved: Any, defaults: dict[str, bool]) -> dict[str, bool]:
        saved = saved if isinstance(saved, dict) else {}
        return {key: saved[key] is True if key in saved else on for key, on in defaults.items()}

    def _store(self) -> None:
        self._save(json.dumps({"enabled": self.enabled, "categories": self._categories, "tools": self._tools}))

    def set_enabled(self, on: bool) -> None:
        self.enabled = on
        self._store()

    def set_category(self, category: str, on: bool) -> None:
        self._set(self._categories, category, on)

    def set_tool(self, tool: str, on: bool) -> None:
        self._set(self._tools, tool, on)

    def _set(self, switches: dict[str, bool], key: str, on: bool) -> None:
        if key not in switches:
            raise ApiError("bad_request", "The app does not know this tool.")
        switches[key] = on
        self._store()

    def state(self) -> list[dict]:
        return [
            {
                "id": c.id, "title": c.title, "hint": c.hint, "on": self._categories[c.id],
                "tools": [{"name": t.name, "title": t.title, "on": self._tools[t.name]} for t in c.tools],
            }
            for c in self.categories
        ]

    def allowed(self) -> list[Tool]:
        if not self.enabled:
            return []
        return [t for c in self.categories if self._categories[c.id] for t in c.tools if self._tools[t.name]]

    def call(self, name: str, arguments: dict) -> dict | Waiting:
        tool = next((t for t in self.allowed() if t.name == name), None)
        if tool is None:
            raise ApiError("bad_request", f"The tool {name} is switched off in the app, or does not exist.")
        try:
            values = checked(tool.run, json.dumps(arguments))
        except ApiError:
            raise ApiError("bad_request", f"Wrong arguments. Expected: {json.dumps(input_schema(tool.run))}") from None
        return tool.run(**values)
