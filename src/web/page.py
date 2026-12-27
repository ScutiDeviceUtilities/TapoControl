"""The browser page, locked to the app's own files."""
import logging

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor

from web.scheme import HOST, SCHEME

LOCAL_SCHEMES = {SCHEME.decode(), "data", "blob", "qrc"}

log = logging.getLogger(__name__)


def is_dev(url: QUrl, dev_url: str) -> bool:
    """`dev_url` is empty except in a source run with --dev."""
    dev = QUrl(dev_url)
    return bool(dev_url) and (url.host(), url.port()) == (dev.host(), dev.port()) and url.scheme() in ("http", "ws")


class RequestGuard(QWebEngineUrlRequestInterceptor):
    def __init__(self, dev_url: str = "", parent=None) -> None:
        super().__init__(parent)
        self._dev_url = dev_url

    def interceptRequest(self, info) -> None:
        url = info.requestUrl()
        info.block(url.scheme() not in LOCAL_SCHEMES and not is_dev(url, self._dev_url))


class AppPage(QWebEnginePage):
    """New windows and downloads need a handler to work in Qt, so without one they are refused."""

    def __init__(self, profile: QWebEngineProfile, dev_url: str = "", parent=None) -> None:
        super().__init__(profile, parent)
        self._dev_url = dev_url

    def acceptNavigationRequest(self, url, _type, _is_main_frame) -> bool:
        return (url.scheme() == SCHEME.decode() and url.host() == HOST) or is_dev(url, self._dev_url)

    def javaScriptConsoleMessage(self, level, message, line, source) -> None:
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            log.error("Page: %s (%s:%s)", message, source, line)
