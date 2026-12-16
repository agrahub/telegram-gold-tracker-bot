import json

import pytest

from telegram_gold_tracker_bot.storage.users import (
    ALLOWED_INTERVALS,
    DEFAULT_INTERVAL_MINUTES,
    get_all_users,
    get_user,
    is_valid_interval,
    register_user,
    set_user_interval,
    update_user,
    user_key,
)


class MockKV:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.data.get(key)

    async def put(self, key: str, value: str) -> None:
        self.data[key] = value

    async def list(
        self,
        prefix: str,
        cursor: str | None = None,
    ) -> dict:
        keys = [{"name": key} for key in self.data if key.startswith(prefix)]

        return {
            "keys": keys,
            "list_complete": True,
        }


def test_user_key() -> None:
    assert user_key(123456) == "user:123456"
    assert user_key("123456") == "user:123456"


@pytest.mark.asyncio
async def test_register_new_user() -> None:
    kv = MockKV()

    user, is_new = await register_user(kv, 123456)

    assert is_new is True
    assert user["chat_id"] == 123456
    assert user["monitoring_enabled"] is False
    assert user["interval_minutes"] == DEFAULT_INTERVAL_MINUTES
    assert user["last_sent_at"] is None
    assert "created_at" in user

    stored_user = json.loads(kv.data["user:123456"])
    assert stored_user == user


@pytest.mark.asyncio
async def test_register_existing_user() -> None:
    kv = MockKV()

    original_user, _ = await register_user(kv, 123456)
    original_user["monitoring_enabled"] = True
    await kv.put("user:123456", json.dumps(original_user))

    user, is_new = await register_user(kv, 123456)

    assert is_new is False
    assert user == original_user
    assert user["monitoring_enabled"] is True


@pytest.mark.asyncio
async def test_get_user() -> None:
    kv = MockKV()
    await register_user(kv, 123456)

    user = await get_user(kv, 123456)

    assert user is not None
    assert user["chat_id"] == 123456


@pytest.mark.asyncio
async def test_get_nonexistent_user() -> None:
    kv = MockKV()

    user = await get_user(kv, 999999)

    assert user is None


@pytest.mark.asyncio
async def test_update_user() -> None:
    kv = MockKV()
    await register_user(kv, 123456)

    updated_user = await update_user(
        kv,
        123456,
        {"monitoring_enabled": True},
    )

    assert updated_user["monitoring_enabled"] is True

    stored_user = json.loads(kv.data["user:123456"])
    assert stored_user["monitoring_enabled"] is True


@pytest.mark.asyncio
async def test_update_nonexistent_user() -> None:
    kv = MockKV()

    with pytest.raises(ValueError, match="not registered"):
        await update_user(
            kv,
            999999,
            {"monitoring_enabled": True},
        )


@pytest.mark.asyncio
async def test_get_all_users() -> None:
    kv = MockKV()

    await register_user(kv, 111)
    await register_user(kv, 222)
    await register_user(kv, 333)

    users = await get_all_users(kv)

    assert len(users) == 3
    assert {user["chat_id"] for user in users} == {111, 222, 333}


@pytest.mark.parametrize(
    "minutes",
    ALLOWED_INTERVALS,
)
def test_valid_intervals(minutes: int) -> None:
    assert is_valid_interval(minutes) is True


@pytest.mark.parametrize(
    "minutes",
    [0, 1, 20, 45, 120, -5],
)
def test_invalid_intervals(minutes: int) -> None:
    assert is_valid_interval(minutes) is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "minutes",
    ALLOWED_INTERVALS,
)
async def test_set_user_interval(minutes: int) -> None:
    kv = MockKV()
    await register_user(kv, 123456)

    user = await set_user_interval(kv, 123456, minutes)

    assert user["interval_minutes"] == minutes


@pytest.mark.asyncio
async def test_set_invalid_user_interval() -> None:
    kv = MockKV()
    await register_user(kv, 123456)

    with pytest.raises(ValueError, match="Invalid interval"):
        await set_user_interval(kv, 123456, 20)


@pytest.mark.asyncio
async def test_set_interval_for_nonexistent_user() -> None:
    kv = MockKV()

    with pytest.raises(ValueError, match="not registered"):
        await set_user_interval(kv, 999999, 15)
