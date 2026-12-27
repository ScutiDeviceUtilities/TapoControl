from core.messages import energy_error


def test_energy_errors_explain_failure():
    assert "timed out" in energy_error(TimeoutError("raw transport details"))
    assert "unreachable" in energy_error(ConnectionError("raw transport details"))
    assert "raw transport details" in energy_error(ValueError("raw transport details"))
