from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from telegram_gold_tracker_bot.services import scheduler


@pytest.fixture
def fixed_now() -> datetime:
    return datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    "user",
    [
        {"monitoring_enabled": False},
        {},
        {"monitoring_enabled": False, "last_sent_at": None},
    ],
)
def test_notification_not_due_when_monitoring_disabled(
    user: dict,
    fixed_now: datetime,
) -> None:
    assert scheduler.is_notification_due(user, fixed_now) is False


def test_notification_due_when_never_sent(
    fixed_now: datetime,
) -> None:
    user = {
        "monitoring_enabled": True,
        "last_sent_at": None,
        "interval_minutes": 15,
    }

    assert scheduler.is_notification_due(user, fixed_now) is True


@pytest.mark.parametrize("interval", [5, 10, 15, 30, 60])
def test_notification_due_after_interval_elapsed(
    interval: int,
    fixed_now: datetime,
) -> None:
    last_sent = fixed_now - timedelta(minutes=interval)

    user = {
        "monitoring_enabled": True,
        "last_sent_at": last_sent.isoformat(),
        "interval_minutes": interval,
    }

    assert scheduler.is_notification_due(user, fixed_now) is True


def test_notification_not_due_before_interval_elapsed(
    fixed_now: datetime,
) -> None:
    last_sent = fixed_now - timedelta(minutes=14)

    user = {
        "monitoring_enabled": True,
        "last_sent_at": last_sent.isoformat(),
        "interval_minutes": 15,
    }

    assert scheduler.is_notification_due(user, fixed_now) is False


def test_notification_not_due_at_interval_boundary(
    fixed_now: datetime,
) -> None:
    last_sent = fixed_now - timedelta(minutes=14, seconds=59)

    user = {
        "monitoring_enabled": True,
        "last_sent_at": last_sent.isoformat(),
        "interval_minutes": 15,
    }

    assert scheduler.is_notification_due(user, fixed_now) is False


def test_notification_uses_default_interval(
    fixed_now: datetime,
) -> None:
    last_sent = fixed_now - timedelta(minutes=15)

    user = {
        "monitoring_enabled": True,
        "last_sent_at": last_sent.isoformat(),
    }

    assert scheduler.is_notification_due(user, fixed_now) is True


@pytest.mark.asyncio
async def test_process_notifications_sends_due_notification(
    monkeypatch: pytest.MonkeyPatch,
    fixed_now: datetime,
) -> None:
    user = {
        "chat_id": 123456,
        "monitoring_enabled": True,
        "interval_minutes": 15,
        "last_sent_at": None,
    }

    env = SimpleNamespace(GOLD_TRACKER_KV=object())

    monkeypatch.setattr(
        scheduler,
        "datetime",
        type(
            "FrozenDateTime",
            (datetime,),
            {"now": classmethod(lambda cls, tz=None: fixed_now)},
        ),
    )

    monkeypatch.setattr(
        scheduler,
        "get_all_users",
        AsyncMock(return_value=[user]),
    )

    send_mock = AsyncMock(return_value={"price_per_gram": 2193458})
    update_mock = AsyncMock(return_value=user)

    monkeypatch.setattr(scheduler, "send_gold_update", send_mock)
    monkeypatch.setattr(scheduler, "update_user", update_mock)

    result = await scheduler.process_notifications(env)

    assert result == {
        "total_users": 1,
        "sent": 1,
        "skipped": 0,
        "failed": 0,
    }

    send_mock.assert_awaited_once_with(env, 123456)

    update_mock.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        {"last_sent_at": fixed_now.isoformat()},
    )


@pytest.mark.asyncio
async def test_process_notifications_skips_disabled_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = {
        "chat_id": 123456,
        "monitoring_enabled": False,
        "interval_minutes": 15,
        "last_sent_at": None,
    }

    env = SimpleNamespace(GOLD_TRACKER_KV=object())

    monkeypatch.setattr(
        scheduler,
        "get_all_users",
        AsyncMock(return_value=[user]),
    )

    send_mock = AsyncMock()
    update_mock = AsyncMock()

    monkeypatch.setattr(scheduler, "send_gold_update", send_mock)
    monkeypatch.setattr(scheduler, "update_user", update_mock)

    result = await scheduler.process_notifications(env)

    assert result == {
        "total_users": 1,
        "sent": 0,
        "skipped": 1,
        "failed": 0,
    }

    send_mock.assert_not_awaited()
    update_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_notifications_handles_delivery_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = {
        "chat_id": 123456,
        "monitoring_enabled": True,
        "interval_minutes": 15,
        "last_sent_at": None,
    }

    env = SimpleNamespace(GOLD_TRACKER_KV=object())

    monkeypatch.setattr(
        scheduler,
        "get_all_users",
        AsyncMock(return_value=[user]),
    )

    monkeypatch.setattr(
        scheduler,
        "send_gold_update",
        AsyncMock(side_effect=RuntimeError("Telegram API unavailable")),
    )

    update_mock = AsyncMock()
    monkeypatch.setattr(scheduler, "update_user", update_mock)

    result = await scheduler.process_notifications(env)

    assert result == {
        "total_users": 1,
        "sent": 0,
        "skipped": 0,
        "failed": 1,
    }

    update_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_process_notifications_handles_multiple_users(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    users = [
        {
            "chat_id": 111,
            "monitoring_enabled": True,
            "interval_minutes": 15,
            "last_sent_at": None,
        },
        {
            "chat_id": 222,
            "monitoring_enabled": False,
            "interval_minutes": 15,
            "last_sent_at": None,
        },
        {
            "chat_id": 333,
            "monitoring_enabled": True,
            "interval_minutes": 15,
            "last_sent_at": None,
        },
    ]

    env = SimpleNamespace(GOLD_TRACKER_KV=object())

    monkeypatch.setattr(
        scheduler,
        "get_all_users",
        AsyncMock(return_value=users),
    )

    send_mock = AsyncMock(
        side_effect=[
            {"price_per_gram": 2193458},
            RuntimeError("Telegram API unavailable"),
        ]
    )

    update_mock = AsyncMock()

    monkeypatch.setattr(scheduler, "send_gold_update", send_mock)
    monkeypatch.setattr(scheduler, "update_user", update_mock)

    result = await scheduler.process_notifications(env)

    assert result == {
        "total_users": 3,
        "sent": 1,
        "skipped": 1,
        "failed": 1,
    }

    assert send_mock.await_count == 2
    assert update_mock.await_count == 1
