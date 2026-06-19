import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from app.tools.weather_client import WeatherClient
from app.tools.current_weather import CurrentWeatherTool
from app.tools.geolocation import geocode_city
from app.utils.exceptions import WeatherAPIError, CityNotFoundError


MOCK_GEO = [{"lat": 17.385, "lon": 78.4867, "name": "Hyderabad", "country": "IN"}]

MOCK_CURRENT_WEATHER = {
    "main": {
        "temp": 32.5, "feels_like": 35.0, "temp_min": 28.0,
        "temp_max": 36.0, "humidity": 60, "pressure": 1010,
    },
    "wind": {"speed": 3.5, "deg": 180},
    "weather": [{"main": "Clear", "description": "clear sky"}],
    "visibility": 10000,
    "clouds": {"all": 5},
}


@pytest.mark.asyncio
async def test_geocode_city_success():
    client = AsyncMock(spec=WeatherClient)
    client.get.return_value = MOCK_GEO

    result = await geocode_city("Hyderabad", client)

    assert result["name"] == "Hyderabad"
    assert result["lat"] == 17.385
    assert result["country"] == "IN"


@pytest.mark.asyncio
async def test_geocode_city_not_found():
    client = AsyncMock(spec=WeatherClient)
    client.get.return_value = []

    with pytest.raises(CityNotFoundError):
        await geocode_city("NonExistentCity123", client)


@pytest.mark.asyncio
async def test_current_weather_tool():
    client = AsyncMock(spec=WeatherClient)
    client.get.side_effect = [MOCK_GEO, MOCK_CURRENT_WEATHER]

    tool = CurrentWeatherTool(client).as_tool()
    result = await tool.ainvoke({"city": "Hyderabad"})

    assert "Hyderabad" in result
    assert "32.5" in result
    assert "60%" in result


@pytest.mark.asyncio
async def test_current_weather_city_not_found():
    client = AsyncMock(spec=WeatherClient)
    client.get.return_value = []  # geocoding returns empty

    tool = CurrentWeatherTool(client).as_tool()
    result = await tool.ainvoke({"city": "FakeCity"})

    assert "Error" in result


@pytest.mark.asyncio
async def test_weather_client_raises_on_404():
    import httpx
    import respx

    with respx.mock:
        respx.get("https://api.openweathermap.org/data/2.5/weather").mock(
            return_value=httpx.Response(404, json={"message": "city not found"})
        )
        client = WeatherClient()
        with pytest.raises(WeatherAPIError) as exc_info:
            await client.get("/data/2.5/weather", {"q": "FakeCity"})
        assert exc_info.value.status_code == 404
        await client.close()
