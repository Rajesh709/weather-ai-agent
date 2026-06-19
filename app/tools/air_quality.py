from langchain.tools import tool
from app.tools.weather_client import WeatherClient
from app.tools.geolocation import geocode_city
from app.utils.exceptions import WeatherAPIError, CityNotFoundError
from app.utils.logger import get_logger

logger = get_logger(__name__)

_AQI_LABELS = {1: "Good 🟢", 2: "Fair 🟡", 3: "Moderate 🟠", 4: "Poor 🔴", 5: "Very Poor 🟣"}
_AQI_ADVICE = {
    1: "Air quality is excellent. Great day for outdoor activities!",
    2: "Air quality is acceptable. Sensitive individuals should limit prolonged outdoor exertion.",
    3: "Unhealthy for sensitive groups. Consider reducing outdoor activities.",
    4: "Unhealthy. Avoid prolonged outdoor exertion.",
    5: "Very unhealthy. Stay indoors and keep windows closed.",
}


class AirQualityTool:
    def __init__(self, client: WeatherClient) -> None:
        self._client = client

    def as_tool(self):
        client = self._client

        @tool
        async def get_air_quality(city: str) -> str:
            """Get the current Air Quality Index (AQI) and pollutant levels for a city.
            Reports PM2.5, PM10, NO2, O3, and CO levels. Use for health-related questions
            or when asking about air quality and pollution."""
            try:
                coords = await geocode_city(city, client)
                data = await client.get(
                    "/data/2.5/air_pollution",
                    {"lat": coords["lat"], "lon": coords["lon"]},
                )

                aqi = data["list"][0]["main"]["aqi"]
                components = data["list"][0]["components"]
                label = _AQI_LABELS.get(aqi, "Unknown")
                advice = _AQI_ADVICE.get(aqi, "")

                return (
                    f"🌬️ Air Quality in {coords['name']}, {coords['country']}\n"
                    f"AQI: {aqi} – {label}\n"
                    f"{advice}\n\n"
                    f"Pollutants (μg/m³):\n"
                    f"  PM2.5: {components.get('pm2_5', 'N/A')}\n"
                    f"  PM10:  {components.get('pm10', 'N/A')}\n"
                    f"  NO₂:   {components.get('no2', 'N/A')}\n"
                    f"  O₃:    {components.get('o3', 'N/A')}\n"
                    f"  CO:    {components.get('co', 'N/A')}"
                )
            except CityNotFoundError as exc:
                return f"Error: {exc}"
            except WeatherAPIError as exc:
                logger.error("air_quality_error", city=city, error=str(exc))
                return f"Error fetching air quality for {city}: {exc}"

        return get_air_quality
