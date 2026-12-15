
import json

from workers import fetch


TELEGRAM_API_URL = "https://api.telegram.org"


async def send_message(
    bot_token: str,
    chat_id: int | str,
    text: str,
) -> dict:
    """Send a Telegram text message to a chat."""

    response = await fetch(
        f"{TELEGRAM_API_URL}/bot{bot_token}/sendMessage",
        method="POST",
        headers={"Content-Type": "application/json"},
        body=json.dumps({
            "chat_id": chat_id,
            "text": text,
        }),
    )

    result = await response.json()

    if not response.ok or not result.get("ok"):
        raise RuntimeError(
            result.get("description", "Telegram API request failed")
        )

    return result
