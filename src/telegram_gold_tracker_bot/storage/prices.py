
import json
from datetime import datetime, timezone, timedelta


LATEST_PRICE_KEY = "gold:latest"
PRICE_HISTORY_KEY = "gold:history"

HISTORY_WINDOW_MINUTES = 60


async def get_latest_price(kv) -> dict | None:
    """Retrieve the latest stored gold price."""

    value = await kv.get(LATEST_PRICE_KEY)

    if value is None:
        return None

    return json.loads(value)


async def get_price_history(kv) -> list:
    """Retrieve stored gold price history."""

    value = await kv.get(PRICE_HISTORY_KEY)

    if value is None:
        return []

    return json.loads(value)


async def save_price_observation(kv, gold_data: dict) -> dict:
    """
    Store the latest complete API response and maintain
    a rolling 60-minute price history.
    """

    now = datetime.now(timezone.utc)

    observation = {
        "data": gold_data,
        "collected_at": now.isoformat(),
    }

    # Store the latest complete API response.
    await kv.put(
        LATEST_PRICE_KEY,
        json.dumps(observation),
    )

    # Retrieve existing history.
    history = await get_price_history(kv)

    # Add the new observation.
    history.append(observation)

    # Remove observations older than 60 minutes.
    cutoff = now - timedelta(minutes=HISTORY_WINDOW_MINUTES)

    history = [
        item for item in history
        if datetime.fromisoformat(item["collected_at"]) >= cutoff
    ]

    # Save updated history.
    await kv.put(
        PRICE_HISTORY_KEY,
        json.dumps(history),
    )

    return observation
