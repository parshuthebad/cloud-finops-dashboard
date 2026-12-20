import httpx

from app.core.config import settings
from app.services.cache import get_cached_json, set_cached_json

PRICING_CACHE_KEY = "finops:pricing:live_reference"
PRICING_CACHE_TTL_SECONDS = 86400

FALLBACK_RATES = [
    {"sku": "Standard_D2s_v5", "region": "eastus", "hourly_usd": 0.096, "source": "fallback_cache"},
    {"sku": "Standard_D4s_v5", "region": "eastus", "hourly_usd": 0.192, "source": "fallback_cache"},
    {"sku": "Standard_D8s_v5", "region": "eastus", "hourly_usd": 0.384, "source": "fallback_cache"},
]


async def get_live_cloud_vm_rates() -> dict:
    cached = await get_cached_json(PRICING_CACHE_KEY)
    if cached:
        return cached

    url = settings.LIVE_PRICING_API_URL
    params = {
        "$filter": "serviceName eq 'Virtual Machines' and armRegionName eq 'eastus' and priceType eq 'Consumption'",
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(url, params=params)
            if response.status_code == 429:
                return {
                    "source": "fallback_rate_limited",
                    "warning": "Free pricing API rate limit (429) reached; serving cached reference rates.",
                    "rates": FALLBACK_RATES,
                }
            response.raise_for_status()
            items = response.json().get("Items", [])

        parsed_rates = []
        seen_skus: set[str] = set()
        for item in items:
            sku = item.get("armSkuName")
            price = item.get("retailPrice")
            if sku and isinstance(price, (int, float)) and price > 0 and sku not in seen_skus:
                seen_skus.add(sku)
                parsed_rates.append(
                    {
                        "sku": sku,
                        "region": item.get("armRegionName", "eastus"),
                        "hourly_usd": round(float(price), 4),
                        "monthly_est_usd": round(float(price) * 730, 2),
                        "source": "azure_retail_prices_free_api",
                    }
                )
            if len(parsed_rates) >= 5:
                break

        result = {
            "source": "live_free_api",
            "warning": None,
            "rates": parsed_rates or FALLBACK_RATES,
        }
        await set_cached_json(PRICING_CACHE_KEY, result, ttl=PRICING_CACHE_TTL_SECONDS)
        return result

    except Exception:
        return {
            "source": "fallback_offline",
            "warning": "Live pricing API temporarily unreachable; serving fallback reference rates.",
            "rates": FALLBACK_RATES,
        }
