import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from telegram_gold_tracker_bot.services.gold import (
    GOLD_API_URL,
    fetch_gold_price,
)


@pytest.fixture
def mock_workers(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    mock_fetch = AsyncMock()

    workers_module = ModuleType("workers")
    setattr(workers_module, "fetch", mock_fetch)  # noqa: B010

    monkeypatch.setitem(sys.modules, "workers", workers_module)

    return mock_fetch


@pytest.mark.asyncio
async def test_fetch_gold_price_success(
    mock_workers: AsyncMock,
) -> None:
    expected_data = {
        "price": 2182381.50,
        "gram": 2182381.50,
        "karat": 24,
        "updatedAt": "2026-12-16T10:00:00Z",
    }

    response = SimpleNamespace(
        ok=True,
        status=200,
        json=AsyncMock(return_value=expected_data),
    )
    mock_workers.return_value = response

    result = await fetch_gold_price("test-api-key")

    assert result == expected_data

    mock_workers.assert_awaited_once_with(
        GOLD_API_URL,
        headers={"X-API-Key": "test-api-key"},
        method="GET",
    )


@pytest.mark.asyncio
async def test_fetch_gold_price_raises_on_http_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=False,
        status=401,
        json=AsyncMock(),
    )
    mock_workers.return_value = response

    with pytest.raises(
        RuntimeError,
        match="Gold API request failed with status 401",
    ):
        await fetch_gold_price("invalid-api-key")

    response.json.assert_not_awaited()


@pytest.mark.asyncio
async def test_fetch_gold_price_raises_on_server_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=False,
        status=500,
        json=AsyncMock(),
    )
    mock_workers.return_value = response

    with pytest.raises(
        RuntimeError,
        match="Gold API request failed with status 500",
    ):
        await fetch_gold_price("test-api-key")


@pytest.mark.asyncio
async def test_fetch_gold_price_propagates_json_error(
    mock_workers: AsyncMock,
) -> None:
    response = SimpleNamespace(
        ok=True,
        status=200,
        json=AsyncMock(side_effect=ValueError("Invalid JSON")),
    )
    mock_workers.return_value = response

    with pytest.raises(ValueError, match="Invalid JSON"):
        await fetch_gold_price("test-api-key")


@pytest.mark.asyncio
async def test_fetch_gold_price_propagates_fetch_error(
    mock_workers: AsyncMock,
) -> None:
    mock_workers.side_effect = RuntimeError("Network unavailable")

    with pytest.raises(RuntimeError, match="Network unavailable"):
        await fetch_gold_price("test-api-key")
