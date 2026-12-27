"""Serves the built pages at app://ui/ without a web server."""
from pathlib import Path
from urllib.parse import unquote

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QUrl
from PySide6.QtWebEngineCore import QWebEngineUrlRequestJob, QWebEngineUrlScheme, QWebEngineUrlSchemeHandler

SCHEME = b"app"
HOST = "ui"
INDEX_URL = f"{SCHEME.decode()}://{HOST}/index.html"

# Not `mimetypes`: on Windows it reads the registry, where any program can change the type of .js.
TYPES = {
    ".html": b"text/html", ".js": b"text/javascript", ".css": b"text/css", ".json": b"application/json",
    ".svg": b"image/svg+xml", ".png": b"image/png", ".ico": b"image/x-icon", ".woff2": b"font/woff2",
}


def register_scheme() -> None:
    """Call before QApplication exists."""
    scheme = QWebEngineUrlScheme(SCHEME)
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    scheme.setFlags(QWebEngineUrlScheme.Flag.SecureScheme | QWebEngineUrlScheme.Flag.CorsEnabled)
    QWebEngineUrlScheme.registerScheme(scheme)


def find_file(root: Path, path: str) -> Path | None:
    """The file for an encoded address path; None when it is missing or outside `root`."""
    root = root.resolve()
    try:
        file = (root / unquote(path).lstrip("/\\")).resolve()
        return file if file.is_relative_to(root) and file.is_file() else None
    except (OSError, ValueError):
        return None


class FileHandler(QWebEngineUrlSchemeHandler):
    def __init__(self, root: Path, parent=None) -> None:
        super().__init__(parent)
        self._root = root

    def requestStarted(self, job: QWebEngineUrlRequestJob) -> None:
        url = job.requestUrl()
        if job.requestMethod() != b"GET" or url.host() != HOST:
            return job.fail(QWebEngineUrlRequestJob.Error.RequestDenied)
        file = find_file(self._root, url.path(QUrl.ComponentFormattingOption.FullyEncoded))
        try:
            data = file.read_bytes() if file else None
        except OSError:
            data = None
        if data is None:
            return job.fail(QWebEngineUrlRequestJob.Error.UrlNotFound)
        buffer = QBuffer(job)  # the job owns it, so it lives as long as the answer
        buffer.setData(QByteArray(data))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        job.reply(TYPES.get(file.suffix.lower(), b"application/octet-stream"), buffer)
