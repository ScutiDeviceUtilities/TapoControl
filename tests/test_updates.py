import json

import pytest

from web.bridge import ApiError
from web.updates import compared


@pytest.mark.parametrize("current, tag, newer", [
    ("0.1.1", "v0.1.2", True), ("0.1.9", "v0.1.10", True), ("0.1.1", "v0.1.1", False), ("0.2.0", "v0.1.9", False),
])
def test_versions_compare_as_numbers(current, tag, newer):
    assert compared(current, json.dumps({"tag_name": tag}).encode()) == {"latest": tag[1:], "newer": newer}


@pytest.mark.parametrize("answer", [b"", b"[]", b"{}", b'{"tag_name": null}', b'{"tag_name": "nightly"}'])
def test_a_strange_answer_is_told(answer):
    with pytest.raises(ApiError):
        compared("0.1.1", answer)
