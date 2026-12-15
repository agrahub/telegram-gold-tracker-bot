
from datetime import datetime, timezone

from .kv import get_json, put_json


DEFAULT_INTERVAL_MINUTES = 15
ALLOWED_INTERVALS = [5, 10, 15, 30, 60]


def user_key(chat_id: int | str) -> str:
    """Generate a KV key for a Telegram user."""
    return f"user:{chat_id}"


async def get_user(kv, chat_id: int | str) -> dict | None:
    """Retrieve a registered user."""
    return await get_json(kv, user_key(chat_id))


async def register_user(kv, chat_id: int | str) -> tuple[dict, bool]:
    """
    Register a new user.

    Returns:
        (user_data, is_new_user)
    """

    existing_user = await get_user(kv, chat_id)

    if existing_user is not None:
        return existing_user, False

    now = datetime.now(timezone.utc).isoformat()

    user = {
        "chat_id": chat_id,
        "monitoring_enabled": False,
        "interval_minutes": DEFAULT_INTERVAL_MINUTES,
        "last_sent_at": None,
        "created_at": now,
    }

    await put_json(kv, user_key(chat_id), user)

    return user, True


async def update_user(kv, chat_id: int | str, updates: dict) -> dict:
    """Update an existing user's preferences."""

    user = await get_user(kv, chat_id)

    if user is None:
        raise ValueError(f"User {chat_id} is not registered")

    user.update(updates)

    await put_json(kv, user_key(chat_id), user)

    return user


async def get_all_users(kv) -> list[dict]:
    """Retrieve all registered users from KV."""

    users = []
    cursor = None

    while True:
        options = {"prefix": "user:"}

        if cursor:
            options["cursor"] = cursor

        result = await kv.list(**options)

        for key in result["keys"]:
            user = await get_json(kv, key["name"])

            if user is not None:
                users.append(user)

        if result["list_complete"]:
            break

        cursor = result["cursor"]

    return users


def is_valid_interval(minutes: int) -> bool:
    """Check whether a notification interval is supported."""
    return minutes in ALLOWED_INTERVALS


async def set_user_interval(
    kv,
    chat_id: int | str,
    minutes: int,
) -> dict:
    """Update a user's notification interval."""

    if not is_valid_interval(minutes):
        raise ValueError(
            f"Invalid interval. Allowed values: {ALLOWED_INTERVALS}"
        )

    return await update_user(
        kv,
        chat_id,
        {"interval_minutes": minutes},
    )
