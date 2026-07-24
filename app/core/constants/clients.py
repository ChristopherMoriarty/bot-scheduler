"""Ukrainian texts for admin clients list."""

ADMIN_CLIENTS_TITLE = "<b>👥 Клієнти</b>"
ADMIN_CLIENTS_EMPTY = "Клієнтів поки немає."
ADMIN_CLIENTS_BUTTON = "{name} · {count_label}"
ADMIN_CLIENTS_UNKNOWN_NAME = "Без імені"
ADMIN_CLIENTS_PAGE_PREV = "‹ Назад"
ADMIN_CLIENTS_PAGE_NEXT = "Далі ›"
ADMIN_CLIENTS_BACK = "‹ До клієнтів"
ADMIN_CLIENTS_PER_PAGE = 10
ADMIN_CLIENTS_NOT_FOUND = "Клієнта не знайдено."
ADMIN_CLIENTS_OFFLINE_TELEGRAM = "офлайн (без Telegram)"
ADMIN_CLIENTS_NO_APPOINTMENTS = "немає"
ADMIN_CLIENTS_DETAILS = (
    "<b>👤 Клієнт</b>\n"
    "Імʼя: {name}\n"
    "📱 Телефон: {phone}\n"
    "💬 Примітка: {notes}\n"
    "✈️ Telegram: {telegram}\n"
    "📝 Записів: {count_label}\n\n"
    "<b>Найближчі записи:</b>\n{upcoming}\n\n"
    "<b>Минулі записи:</b>\n{past}"
)
ADMIN_CLIENTS_APPOINTMENT_LINE = "• {slot} — {offers} · {price} грн"

ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX = "adm_clients_page:"
ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX = "adm_client:"
ADMIN_CLIENTS_BACK_CALLBACK = "adm_clients_back"
