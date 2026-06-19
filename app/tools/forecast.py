from datetime import datetime
from collections import defaultdict
from langchain.tools import tool
from app.tools.weather_client import WeatherClient
from app.tools.geolocation import geocode_city
from app.utils.exceptions import WeatherAPIError, CityNotFoundError
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ForecastTool:
    def __init__(self, client: WeatherClient) -> None:
        self._client = client

    def as_tool(self):
        client = self._client

        @tool
        async def get_weather_forecast(city: str, days: int = 5) -> str:
            """Get the weather forecast for a city for up to 7 days.
            Provides daily summaries with temperature ranges, conditions, and rain probability.
            Use for questions about future weather, travel planning, or event planning."""
            days = max(1, min(days, 7))
            try:
                coords = await geocode_city(city, client)
                data = await client.get(
                    "/data/2.5/forecast",
                    {"lat": coords["lat"], "lon": coords["lon"], "units": "metric"},
                )

                # Group 3-hour intervals by day
                daily: dict[str, list] = defaultdict(list)
                for entry in data["list"]:
                    date_str = datetime.fromtimestamp(entry["dt"]).strftime("%Y-%m-%d")
                    daily[date_str].append(entry)

                lines = [f"📅 {days}-Day Forecast for {coords['name']}, {coords['country']}\n"]
                for date_str, entries in list(daily.items())[:days]:
                    temps = [e["main"]["temp"] for e in entries]
                    pop = max(e.get("pop", 0) for e in entries) * 100
                    conditions = [e["weather"][0]["description"] for e in entries]
                    dominant = max(set(conditions), key=conditions.count)
                    date = datetime.strptime(date_str, "%Y-%m-%d").strftime("%a, %b %d")
                    lines.append(
                        f"📆 {date}: {dominant.title()}, "
                        f"{min(temps):.1f}°C – {max(temps):.1f}°C, "
                        f"Rain chance: {pop:.0f}%"
                    )

                return "\n".join(lines)
            except CityNotFoundError as exc:
                return f"Error: {exc}"
            except WeatherAPIError as exc:
                logger.error("forecast_error", city=city, error=str(exc))
                return f"Error fetching forecast for {city}: {exc}"

        @tool
        async def get_hourly_forecast(city: str) -> str:
            """Get the hourly weather forecast for the next 24 hours for a city.
            Use for questions like 'Will it rain today?' or 'What time will it get cold?'"""
            try:
                coords = await geocode_city(city, client)
                data = await client.get(
                    "/data/2.5/forecast",
                    {"lat": coords["lat"], "lon": coords["lon"], "units": "metric"},
                )

                lines = [f"🕐 Hourly Forecast for {coords['name']}, {coords['country']} (next 24h)\n"]
                for entry in data["list"][:8]:  # 8 x 3h = 24h
                    dt = datetime.fromtimestamp(entry["dt"]).strftime("%I:%M %p")
                    temp = entry["main"]["temp"]
                    desc = entry["weather"][0]["description"].title()
                    pop = entry.get("pop", 0) * 100
                    lines.append(f"  {dt}: {temp}°C, {desc}, Rain: {pop:.0f}%")

                return "\n".join(lines)
            except CityNotFoundError as exc:
                return f"Error: {exc}"
            except WeatherAPIError as exc:
                logger.error("hourly_forecast_error", city=city, error=str(exc))
                return f"Error fetching hourly forecast for {city}: {exc}"

        return get_weather_forecast, get_hourly_forecast
