"""Small helpers for parsing callback payloads."""


def parse_int_suffix(raw: str, *, prefix: str) -> int:
    """Parse integer after a known callback prefix."""
    return int(raw.removeprefix(prefix))


def parse_id_action(raw: str, *, prefix: str) -> tuple[int, str]:
    """Parse `{id}:{action}` payload after a known prefix."""
    payload = raw.removeprefix(prefix)
    appointment_id_raw, action = payload.split(":", maxsplit=1)
    return int(appointment_id_raw), action
