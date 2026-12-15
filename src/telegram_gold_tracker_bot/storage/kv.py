
import json


async def get_value(kv, key: str):
    """Retrieve a value from KV."""
    return await kv.get(key)


async def put_value(kv, key: str, value: str):
    """Store a string value in KV."""
    await kv.put(key, value)


async def delete_value(kv, key: str):
    """Delete a value from KV."""
    await kv.delete(key)


async def get_json(kv, key: str):
    """Retrieve and deserialize a JSON value from KV."""
    value = await kv.get(key)

    if value is None:
        return None

    return json.loads(value)


async def put_json(kv, key: str, value: dict):
    """Serialize and store a JSON value in KV."""
    await kv.put(key, json.dumps(value))
