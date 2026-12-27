"""Asks GitHub whether a newer release exists. It runs only when the user asks, and downloads nothing."""
import json
import logging
import tomllib
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .bridge import ApiError, Later

OWNER = "ScutiDeviceUtilities"
WAIT_MS = 15_000  # the page gives up after 30 s

log = logging.getLogger(__name__)


def app_version(project_file: Path) -> str:
    return tomllib.loads(project_file.read_text(encoding="utf-8"))["project"]["version"]


def _numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def compared(current: str, answer: bytes) -> dict:
    """`answer` is what GitHub says about the newest release."""
    try:
        latest = json.loads(answer)["tag_name"].removeprefix("v")
        return {"latest": latest, "newer": _numbers(latest) > _numbers(current)}
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ApiError("failed", "GitHub sent an answer the app does not understand.") from None


def update_methods(network: QNetworkAccessManager, repo: str, current: str) -> dict[str, Callable]:
    def version() -> str:
        return current

    def ask(done: Callable[[dict], None]) -> None:
        request = QNetworkRequest(QUrl(f"https://api.github.com/repos/{OWNER}/{repo}/releases/latest"))
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, repo)
        request.setTransferTimeout(WAIT_MS)
        reply = network.get(request)

        def finished() -> None:
            reply.deleteLater()
            if reply.error() != QNetworkReply.NetworkError.NoError:
                log.warning("Update check failed: %s", reply.errorString())
                refused = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) is not None
                text = "GitHub refused the check. Try again later." if refused else \
                    "Could not reach GitHub. Check your internet connection, then try again."
                return done({"error": {"code": "offline", "message": text}})
            try:
                done({"ok": compared(current, bytes(reply.readAll().data()))})
            except ApiError as error:
                done({"error": {"code": error.code, "message": str(error)}})

        reply.finished.connect(finished)

    def check_update() -> Later:
        return Later(ask)

    def open_release() -> None:
        if not QDesktopServices.openUrl(QUrl(f"https://github.com/{OWNER}/{repo}/releases/latest")):
            raise ApiError("failed", "Windows could not open your browser.")

    return {"version": version, "check_update": check_update, "open_release": open_release}
