import json
from datetime import UTC, datetime

import pytest

from telegram_gold_tracker_bot.storage.prices import (
    HISTORY_WINDOW_MINUTES,
    LATEST_PRICE_KEY,
    PRICE_HISTORY_KEY,
    get_latest_price,
    get_price_history,
    save_price_observation,
)


class MockKV:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.data.get(key)

    async def put(self, key: str, value: str) -> None:
        self.data[key] = value


@pytest.fixture
def mock_kv() -> MockKV:
    return MockKV()


@pytest.fixture
def fixed_datetime(monkeypatch: pytest.MonkeyPatch) -> datetime:
    fixed_now = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_now if tz else fixed_now.replace(tzinfo=None)

    monkeypatch.setattr(
        "telegram_gold_tracker_bot.storage.prices.datetime",
        FrozenDateTime,
    )

    return fixed_now


@pytest.mark.asyncio
async def test_get_latest_price_when_empty(mock_kv: MockKV) -> None:
    result = await get_latest_price(mock_kv)

    assert result is None


@pytest.mark.asyncio
async def test_get_latest_price(mock_kv: MockKV) -> None:
    expected = {
        "data": {"gram": 2193458.0},
        "collected_at": "2026-12-16T12:00:00+00:00",
    }

    await mock_kv.put(LATEST_PRICE_KEY, json.dumps(expected))

    result = await get_latest_price(mock_kv)

    assert result == expected


@pytest.mark.asyncio
async def test_get_price_history_when_empty(mock_kv: MockKV) -> None:
    result = await get_price_history(mock_kv)

    assert result == []


@pytest.mark.asyncio
async def test_get_price_history(mock_kv: MockKV) -> None:
    expected = [
        {
            "data": {"gram": 2193458.0},
            "collected_at": "2026-12-16T12:00:00+00:00",
        }
    ]

    await mock_kv.put(PRICE_HISTORY_KEY, json.dumps(expected))

    result = await get_price_history(mock_kv)

    assert result == expected


@pytest.mark.asyncio
async def test_save_price_observation(
    mock_kv: MockKV,
    fixed_datetime: datetime,
) -> None:
    gold_data = {
        "symbol": "XAU",
        "currency": "IDR",
        "gram": 2193458.0,
        "karat": 24,
    }

    result = await save_price_observation(mock_kv, gold_data)

    expected = {
        "data": gold_data,
        "collected_at": fixed_datetime.isoformat(),
    }

    assert result == expected
    assert json.loads(mock_kv.data[LATEST_PRICE_KEY]) == expected
    assert json.loads(mock_kv.data[PRICE_HISTORY_KEY]) == [expected]


@pytest.mark.asyncio
async def test_save_price_observation_appends_history(
    mock_kv: MockKV,
    fixed_datetime: datetime,
) -> None:
    first_observation = {
        "data": {"gram": 2190000.0},
        "collected_at": fixed_datetime.isoformat(),
    }

    await mock_kv.put(
        PRICE_HISTORY_KEY,
        json.dumps([first_observation]),
    )

    second_data = {"gram": 2193458.0}

    await save_price_observation(mock_kv, second_data)

    history = await get_price_history(mock_kv)

    assert len(history) == 2
    assert history[0] == first_observation
    assert history[1]["data"] == second_data


@pytest.mark.asyncio
async def test_save_price_observation_prunes_old_history(
    mock_kv: MockKV,
    fixed_datetime: datetime,
) -> None:
    recent_timestamp = (fixed_datetime.replace(minute=30)).isoformat()

    history = [
        {
            "data": {"gram": 2100000.0},
            "collected_at": "2026-12-16T10:59:00+00:00",
        },
        {
            "data": {"gram": 2150000.0},
            "collected_at": recent_timestamp,
        },
    ]

    await mock_kv.put(PRICE_HISTORY_KEY, json.dumps(history))

    await save_price_observation(
        mock_kv,
        {"gram": 2193458.0},
    )

    result = await get_price_history(mock_kv)

    timestamps = [item["collected_at"] for item in result]

    assert "2026-12-16T10:59:00+00:00" not in timestamps
    assert recent_timestamp in timestamps
    assert len(result) == 2


@pytest.mark.asyncio
async def test_save_price_observation_retains_boundary_observation(
    mock_kv: MockKV,
    fixed_datetime: datetime,
) -> None:
    boundary_timestamp = (fixed_datetime.replace(minute=0)).isoformat()

    history = [
        {
            "data": {"gram": 2150000.0},
            "collected_at": boundary_timestamp,
        }
    ]

    await mock_kv.put(PRICE_HISTORY_KEY, json.dumps(history))

    await save_price_observation(mock_kv, {"gram": 2193458.0})

    result = await get_price_history(mock_kv)

    assert len(result) == 2


def test_history_window_configuration() -> None:
    assert HISTORY_WINDOW_MINUTES == 60
