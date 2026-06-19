from langchain.tools import tool
from app.tools.weather_client import WeatherClient
from app.tools.geolocation import geocode_city
from app.utils.exceptions import WeatherAPIError, CityNotFoundError
from app.utils.logger import get_logger

logger = get_logger(__name__)

_CONDITION_EMOJIS = {
    "Clear": "☀️", "Clouds": "☁️", "Rain": "🌧️", "Drizzle": "🌦️",
    "Thunderstorm": "⛈️", "Snow": "❄️", "Mist": "🌫️", "Fog": "🌫️",
    "Haze": "🌁", "Dust": "💨", "Tornado": "🌪️",
}


def _kelvin_to_celsius(k: float) -> float:
    return round(k - 273.15, 1)


def _wind_direction(degrees: float) -> str:
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return directions[round(degrees / 45) % 8]


class CurrentWeatherTool:
    def __init__(self, client: WeatherClient) -> None:
        self._client = client

    def as_tool(self):
        client = self._client

        @tool
        async def get_current_weather(city: str) -> str:
            """Get the current weather conditions for a city including temperature,
            humidity, wind speed, visibility, and general conditions. Use this to
            answer questions about current weather."""
            try:
                coords = await geocode_city(city, client)
                data = await client.get(
                    "/data/2.5/weather",
                    {"lat": coords["lat"], "lon": coords["lon"], "units": "metric"},
                )

                main = data["main"]
                wind = data.get("wind", {})
                weather_desc = data["weather"][0]
                emoji = _CONDITION_EMOJIS.get(weather_desc["main"], "🌡️")
                visibility_km = data.get("visibility", 0) / 1000

                return (
                    f"{emoji} Current Weather in {coords['name']}, {coords['country']}\n"
                    f"Condition: {weather_desc['description'].title()}\n"
                    f"Temperature: {main['temp']}°C (feels like {main['feels_like']}°C)\n"
                    f"Min/Max: {main['temp_min']}°C / {main['temp_max']}°C\n"
                    f"Humidity: {main['humidity']}%\n"
                    f"Pressure: {main['pressure']} hPa\n"
                    f"Wind: {wind.get('speed', 0)} m/s {_wind_direction(wind.get('deg', 0))}\n"
                    f"Visibility: {visibility_km:.1f} km\n"
                    f"Cloud Cover: {data.get('clouds', {}).get('all', 0)}%"
                )
            except CityNotFoundError as exc:
                return f"Error: {exc}"
            except WeatherAPIError as exc:
                logger.error("current_weather_error", city=city, error=str(exc))
                return f"Error fetching weather for {city}: {exc}"

        return get_current_weather
