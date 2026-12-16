from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


def create_worker(entry, env=None):
    if env is None:
        env = SimpleNamespace()

    return entry.Default(
        ctx=SimpleNamespace(),
        env=env,
    )


@pytest.mark.asyncio
async def test_entry_module_imports(mock_workers) -> None:
    from telegram_gold_tracker_bot.entry import Default

    assert Default is not None


@pytest.mark.asyncio
async def test_start_command_registers_new_user(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    register_user = AsyncMock(return_value=({"chat_id": 123456}, True))
    update_user = AsyncMock()
    send_welcome_message = AsyncMock()
    get_latest_price = AsyncMock(return_value=None)
    send_message = AsyncMock()

    monkeypatch.setattr(entry, "register_user", register_user)
    monkeypatch.setattr(entry, "update_user", update_user)
    monkeypatch.setattr(entry, "send_welcome_message", send_welcome_message)
    monkeypatch.setattr(entry, "get_latest_price", get_latest_price)
    monkeypatch.setattr(entry, "send_message", send_message)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": "/start",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    register_user.assert_awaited_once_with(env.GOLD_TRACKER_KV, 123456)
    update_user.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        {"monitoring_enabled": True},
    )
    send_welcome_message.assert_awaited_once_with(env, 123456)
    get_latest_price.assert_awaited_once_with(env.GOLD_TRACKER_KV)

    send_message.assert_awaited_once()
    assert "preparing the latest gold price" in send_message.call_args.args[2]

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "user_registered": True,
        "monitoring_enabled": True,
        "gold_price_sent": False,
        "price_per_gram": None,
    }


@pytest.mark.asyncio
async def test_start_command_returns_existing_user(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    register_user = AsyncMock(return_value=({"chat_id": 123456}, False))
    update_user = AsyncMock()
    send_welcome_message = AsyncMock()
    get_latest_price = AsyncMock(return_value=None)
    send_message = AsyncMock()

    monkeypatch.setattr(entry, "register_user", register_user)
    monkeypatch.setattr(entry, "update_user", update_user)
    monkeypatch.setattr(entry, "send_welcome_message", send_welcome_message)
    monkeypatch.setattr(entry, "get_latest_price", get_latest_price)
    monkeypatch.setattr(entry, "send_message", send_message)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": "/start",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    register_user.assert_awaited_once_with(env.GOLD_TRACKER_KV, 123456)
    update_user.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        {"monitoring_enabled": True},
    )

    send_welcome_message.assert_not_awaited()

    assert send_message.await_count == 2

    messages = [call.args[2] for call in send_message.await_args_list]

    assert "Welcome back" in messages[0]
    assert "preparing the latest gold price" in messages[1]

    assert response.status == 200
    assert response.body["user_registered"] is False
    assert response.body["monitoring_enabled"] is True
    assert response.body["gold_price_sent"] is False


@pytest.mark.asyncio
async def test_stop_command_disables_monitoring(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    register_user = AsyncMock(return_value=({"chat_id": 123456}, False))
    update_user = AsyncMock()
    send_message = AsyncMock()

    monkeypatch.setattr(entry, "register_user", register_user)
    monkeypatch.setattr(entry, "update_user", update_user)
    monkeypatch.setattr(entry, "send_message", send_message)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": "/stop",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    register_user.assert_awaited_once_with(env.GOLD_TRACKER_KV, 123456)
    update_user.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        {"monitoring_enabled": False},
    )

    send_message.assert_awaited_once()
    assert "notifications have been stopped" in (send_message.call_args.args[2])

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "monitoring_enabled": False,
    }


