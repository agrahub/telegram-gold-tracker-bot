import json
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from telegram_gold_tracker_bot.services.telegram import (
    TELEGRAM_API_URL,
    send_message,
)


@pytest.fixture
def mock_workers(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    mock_fetch = AsyncMock()

    workers_module = ModuleType("workers")
    setattr(workers_module, "fetch", mock_fetch)  # noqa: B010

    monkeypatch.setitem(sys.modules, "workers", workers_module)

    return mock_fetch


@pytest.mark.asyncio
async def test_send_message_success(
    monkeypatch: pytest.MonkeyPatch,
    mock_workers: AsyncMock,
) -> None:
    expected_result = {
        "ok": True,
        "result": {"message_id": 123},
    }

    response = SimpleNamespace(
        ok=True,
        json=AsyncMock(return_value=expected_result),
    )

    mock_workers.return_value = response

    result = await send_message("test-token", 123456, "Hello!")

    assert result == expected_result

    mock_workers.assert_awaited_once()

    args = mock_workers.call_args
    assert args.args[0] == (f"{TELEGRAM_API_URL}/bottest-token/sendMessage")
    assert args.kwargs["method"] == "POST"
    assert args.kwargs["headers"] == {"Content-Type": "application/json"}

    payload = json.loads(args.kwargs["body"])

    assert payload == {
        "chat_id": 123456,
        "text": "Hello!",
    }


@pytest.mark.asyncio
async def test_send_message_supports_string_chat_id(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=True,
        json=AsyncMock(return_value={"ok": True}),
    )

    mock_workers.return_value = response

    await send_message("test-token", "-100123456", "Hello!")

    payload = json.loads(mock_workers.call_args.kwargs["body"])

    assert payload["chat_id"] == "-100123456"


@pytest.mark.asyncio
async def test_send_message_raises_on_http_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=False,
        json=AsyncMock(
            return_value={
                "ok": False,
                "description": "Unauthorized",
            }
        ),
    )

    mock_workers.return_value = response

    with pytest.raises(RuntimeError, match="Unauthorized"):
        await send_message("invalid-token", 123456, "Hello!")


@pytest.mark.asyncio
async def test_send_message_raises_on_telegram_api_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=True,
        json=AsyncMock(
            return_value={
                "ok": False,
                "description": "Chat not found",
            }
        ),
    )

    mock_workers.return_value = response

    with pytest.raises(RuntimeError, match="Chat not found"):
        await send_message("test-token", 123456, "Hello!")


@pytest.mark.asyncio
async def test_send_message_uses_fallback_error_description(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=True,
        json=AsyncMock(return_value={"ok": False}),
    )

    mock_workers.return_value = response

    with pytest.raises(
        RuntimeError,
        match="Telegram API request failed",
    ):
        await send_message("test-token", 123456, "Hello!")


@pytest.mark.asyncio
async def test_send_message_propagates_invalid_json_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=True,
        json=AsyncMock(side_effect=ValueError("Invalid JSON")),
    )

    mock_workers.return_value = response

    with pytest.raises(ValueError, match="Invalid JSON"):
        await send_message("test-token", 123456, "Hello!")
