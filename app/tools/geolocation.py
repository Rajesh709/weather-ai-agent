from langchain.tools import tool
from app.tools.weather_client import WeatherClient
from app.utils.exceptions import WeatherAPIError, CityNotFoundError
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def geocode_city(city: str, client: WeatherClient) -> dict:
    """Convert a city name to lat/lon coordinates via OWM Geocoding API."""
    try:
        results = await client.get("/geo/1.0/direct", {"q": city, "limit": 1})
        if not results:
            raise CityNotFoundError(f"City '{city}' not found.")
        loc = results[0]
        return {"lat": loc["lat"], "lon": loc["lon"], "name": loc["name"], "country": loc.get("country", "")}
    except WeatherAPIError as exc:
        if exc.status_code == 404:
            raise CityNotFoundError(f"City '{city}' not found.") from exc
        raise


class GeolocationTool:
    def __init__(self, client: WeatherClient) -> None:
        self._client = client

    def as_tool(self):
        client = self._client

        @tool
        async def get_coordinates(city: str) -> str:
            """Get the geographic coordinates (latitude and longitude) for a given city name.
            Use this before calling weather tools when you only have a city name."""
            try:
                coords = await geocode_city(city, client)
                return (
                    f"Coordinates for {coords['name']}, {coords['country']}: "
                    f"lat={coords['lat']:.4f}, lon={coords['lon']:.4f}"
                )
            except CityNotFoundError as exc:
                return f"Error: {exc}"

        return get_coordinates