@pytest.mark.asyncio
async def test_interval_command_accepts_valid_interval(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    register_user = AsyncMock(return_value=({"chat_id": 123456}, False))
    set_user_interval = AsyncMock(
        return_value={"chat_id": 123456, "interval_minutes": 30}
    )
    send_message = AsyncMock()

    monkeypatch.setattr(entry, "register_user", register_user)
    monkeypatch.setattr(entry, "set_user_interval", set_user_interval)
    monkeypatch.setattr(entry, "send_message", send_message)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": "/interval 30",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    register_user.assert_awaited_once_with(env.GOLD_TRACKER_KV, 123456)
    set_user_interval.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        30,
    )

    send_message.assert_awaited_once()
    assert "30 minutes" in send_message.call_args.args[2]

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "interval_minutes": 30,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "command",
    [
        "/interval",
        "/interval abc",
        "/interval 15 extra",
    ],
)
async def test_interval_command_rejects_invalid_format(
    command,
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    send_message = AsyncMock()
    set_user_interval = AsyncMock()

    monkeypatch.setattr(entry, "send_message", send_message)
    monkeypatch.setattr(entry, "set_user_interval", set_user_interval)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": command,
                }
            }
        ),
    )

    response = await worker.fetch(request)

    assert response.status == 200
    assert response.body == {"status": "invalid_interval"}

    send_message.assert_awaited_once()
    assert "5, 10, 15, 30, 60 minutes" in send_message.call_args.args[2]

    set_user_interval.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("minutes", [1, 20, 45, 120])
