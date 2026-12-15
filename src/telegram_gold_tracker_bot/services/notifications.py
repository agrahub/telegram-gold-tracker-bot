
from services.gold import fetch_gold_price
from storage.prices import get_latest_price
from services.telegram import send_message
from utils.formatting import format_gold_price


async def send_gold_update(env, chat_id: int | str) -> dict:
    """Send the latest cached gold price to a Telegram chat."""

    observation = await get_latest_price(
        env.GOLD_TRACKER_KV
    )

    if observation is None:
        raise RuntimeError("No cached gold price available")

    gold_data = observation["data"]

    price = float(gold_data["gram"])
    updated_at = gold_data["updatedAt"]

    message = format_gold_price(price, updated_at)

    result = await send_message(
        env.TELEGRAM_BOT_TOKEN,
        chat_id,
        message,
    )

    return {
        "price_per_gram": price,
        "updated_at": updated_at,
        "collected_at": observation["collected_at"],
        "telegram_result": result,
    }


async def send_welcome_message(env, chat_id: int | str) -> dict:
    """Send a welcome message to a newly registered user."""

    message = (
        "👋 Welcome to Agra Gold Tracker!\n\n"
        "Glad to have you here.\n\n"
        "Track 24K gold prices in Indonesian Rupiah "
        "and receive updates directly through Telegram.\n\n"
        "We're getting your gold tracker ready! 🟡"
    )

    return await send_message(
        env.TELEGRAM_BOT_TOKEN,
        chat_id,
        message,
    )


async def send_goodbye_message(env, chat_id: int | str) -> dict:
    """Send a friendly goodbye message."""

    message = (
        "👋 Thanks for using Agra Gold Tracker!\n\n"
        "Your gold price notifications have been paused.\n\n"
        "Whenever you're ready to track gold prices again, "
        "just come back. We'll be here! 🟡"
    )

    return await send_message(
        env.TELEGRAM_BOT_TOKEN,
        chat_id,
        message,
    )
