
from services.gold import fetch_gold_price
from storage.prices import save_price_observation


async def collect_gold_price(env) -> dict:
    """
    Fetch the latest gold price and store it
    as the latest observation and in price history.
    """

    gold_data = await fetch_gold_price(
        env.GOLDAPI_API_KEY
    )

    observation = await save_price_observation(
        env.GOLD_TRACKER_KV,
        gold_data,
    )

    return {
        "price_per_gram": float(gold_data["gram"]),
        "updated_at": gold_data["updatedAt"],
        "collected_at": observation["collected_at"],
    }
