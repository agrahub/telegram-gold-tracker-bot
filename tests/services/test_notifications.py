from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from telegram_gold_tracker_bot.services import notifications


@pytest.fixture
def mock_env() -> SimpleNamespace:
    return SimpleNamespace(
        TELEGRAM_BOT_TOKEN="test-token",
        GOLD_TRACKER_KV=object(),
    )


@pytest.mark.asyncio
async def test_send_gold_update_success(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    observation = {
        "data": {
            "gram": "2182381.50",
            "updatedAt": "2026-12-16T10:00:00Z",
        },
        "collected_at": "2026-12-16T10:01:00+00:00",
    }
    telegram_result = {"ok": True, "result": {"message_id": 123}}

    get_latest_price = AsyncMock(return_value=observation)
    send_message = AsyncMock(return_value=telegram_result)

    monkeypatch.setattr(
        notifications,
        "format_gold_price",
        lambda price, updated_at: f"Formatted: {price} at {updated_at}",
    )

    monkeypatch.setattr(notifications, "get_latest_price", get_latest_price)
    monkeypatch.setattr(notifications, "send_message", send_message)

    result = await notifications.send_gold_update(mock_env, 123456)

    get_latest_price.assert_awaited_once_with(mock_env.GOLD_TRACKER_KV)
    send_message.assert_awaited_once_with(
        "test-token",
        123456,
        "Formatted: 2182381.5 at 2026-12-16T10:00:00Z",
    )

    assert result == {
        "price_per_gram": 2182381.5,
        "updated_at": "2026-12-16T10:00:00Z",
        "collected_at": "2026-12-16T10:01:00+00:00",
        "telegram_result": telegram_result,
    }


@pytest.mark.asyncio
async def test_send_gold_update_without_cached_price(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    get_latest_price = AsyncMock(return_value=None)
    send_message = AsyncMock()

    monkeypatch.setattr(notifications, "get_latest_price", get_latest_price)
    monkeypatch.setattr(notifications, "send_message", send_message)

    with pytest.raises(
        RuntimeError,
        match="No cached gold price available",
    ):
        await notifications.send_gold_update(mock_env, 123456)

    send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_send_gold_update_propagates_telegram_error(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    observation = {
        "data": {
            "gram": "2182381.50",
            "updatedAt": "2026-12-16T10:00:00Z",
        },
        "collected_at": "2026-12-16T10:01:00+00:00",
    }

    monkeypatch.setattr(
        notifications,
        "get_latest_price",
        AsyncMock(return_value=observation),
    )
    monkeypatch.setattr(
        notifications,
        "format_gold_price",
        lambda price, updated_at: "Gold price",
    )
    monkeypatch.setattr(
        notifications,
        "send_message",
        AsyncMock(side_effect=RuntimeError("Telegram unavailable")),
    )

    with pytest.raises(RuntimeError, match="Telegram unavailable"):
        await notifications.send_gold_update(mock_env, 123456)


@pytest.mark.asyncio
async def test_send_welcome_message(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    send_message = AsyncMock(return_value={"ok": True})
    monkeypatch.setattr(notifications, "send_message", send_message)

    result = await notifications.send_welcome_message(mock_env, 123456)

    send_message.assert_awaited_once()
    args = send_message.call_args.args

    assert args[0] == "test-token"
    assert args[1] == 123456
    assert "Welcome to Agra Gold Tracker!" in args[2]
    assert "24K gold prices" in args[2]
    assert result == {"ok": True}


@pytest.mark.asyncio
async def test_send_goodbye_message(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    send_message = AsyncMock(return_value={"ok": True})
    monkeypatch.setattr(notifications, "send_message", send_message)

    result = await notifications.send_goodbye_message(mock_env, 123456)

    send_message.assert_awaited_once()
    args = send_message.call_args.args

    assert args[0] == "test-token"
    assert args[1] == 123456
    assert "Thanks for using Agra Gold Tracker!" in args[2]
    assert "notifications have been paused" in args[2]
    assert result == {"ok": True}
