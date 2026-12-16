from http import HTTPMethod

GOLD_API_URL = "https://goldapi.dev/api/v1/price/XAU/IDR/24"


async def fetch_gold_price(api_key: str) -> dict:
    """Fetch the latest 24K gold price in IDR from goldApi.dev."""

    from workers import fetch

    response = await fetch(
        GOLD_API_URL,
        headers={"X-API-Key": api_key},
        method=HTTPMethod.GET,
    )

    if not response.ok:
        raise RuntimeError(f"Gold API request failed with status {response.status}")

    data = await response.json()  # type: ignore[reportGeneralTypeIssues]

    return data
