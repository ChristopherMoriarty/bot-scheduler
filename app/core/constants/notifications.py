"""Ukrainian texts for admin appointment notifications."""

ADMIN_APPOINTMENT_CREATED_TITLE = "🆕 Новий запис #{appointment_id}"
ADMIN_APPOINTMENT_TIME_CHANGED_TITLE = "🕐 Змінено час запису #{appointment_id}"
ADMIN_APPOINTMENT_OFFERS_CHANGED_TITLE = "💅 Змінено послуги запису #{appointment_id}"
ADMIN_APPOINTMENT_OFFERS_AND_TIME_CHANGED_TITLE = "✏️ Змінено послуги та час запису #{appointment_id}"
ADMIN_APPOINTMENT_NOTIFY_BODY = (
    "👤 Клієнт: {name}\n"
    "📱 Телефон: {phone}\n"
    "✈️ Telegram: {telegram}\n"
    "📅 Коли: {slot}\n"
    "⏱ Тривалість: {duration} хв\n"
    "💅 Послуги:\n{offers}"
)
ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME = "id={telegram_id} @{username}"
ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY = "id={telegram_id}"
ADMIN_APPOINTMENT_UNKNOWN = "—"
