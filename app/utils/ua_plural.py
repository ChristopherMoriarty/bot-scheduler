"""Ukrainian plural formatting helpers."""


def format_ua_count(count: int, *, one: str, few: str, many: str) -> str:
    """
    Format a count with Ukrainian plural templates.

    Templates must contain ``{count}``.
    """
    mod10 = count % 10
    mod100 = count % 100
    if mod10 == 1 and mod100 != 11:  # noqa: PLR2004
        return one.format(count=count)
    if 2 <= mod10 <= 4 and not 12 <= mod100 <= 14:  # noqa: PLR2004
        return few.format(count=count)
    return many.format(count=count)
