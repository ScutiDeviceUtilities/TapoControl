import pytest
from PySide6.QtCore import QUrl

from web.page import RequestGuard, is_dev
from web.scheme import find_file


@pytest.fixture
def root(tmp_path):
    (tmp_path / "pages" / "assets").mkdir(parents=True)
    (tmp_path / "pages" / "index.html").write_text("page")
    (tmp_path / "pages" / "assets" / "a b.js").write_text("code")
    (tmp_path / "secret.txt").write_text("no")
    (tmp_path / "pages2").mkdir()
    (tmp_path / "pages2" / "x.txt").write_text("no")
    return tmp_path / "pages"


def test_serves_its_own_files(root):
    assert find_file(root, "/index.html").read_text() == "page"
    assert find_file(root, "/assets/a%20b.js").read_text() == "code"


@pytest.mark.parametrize("path", [
    "/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/..%5csecret.txt", "/assets/../../secret.txt",
    "/../pages2/x.txt", "/C:/Windows/win.ini", "/C%3A%5CWindows%5Cwin.ini", "//server/share/x", "/%00", "/assets", "/",
    "/missing.js",
])
def test_refuses_everything_else(root, path):
    assert find_file(root, path) is None


class Request:
    def __init__(self, url):
        self.url, self.blocked = QUrl(url), None

    def requestUrl(self):
        return self.url

    def block(self, blocked):
        self.blocked = blocked


@pytest.mark.parametrize("url, blocked", [
    ("app://ui/index.html", False), ("data:image/png;base64,AA", False), ("qrc:///x.js", False),
    ("https://example.com/", True), ("http://localhost:26511/", True), ("ws://example.com", True),
    ("file:///C:/Windows/win.ini", True), ("ftp://example.com", True),
])
def test_guard_lets_only_local_requests_through(qt, url, blocked):
    request = Request(url)
    RequestGuard().interceptRequest(request)
    assert request.blocked is blocked


def test_dev_server_is_allowed_only_in_dev():
    dev = "http://localhost:26511"
    assert is_dev(QUrl("ws://localhost:26511/hmr"), dev)
    assert not is_dev(QUrl("http://localhost:26512/"), dev)
    assert not is_dev(QUrl("http://localhost:26511/"), "")
