from datetime import date

from app.bot.keyboards.admin_free_slots import (
    format_free_slots_count,
    format_free_slots_day_label,
)


def test_format_free_slots_count_ua_plural() -> None:
    assert format_free_slots_count(1) == "1 вікно"
    assert format_free_slots_count(2) == "2 вікна"
    assert format_free_slots_count(5) == "5 вікон"
    assert format_free_slots_count(11) == "11 вікон"
    assert format_free_slots_count(21) == "21 вікно"


def test_format_free_slots_day_label() -> None:
    today = date(2026, 7, 23)
    assert format_free_slots_day_label(today, today=today) == "📍 Сьогодні"
    assert format_free_slots_day_label(date(2026, 7, 24), today=today) == "➡️ Завтра"
    assert "Пт" in format_free_slots_day_label(date(2026, 7, 24), today=date(2026, 7, 22))
