"""The one object the pages can reach: named methods in, replies and events out."""
import inspect
import json
import logging
import math
from collections.abc import Callable
from types import NoneType, UnionType
from typing import Any, Literal, get_args, get_origin

from PySide6.QtCore import QObject, QTimer, Signal, Slot

EVENT_EVERY_MS = 200

log = logging.getLogger(__name__)


class ApiError(Exception):
    """An answer for the page. `code`: bad_request, auth, offline, busy or failed."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class Later:
    """What a method returns when its answer comes after the call. `start` gets the function to call once with
    {"ok": value} or {"error": {"code": ..., "message": ...}}; it must not block."""

    def __init__(self, start: Callable[[Callable[[dict], None]], None]) -> None:
        self.start = start


def fits(value: Any, kind: Any) -> bool:
    """Whether a JSON value matches the annotation of a method argument."""
    if isinstance(kind, UnionType):
        return any(fits(value, part) for part in get_args(kind))
    if get_origin(kind) is Literal:
        return any(type(value) is type(choice) and value == choice for choice in get_args(kind))
    if get_origin(kind) is list:
        return isinstance(value, list) and all(fits(item, get_args(kind)[0]) for item in value)
    if kind is None or kind is NoneType:
        return value is None
    if kind is float:
        return type(value) in (int, float) and math.isfinite(value)
    return type(value) is kind


def checked(method: Callable, args: str) -> dict:
    """The arguments of a call, compared with the signature of the method."""
    bad = ApiError("bad_request", "The app did not understand this request.")
    try:
        values = json.loads(args)
        if not isinstance(values, dict):
            raise bad
        signature = inspect.signature(method)
        signature.bind(**values)
    except (ValueError, TypeError, RecursionError):
        raise bad from None
    if not all(fits(value, signature.parameters[name].annotation) for name, value in values.items()):
        raise bad
    return values


class Bridge(QObject):
    reply = Signal(int, str)
    event = Signal(str)

    def __init__(self, methods: dict[str, Callable], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.methods = methods

    @Slot(int, str, str)
    def call(self, call_id: int, method: str, args: str) -> None:
        def done(answer: dict) -> None:
            self.reply.emit(call_id, json.dumps(answer))

        answer = self._answer(method, args)
        if isinstance(answer, Later):
            answer.start(done)
        else:
            done(answer)

    def _answer(self, name: str, args: str) -> dict | Later:
        try:
            method = self.methods.get(name)
            if method is None:
                raise ApiError("bad_request", "The app does not know this request.")
            value = method(**checked(method, args))
            return value if isinstance(value, Later) else {"ok": value}
        except ApiError as error:
            return {"error": {"code": error.code, "message": str(error)}}
        except Exception:
            log.exception("%s failed", name)
            return {"error": {"code": "failed", "message": "Something went wrong. Try again."}}

    def send(self, name: str, data: Any = None) -> None:
        self.event.emit(json.dumps({"name": name, "data": data}))


class Feed(QObject):
    """Sends the newest value at most five times a second, and only while `active`."""

    def __init__(self, bridge: Bridge, name: str, value: Callable[[], Any], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._bridge = bridge
        self._name = name
        self._value = value
        self._active = False
        self._timer = QTimer(self, interval=EVENT_EVERY_MS, singleShot=True)
        self._timer.timeout.connect(self._send)

    def poke(self) -> None:
        if self._active and not self._timer.isActive():
            self._timer.start()

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.poke()
        else:
            self._timer.stop()

    def _send(self) -> None:
        self._bridge.send(self._name, self._value())
