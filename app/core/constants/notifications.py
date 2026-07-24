"""Ukrainian texts for admin appointment notifications."""

ADMIN_APPOINTMENT_CREATED_TITLE = "🆕 Новий запис #{appointment_id}"
ADMIN_APPOINTMENT_TIME_CHANGED_TITLE = "🕐 Змінено час запису #{appointment_id}"
ADMIN_APPOINTMENT_OFFERS_CHANGED_TITLE = "💅 Змінено послуги запису #{appointment_id}"
ADMIN_APPOINTMENT_OFFERS_AND_TIME_CHANGED_TITLE = "✏️ Змінено послуги та час запису #{appointment_id}"
ADMIN_APPOINTMENT_NOTIFY_BODY = (
    "👤 Клієнт: {name}\n"
    "📱 Телефон: {phone}\n"
    "💬 Примітка: {notes}\n"
    "✈️ Telegram: {telegram}\n"
    "📅 Коли: {slot}\n"
    "⏱ Тривалість: {duration} хв\n"
    "💅 Послуги:\n{offers}"
)
ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME = "id={telegram_id} @{username}"
ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY = "id={telegram_id}"
ADMIN_APPOINTMENT_UNKNOWN = "—"

CLIENT_REMINDER_TITLE = "🔔 Нагадування про запис"
CLIENT_REMINDER_BODY = (
    "Привіт{name_part}!\n"
    "Нагадуємо про ваш запис на <b>{slot}</b>.\n"
    "⏱ Тривалість: ~{duration} хв\n\n"
    "💅 Послуги:\n{offers}\n\n"
    "Чекаємо на вас! Якщо потрібна зміна — напишіть у боті."
)
CLIENT_REMINDER_NAME_PART = ", {name}"
