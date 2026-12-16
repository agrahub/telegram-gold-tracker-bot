import pytest

from telegram_gold_tracker_bot.utils.formatting import (
    format_gold_price,
    format_help_message,
    format_idr,
    format_wib,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (2193458, "Rp2,193,458"),
        (1000, "Rp1,000"),
        (0, "Rp0"),
        (-1000, "Rp-1,000"),
        (2193458.75, "Rp2,193,459"),
    ],
)
def test_format_idr(value: float, expected: str) -> None:
    assert format_idr(value) == expected


@pytest.mark.parametrize(
    ("timestamp", "expected"),
    [
        (
            "2026-12-15T12:00:00+00:00",
            "15 Dec 2026, 19:00 WIB",
        ),
        (
            "2026-12-15T19:30:00+07:00",
            "15 Dec 2026, 19:30 WIB",
        ),
        (
            "2026-12-31T18:00:00+00:00",
            "01 Jan 2027, 01:00 WIB",
        ),
    ],
)
def test_format_wib(timestamp: str, expected: str) -> None:
    assert format_wib(timestamp) == expected


def test_format_gold_price() -> None:
    result = format_gold_price(
        2193458,
        "2026-12-15T12:00:00+00:00",
    )

    expected = (
        "🟡 GOLD PRICE UPDATE\n\n"
        "24K Gold: Rp2,193,458 / gram\n\n"
        "Updated: 15 Dec 2026, 19:00 WIB"
    )

    assert result == expected


def test_format_help_message() -> None:
    result = format_help_message()

    assert "🟡 AGRA GOLD TRACKER — HELP" in result
    assert "/start - Start gold price monitoring" in result
    assert "/stop - Stop gold price notifications" in result
    assert "/help - Show this help message" in result

    for interval in [5, 10, 15, 30, 60]:
        assert f"/interval {interval}" in result

    assert "Gold prices are collected every 5 minutes." in result
