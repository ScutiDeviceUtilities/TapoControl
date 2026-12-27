"""Plain sentences for failed plug requests."""


def _detail(error: BaseException) -> str:
    text = str(error).strip()
    return text.splitlines()[0][:160] if text else type(error).__name__


def energy_error(error: BaseException) -> str:
    if isinstance(error, TimeoutError):
        return "The plug timed out. Check its connection and reopen Energy to retry."
    if isinstance(error, ConnectionError):
        return "The plug is unreachable. Check its connection and reopen Energy to retry."
    return f"Energy data is unavailable ({_detail(error)}). Reopen Energy to try again."


def action_error(error: BaseException) -> str:
    """Says what went wrong and what to do next."""
    if isinstance(error, TimeoutError):
        return "A plug did not answer in time. Check that it is on and connected, then try again."
    if isinstance(error, ConnectionError):
        return "A plug could not be reached. Check its connection, then try again."
    return f"Something went wrong ({_detail(error)}). Try again."
