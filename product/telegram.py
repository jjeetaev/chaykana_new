import html
import os
import requests
from django.conf import settings
from .models import TelegramConfig, Order


STATUS_LABELS = {
    "new": "🆕 Новый",
    "confirmed": "✅ Принят в работу",
    "cooking": "👨‍🍳 Готовится",
    "delivering": "🚗 Передан курьеру",
    "completed": "✔️ Выполнен",
    "cancelled": "❌ Отменен",
}


def get_telegram_credentials():
    config = TelegramConfig.objects.first()
    if config and config.bot_token and config.chat_id:
        return config.bot_token.strip(), config.chat_id.strip(), config.is_active
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "") or os.environ.get("TELEGRAM_CHAT_ID", "")
    return token.strip(), chat_id.strip(), True


def build_order_message(order):
    items_lines = []
    for idx, item in enumerate(order.items.all(), 1):
        items_lines.append(
            f"  {idx}. <b>{html.escape(item.product_title)}</b> × {item.quantity} = <b>{int(item.subtotal)} сом</b>"
        )
    items_block = "\n".join(items_lines) if items_lines else "  (позиции не указаны)"

    status_text = STATUS_LABELS.get(order.status, order.status)
    promo_line = f"\n🎁 <b>Промокод:</b> {html.escape(order.promo_code)} (-{int(order.discount_amount)} сом)" if order.promo_code and order.discount_amount else ""
    tg_line = f"\n💬 <b>Telegram клиента:</b> {html.escape(order.customer_telegram)}" if order.customer_telegram else ""
    comment_line = f"\n📝 <b>Пожелания:</b> {html.escape(order.comment)}" if order.comment else ""
    address_line = (
        f"\n📍 <b>Адрес:</b> {html.escape(order.delivery_address)}"
        if order.delivery_type == "delivery" and order.delivery_address
        else ""
    )

    return (
        f"🍵 <b>НОВЫЙ ЗАКАЗ #{order.id} — ЧАЙХАНА «ПИАЛА»</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 <b>Статус:</b> {status_text}\n"
        f"👤 <b>Гость:</b> {html.escape(order.customer_name)}\n"
        f"📞 <b>Телефон:</b> {html.escape(order.customer_phone)}{tg_line}\n"
        f"🚚 <b>Получение:</b> {html.escape(order.delivery_type_display)}{address_line}\n"
        f"💳 <b>Оплата:</b> {html.escape(order.payment_method_display)}{promo_line}{comment_line}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🍽️ <b>Состав заказа:</b>\n{items_block}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 <b>ИТОГО: {int(order.total_price)} сом</b>"
    )


def build_order_keyboard(order_id):
    return {
        "inline_keyboard": [
            [
                {"text": "✅ Принять", "callback_data": f"order_status:{order_id}:confirmed"},
                {"text": "👨‍🍳 Готовится", "callback_data": f"order_status:{order_id}:cooking"},
            ],
            [
                {"text": "🚗 Курьеру", "callback_data": f"order_status:{order_id}:delivering"},
                {"text": "✔️ Выполнен", "callback_data": f"order_status:{order_id}:completed"},
            ],
            [
                {"text": "❌ Отменить", "callback_data": f"order_status:{order_id}:cancelled"},
            ],
        ]
    }


def send_telegram_order(order):
    bot_token, chat_id, is_active = get_telegram_credentials()
    if not is_active:
        order.telegram_sent = False
        order.telegram_error = "Отправка в Telegram отключена в настройках"
        order.save(update_fields=["telegram_sent", "telegram_error"])
        return False, order.telegram_error

    if not bot_token or not chat_id:
        order.telegram_sent = False
        order.telegram_error = "Не указан токен бота или chat_id"
        order.save(update_fields=["telegram_sent", "telegram_error"])
        return False, order.telegram_error

    text = build_order_message(order)
    keyboard = build_order_keyboard(order.id)
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "reply_markup": keyboard,
            },
            timeout=10,
        )
        data = resp.json()
        if resp.ok and data.get("ok"):
            order.telegram_sent = True
            order.telegram_error = ""
            order.save(update_fields=["telegram_sent", "telegram_error"])
            return True, "Заказ отправлен в Telegram"
        err = data.get("description", f"HTTP {resp.status_code}")
        order.telegram_sent = False
        order.telegram_error = err
        order.save(update_fields=["telegram_sent", "telegram_error"])
        return False, err
    except Exception as exc:
        order.telegram_sent = False
        order.telegram_error = str(exc)
        order.save(update_fields=["telegram_sent", "telegram_error"])
        return False, str(exc)


def handle_telegram_callback(callback_query):
    bot_token, _, _ = get_telegram_credentials()
    cb_id = callback_query.get("id")
    data_str = callback_query.get("data", "")
    message = callback_query.get("message", {})

    if not data_str.startswith("order_status:"):
        return False, "Unknown callback"

    parts = data_str.split(":")
    if len(parts) != 3:
        return False, "Invalid callback format"

    _, order_id_str, new_status = parts
    try:
        order = Order.objects.prefetch_related("items").get(id=int(order_id_str))
    except (Order.DoesNotExist, ValueError):
        return False, "Order not found"

    if new_status not in dict(Order.STATUS_CHOICES):
        return False, "Invalid status"

    order.status = new_status
    order.save(update_fields=["status", "updated_at"])

    if bot_token:
        try:
            if cb_id:
                requests.post(
                    f"https://api.telegram.org/bot{bot_token}/answerCallbackQuery",
                    json={"callback_query_id": cb_id, "text": f"Статус: {STATUS_LABELS.get(new_status, new_status)}"},
                    timeout=5,
                )
            chat = message.get("chat", {}).get("id")
            msg_id = message.get("message_id")
            if chat and msg_id:
                requests.post(
                    f"https://api.telegram.org/bot{bot_token}/editMessageText",
                    json={
                        "chat_id": chat,
                        "message_id": msg_id,
                        "text": build_order_message(order),
                        "parse_mode": "HTML",
                        "reply_markup": build_order_keyboard(order.id),
                    },
                    timeout=5,
                )
        except Exception:
            pass

    return True, f"Order #{order.id} updated to {new_status}"


def test_telegram_connection(bot_token, chat_id):
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": "🍵 <b>Чайхана «Пиала»</b> — связь с Telegram ботом успешно настроена!",
                "parse_mode": "HTML",
            },
            timeout=10,
        )
        data = resp.json()
        if resp.ok and data.get("ok"):
            return True, "Тестовое сообщение отправлено в Telegram!"
        return False, data.get("description", f"Ошибка HTTP {resp.status_code}")
    except Exception as exc:
        return False, str(exc)
