from langchain.tools import tool
from app.tools.weather_client import WeatherClient
from app.tools.geolocation import geocode_city
from app.utils.exceptions import WeatherAPIError, CityNotFoundError
from app.utils.logger import get_logger

logger = get_logger(__name__)

_UV_LABELS = [
    (3, "Low 🟢", "Minimal risk. No protection needed for most people."),
    (6, "Moderate 🟡", "Wear sunscreen (SPF 30+) during midday hours."),
    (8, "High 🟠", "Sun protection essential. Limit midday sun exposure."),
    (11, "Very High 🔴", "Extra protection needed. Avoid sun 10am–4pm."),
    (float("inf"), "Extreme 🟣", "Take all precautions. Avoid sun exposure outdoors."),
]


def _uv_info(uv: float) -> tuple[str, str]:
    for threshold, label, advice in _UV_LABELS:
        if uv <= threshold:
            return label, advice
    return "Extreme 🟣", "Take all precautions."


class UVIndexTool:
    def __init__(self, client: WeatherClient) -> None:
        self._client = client

    def as_tool(self):
        client = self._client

        @tool
        async def get_uv_index(city: str) -> str:
            """Get the current UV Index for a city. Use for sun safety questions,
            outdoor activity recommendations, or when asking about sunburn risk."""
            try:
                coords = await geocode_city(city, client)
                # UV index is part of the One Call API (current data)
                data = await client.get(
                    "/data/3.0/onecall",
                    {
                        "lat": coords["lat"],
                        "lon": coords["lon"],
                        "exclude": "minutely,hourly,daily,alerts",
                        "units": "metric",
                    },
                )
                uvi = data["current"].get("uvi", 0)
                label, advice = _uv_info(uvi)

                return (
                    f"☀️ UV Index in {coords['name']}, {coords['country']}\n"
                    f"UV Index: {uvi:.1f} – {label}\n"
                    f"{advice}"
                )
            except CityNotFoundError as exc:
                return f"Error: {exc}"
            except WeatherAPIError as exc:
                logger.error("uv_index_error", city=city, error=str(exc))
                return f"Error fetching UV index for {city}: {exc}"

        return get_uv_index
