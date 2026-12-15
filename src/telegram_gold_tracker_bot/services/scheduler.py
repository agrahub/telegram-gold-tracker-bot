from datetime import datetime, timezone, timedelta
from services.notifications import send_gold_update
from storage.users import get_all_users, update_user


def is_notification_due(user: dict, now: datetime | None = None) -> bool:
    """Check whether a user should receive a gold price notification."""

    if not user.get("monitoring_enabled", False):
        return False

    last_sent_at = user.get("last_sent_at")

    if last_sent_at is None:
        return True

    if now is None:
        now = datetime.now(timezone.utc)

    last_sent = datetime.fromisoformat(last_sent_at)

    interval = timedelta(
        minutes=user.get("interval_minutes", 15)
    )

    return now >= last_sent + interval


async def process_notifications(env) -> dict:
    """Send gold updates to users whose notification interval has elapsed."""

    users = await get_all_users(env.GOLD_TRACKER_KV)

    sent = 0
    skipped = 0
    failed = 0

    now = datetime.now(timezone.utc)

    for user in users:
        if not is_notification_due(user, now):
            skipped += 1
            continue

        chat_id = user["chat_id"]

        try:
            await send_gold_update(env, chat_id)

            await update_user(
                env.GOLD_TRACKER_KV,
                chat_id,
                {"last_sent_at": now.isoformat()},
            )

            sent += 1

        except Exception as error:
            failed += 1
            print(
                f"Notification failed for chat {chat_id}: {error}"
            )

    return {
        "total_users": len(users),
        "sent": sent,
        "skipped": skipped,
        "failed": failed,
    }