
from datetime import datetime, timezone, timedelta

from storage.users import ALLOWED_INTERVALS


JAKARTA_TIMEZONE = timezone(timedelta(hours=7))


def format_idr(value: float) -> str:
    """Format a number as Indonesian Rupiah."""
    return f"Rp{value:,.0f}"


def format_wib(timestamp: str) -> str:
    """Convert an ISO timestamp into readable Jakarta time."""
    dt = datetime.fromisoformat(timestamp)
    dt = dt.astimezone(JAKARTA_TIMEZONE)

    return dt.strftime("%d %b %Y, %H:%M WIB")


def format_gold_price(price: float, updated_at: str) -> str:
    """Build a formatted 24K gold price message."""

    return (
        "🟡 GOLD PRICE UPDATE\n\n"
        f"24K Gold: {format_idr(price)} / gram\n\n"
        f"Updated: {format_wib(updated_at)}"
    )


def format_help_message() -> str:
    """Generate the Telegram bot help message."""

    intervals = "\n".join(
        f"• /interval {minutes}"
        for minutes in ALLOWED_INTERVALS
    )

    return (
        "🟡 AGRA GOLD TRACKER — HELP\n\n"
        "Available commands:\n\n"
        "/start - Start gold price monitoring\n"
        "/stop - Stop gold price notifications\n"
        "/help - Show this help message\n\n"
        "⏱ NOTIFICATION INTERVALS\n\n"
        f"{intervals}\n\n"
        "Choose how often you want to receive "
        "gold price updates.\n\n"
        "Gold prices are collected every 5 minutes."
    )
