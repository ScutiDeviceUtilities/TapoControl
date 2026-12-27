import json
import logging
from typing import Literal

import pytest

from web.bridge import ApiError, Bridge, Feed


def ask(bridge, method, args="{}"):
    replies = []
    bridge.reply.connect(lambda call_id, text: replies.append((call_id, json.loads(text))))
    bridge.call(7, method, args)
    assert len(replies) == 1 and replies[0][0] == 7
    return replies[0][1]


def sample(count: int, on: bool, price: float, mode: Literal[0, 1], ips: list[str] | None = None) -> dict:
    return {"count": count}


GOOD = {"count": 1, "on": True, "price": 2, "mode": 1}


@pytest.fixture
def bridge(qt):
    return Bridge({"sample": sample})


@pytest.mark.parametrize("extra", [{}, {"ips": None}, {"ips": ["a"]}, {"ips": []}])
def test_good_call(bridge, extra):
    assert ask(bridge, "sample", json.dumps(GOOD | extra)) == {"ok": {"count": 1}}


@pytest.mark.parametrize("args", [
    "", "nonsense", "[]", "null", "[" * 9000, "{}",
    *(json.dumps(GOOD | bad) for bad in (
        {"count": True}, {"count": 1.0}, {"count": "1"}, {"on": 1}, {"price": float("nan")}, {"price": float("inf")},
        {"price": False}, {"mode": 2}, {"mode": True}, {"ips": "a"}, {"ips": [1]}, {"extra": 1},
    )),
])
def test_bad_arguments(bridge, args):
    assert ask(bridge, "sample", args)["error"]["code"] == "bad_request"


@pytest.mark.parametrize("name", ["nope", "", "__class__"])
def test_unknown_method(bridge, name):
    assert ask(bridge, name)["error"]["code"] == "bad_request"


def test_errors_keep_their_text_only_when_meant_for_the_page(qt, caplog):
    def refuse() -> None:
        raise ApiError("auth", "Connect first.")

    def crash() -> None:
        raise RuntimeError("secret detail")

    bridge = Bridge({"refuse": refuse, "crash": crash})
    assert ask(bridge, "refuse") == {"error": {"code": "auth", "message": "Connect first."}}
    with caplog.at_level(logging.ERROR):
        answer = ask(bridge, "crash")
    assert answer["error"]["code"] == "failed" and "secret" not in json.dumps(answer)


def test_feed_joins_quick_changes_and_rests_while_hidden(qt):
    bridge, events = Bridge({}), []
    bridge.event.connect(lambda text: events.append(json.loads(text)))
    feed = Feed(bridge, "state", lambda: 5)
    feed.poke()
    assert not feed._timer.isActive()
    feed.set_active(True)
    for _ in range(5):
        feed.poke()
    feed._timer.timeout.emit()
    assert events == [{"name": "state", "data": 5}]
    feed.set_active(False)
    assert not feed._timer.isActive()