async def test_interval_command_rejects_unsupported_value(
    minutes,
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(
        GOLD_TRACKER_KV=object(),
        TELEGRAM_BOT_TOKEN="test-token",
    )

    worker = create_worker(entry, env)

    register_user = AsyncMock(return_value=({"chat_id": 123456}, False))
    set_user_interval = AsyncMock(side_effect=ValueError("Invalid interval"))
    send_message = AsyncMock()

    monkeypatch.setattr(entry, "register_user", register_user)
    monkeypatch.setattr(entry, "set_user_interval", set_user_interval)
    monkeypatch.setattr(entry, "send_message", send_message)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": f"/interval {minutes}",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    register_user.assert_awaited_once_with(env.GOLD_TRACKER_KV, 123456)
    set_user_interval.assert_awaited_once_with(
        env.GOLD_TRACKER_KV,
        123456,
        minutes,
    )

    send_message.assert_awaited_once()
    assert f"Invalid interval: {minutes} minutes" in (send_message.call_args.args[2])
    assert "5, 10, 15, 30, 60 minutes" in (send_message.call_args.args[2])

    assert response.status == 200
    assert response.body == {
        "status": "invalid_interval",
        "requested_interval": str(minutes),
    }


@pytest.mark.asyncio
async def test_webhook_rejects_non_post_request(mock_workers) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 405
    assert response.body == "Use POST"


@pytest.mark.asyncio
async def test_webhook_rejects_missing_chat_id(mock_workers) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "text": "/start",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    assert response.status == 400
    assert response.body == "No chat ID found"


@pytest.mark.asyncio
async def test_webhook_ignores_unsupported_command(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    request = SimpleNamespace(
        url="https://example.com/telegram-webhook",
        method="POST",
        json=AsyncMock(
            return_value={
                "message": {
                    "chat": {"id": 123456},
                    "text": "/unknown",
                }
            }
        ),
    )

    response = await worker.fetch(request)

    assert response.status == 200
    assert response.body == {
        "status": "ignored",
        "message": "No supported command received.",
    }


@pytest.mark.asyncio
async def test_scheduled_collects_price_then_processes_notifications(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace()
    worker = create_worker(entry, env)

    collect_gold_price = AsyncMock(
        return_value={
            "price_per_gram": 2182381.50,
            "updated_at": "2026-12-16T10:00:00Z",
            "collected_at": "2026-12-16T10:01:00+00:00",
        }
    )
    process_notifications = AsyncMock(
        return_value={
            "total_users": 2,
            "sent": 1,
            "skipped": 1,
            "failed": 0,
        }
    )

    monkeypatch.setattr(entry, "collect_gold_price", collect_gold_price)
    monkeypatch.setattr(entry, "process_notifications", process_notifications)

    await worker.scheduled(None, env, None)

    collect_gold_price.assert_awaited_once_with(env)
    process_notifications.assert_awaited_once_with(env)


@pytest.mark.asyncio
async def test_scheduled_stops_when_price_collection_fails(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace()
    worker = create_worker(entry, env)

    collect_gold_price = AsyncMock(side_effect=RuntimeError("Gold API unavailable"))
    process_notifications = AsyncMock()

    monkeypatch.setattr(entry, "collect_gold_price", collect_gold_price)
    monkeypatch.setattr(entry, "process_notifications", process_notifications)

    with pytest.raises(RuntimeError, match="Gold API unavailable"):
        await worker.scheduled(None, env, None)

    process_notifications.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduled_raises_when_notification_processing_fails(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace()
    worker = create_worker(entry, env)

    collect_gold_price = AsyncMock(
        return_value={
            "price_per_gram": 2182381.50,
            "updated_at": "2026-12-16T10:00:00Z",
            "collected_at": "2026-12-16T10:01:00+00:00",
        }
    )
    process_notifications = AsyncMock(
        side_effect=RuntimeError("Notification processing failed")
    )

    monkeypatch.setattr(entry, "collect_gold_price", collect_gold_price)
    monkeypatch.setattr(entry, "process_notifications", process_notifications)

    with pytest.raises(
        RuntimeError,
        match="Notification processing failed",
    ):
        await worker.scheduled(None, env, None)

    collect_gold_price.assert_awaited_once_with(env)
    process_notifications.assert_awaited_once_with(env)


@pytest.mark.asyncio
async def test_latest_price_returns_cached_observation(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(GOLD_TRACKER_KV=object())
    worker = create_worker(entry, env)

    observation = {
        "data": {
            "symbol": "XAU",
            "currency": "IDR",
            "karat": 24,
            "gram": 2182381.50,
            "updatedAt": "2026-12-16T10:00:00Z",
        },
        "collected_at": "2026-12-16T10:01:00+00:00",
    }

    get_latest_price = AsyncMock(return_value=observation)
    monkeypatch.setattr(entry, "get_latest_price", get_latest_price)

    request = SimpleNamespace(
        url="https://example.com/latest-price",
        method="GET",
    )

    response = await worker.fetch(request)

    get_latest_price.assert_awaited_once_with(env.GOLD_TRACKER_KV)

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "symbol": "XAU",
        "currency": "IDR",
        "karat": 24,
        "price_per_gram": 2182381.50,
        "updated_at": "2026-12-16T10:00:00Z",
        "collected_at": "2026-12-16T10:01:00+00:00",
    }


@pytest.mark.asyncio
async def test_latest_price_returns_404_when_cache_is_empty(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(GOLD_TRACKER_KV=object())
    worker = create_worker(entry, env)

    monkeypatch.setattr(
        entry,
        "get_latest_price",
        AsyncMock(return_value=None),
    )

    request = SimpleNamespace(
        url="https://example.com/latest-price",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 404
    assert response.body == {
        "status": "empty",
        "message": "No gold price has been collected yet.",
    }


@pytest.mark.asyncio
async def test_price_history_returns_cached_history(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(GOLD_TRACKER_KV=object())
    worker = create_worker(entry, env)

    history = [
        {
            "data": {"gram": 2182381.50},
            "collected_at": "2026-12-16T10:00:00+00:00",
        },
        {
            "data": {"gram": 2185000.00},
            "collected_at": "2026-12-16T10:05:00+00:00",
        },
    ]

    get_price_history = AsyncMock(return_value=history)
    monkeypatch.setattr(entry, "get_price_history", get_price_history)

    request = SimpleNamespace(
        url="https://example.com/price-history",
        method="GET",
    )

    response = await worker.fetch(request)

    get_price_history.assert_awaited_once_with(env.GOLD_TRACKER_KV)

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "count": 2,
        "history": history,
    }


@pytest.mark.asyncio
async def test_price_history_returns_empty_list(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(GOLD_TRACKER_KV=object())
    worker = create_worker(entry, env)

    monkeypatch.setattr(
        entry,
        "get_price_history",
        AsyncMock(return_value=[]),
    )

    request = SimpleNamespace(
        url="https://example.com/price-history",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "count": 0,
        "history": [],
    }


@pytest.mark.asyncio
async def test_notifications_test_returns_processing_results(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace()
    worker = create_worker(entry, env)

    expected_result = {
        "total_users": 3,
        "sent": 2,
        "skipped": 1,
        "failed": 0,
    }

    process_notifications = AsyncMock(return_value=expected_result)
    monkeypatch.setattr(
        entry,
        "process_notifications",
        process_notifications,
    )

    request = SimpleNamespace(
        url="https://example.com/notifications-test",
        method="GET",
    )

    response = await worker.fetch(request)

    process_notifications.assert_awaited_once_with(env)

    assert response.status == 200
    assert response.body == {
        "status": "success",
        **expected_result,
    }


@pytest.mark.asyncio
async def test_notifications_test_returns_error_on_failure(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace()
    worker = create_worker(entry, env)

    monkeypatch.setattr(
        entry,
        "process_notifications",
        AsyncMock(side_effect=RuntimeError("KV unavailable")),
    )

    request = SimpleNamespace(
        url="https://example.com/notifications-test",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 500
    assert response.body == {
        "status": "error",
        "message": "KV unavailable",
    }


@pytest.mark.asyncio
async def test_telegram_price_sends_latest_gold_update(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    env = SimpleNamespace(TELEGRAM_CHAT_ID="123456")
    worker = create_worker(entry, env)

    expected_result = {
        "price_per_gram": 2182381.50,
        "updated_at": "2026-12-16T10:00:00Z",
    }

    send_gold_update = AsyncMock(return_value=expected_result)
    monkeypatch.setattr(entry, "send_gold_update", send_gold_update)

    request = SimpleNamespace(
        url="https://example.com/telegram-price",
        method="POST",
    )

    response = await worker.fetch(request)

    send_gold_update.assert_awaited_once_with(env, env.TELEGRAM_CHAT_ID)

    assert response.status == 200
    assert response.body == {
        "status": "Gold price sent successfully!",
        **expected_result,
    }


@pytest.mark.asyncio
async def test_telegram_price_rejects_get_request(mock_workers) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    request = SimpleNamespace(
        url="https://example.com/telegram-price",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 405
    assert response.body == "Use POST"


@pytest.mark.asyncio
async def test_scheduler_test_returns_expected_results(
    mock_workers,
) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    request = SimpleNamespace(
        url="https://example.com/scheduler-test",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 200
    assert response.body["status"] == "success"
    assert response.body["results"] == {
        "monitoring_disabled": False,
        "first_notification": True,
        "interval_not_elapsed": False,
    }


@pytest.mark.asyncio
async def test_users_test_returns_user_data(
    mock_workers,
    monkeypatch,
) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)
    env = SimpleNamespace(GOLD_TRACKER_KV=object())
    worker.env = env

    expected_users = [
        {
            "chat_id": 123456,
            "monitoring_enabled": True,
            "interval_minutes": 15,
        }
    ]

    get_all_users = AsyncMock(return_value=expected_users)
    monkeypatch.setattr(entry, "get_all_users", get_all_users)

    request = SimpleNamespace(
        url="https://example.com/users-test",
        method="GET",
    )

    response = await worker.fetch(request)

    get_all_users.assert_awaited_once_with(env.GOLD_TRACKER_KV)

    assert response.status == 200
    assert response.body["status"] == "success"
    assert response.body["users"] == expected_users


@pytest.mark.asyncio
async def test_kv_test_writes_reads_and_deletes_value(
    mock_workers,
) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)

    kv = AsyncMock()
    kv.put = AsyncMock()
    kv.get = AsyncMock(return_value="Gold Tracker KV is working!")
    kv.delete = AsyncMock()
    worker.env = SimpleNamespace(GOLD_TRACKER_KV=kv)

    request = SimpleNamespace(
        url="https://example.com/kv-test",
        method="GET",
    )

    response = await worker.fetch(request)

    kv.put.assert_awaited_once()
    kv.get.assert_awaited_once()
    kv.delete.assert_awaited_once()

    assert response.status == 200
    assert response.body == {
        "write": "success",
        "read": "success",
        "delete": "success",
        "stored_value": "Gold Tracker KV is working!",
    }


@pytest.mark.asyncio
async def test_version_endpoint_returns_deployment_metadata(mock_workers) -> None:
    from telegram_gold_tracker_bot import entry

    worker = create_worker(entry)
    worker.env = SimpleNamespace(
        RELEASE_VERSION="v0.1.2",
        GIT_COMMIT_SHA="abc123def456",
    )

    request = SimpleNamespace(
        url="https://example.com/version",
        method="GET",
    )

    response = await worker.fetch(request)

    assert response.status == 200
    assert response.body == {
        "status": "success",
        "version": "v0.1.2",
        "commit": "abc123def456",
        "environment": "production",
    }
