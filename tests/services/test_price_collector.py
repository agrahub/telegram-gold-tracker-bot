from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from telegram_gold_tracker_bot.services import price_collector


@pytest.fixture
def mock_env() -> SimpleNamespace:
    return SimpleNamespace(
        GOLDAPI_API_KEY="test-api-key",
        GOLD_TRACKER_KV=object(),
    )


@pytest.mark.asyncio
async def test_collect_gold_price_success(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    gold_data = {
        "price": 2182381.50,
        "gram": "2182381.50",
        "karat": 24,
        "updatedAt": "2026-12-16T10:00:00Z",
    }

    observation = {
        "data": gold_data,
        "collected_at": "2026-12-16T10:01:00+00:00",
    }

    fetch_gold_price = AsyncMock(return_value=gold_data)
    save_price_observation = AsyncMock(return_value=observation)

    monkeypatch.setattr(
        price_collector,
        "fetch_gold_price",
        fetch_gold_price,
    )
    monkeypatch.setattr(
        price_collector,
        "save_price_observation",
        save_price_observation,
    )

    result = await price_collector.collect_gold_price(mock_env)

    fetch_gold_price.assert_awaited_once_with("test-api-key")
    save_price_observation.assert_awaited_once_with(
        mock_env.GOLD_TRACKER_KV,
        gold_data,
    )

    assert result == {
        "price_per_gram": 2182381.5,
        "updated_at": "2026-12-16T10:00:00Z",
        "collected_at": "2026-12-16T10:01:00+00:00",
    }


@pytest.mark.asyncio
async def test_collect_gold_price_propagates_api_error(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    fetch_gold_price = AsyncMock(side_effect=RuntimeError("Gold API unavailable"))
    save_price_observation = AsyncMock()

    monkeypatch.setattr(
        price_collector,
        "fetch_gold_price",
        fetch_gold_price,
    )
    monkeypatch.setattr(
        price_collector,
        "save_price_observation",
        save_price_observation,
    )

    with pytest.raises(RuntimeError, match="Gold API unavailable"):
        await price_collector.collect_gold_price(mock_env)

    save_price_observation.assert_not_awaited()


@pytest.mark.asyncio
async def test_collect_gold_price_propagates_storage_error(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    gold_data = {
        "gram": "2182381.50",
        "updatedAt": "2026-12-16T10:00:00Z",
    }

    monkeypatch.setattr(
        price_collector,
        "fetch_gold_price",
        AsyncMock(return_value=gold_data),
    )
    monkeypatch.setattr(
        price_collector,
        "save_price_observation",
        AsyncMock(side_effect=RuntimeError("KV unavailable")),
    )

    with pytest.raises(RuntimeError, match="KV unavailable"):
        await price_collector.collect_gold_price(mock_env)


@pytest.mark.asyncio
async def test_collect_gold_price_rejects_missing_gram_field(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    gold_data = {
        "updatedAt": "2026-12-16T10:00:00Z",
    }

    save_price_observation = AsyncMock()

    monkeypatch.setattr(
        price_collector,
        "fetch_gold_price",
        AsyncMock(return_value=gold_data),
    )
    monkeypatch.setattr(
        price_collector,
        "save_price_observation",
        save_price_observation,
    )

    with pytest.raises(KeyError, match="gram"):
        await price_collector.collect_gold_price(mock_env)

    save_price_observation.assert_awaited_once()


@pytest.mark.asyncio
async def test_collect_gold_price_rejects_missing_updated_at_field(
    monkeypatch: pytest.MonkeyPatch,
    mock_env: SimpleNamespace,
) -> None:
    gold_data = {
        "gram": "2182381.50",
    }

    monkeypatch.setattr(
        price_collector,
        "fetch_gold_price",
        AsyncMock(return_value=gold_data),
    )
    monkeypatch.setattr(
        price_collector,
        "save_price_observation",
        AsyncMock(return_value={"collected_at": "2026-12-16T10:01:00+00:00"}),
    )

    with pytest.raises(KeyError, match="updatedAt"):
        await price_collector.collect_gold_price(mock_env)
