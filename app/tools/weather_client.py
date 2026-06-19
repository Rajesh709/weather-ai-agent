import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.config import get_settings
from app.utils.exceptions import WeatherAPIError
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WeatherClient:
    """Async HTTP client for the OpenWeatherMap API."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api_key = settings.openweather_api_key
        self._base_url = settings.openweather_base_url
        self._client = httpx.AsyncClient(timeout=10.0)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(httpx.TimeoutException),
    )
    async def get(self, endpoint: str, params: dict) -> dict:
        params["appid"] = self._api_key
        url = f"{self._base_url}{endpoint}"
        logger.debug("weather_api_request", url=url, params={k: v for k, v in params.items() if k != "appid"})

        response = await self._client.get(url, params=params)

        if response.status_code == 404:
            raise WeatherAPIError("City not found", status_code=404)
        if response.status_code != 200:
            raise WeatherAPIError(
                f"OpenWeatherMap API error: {response.text}",
                status_code=response.status_code,
            )

        return response.json()

    async def close(self) -> None:
        await self._client.aclose()
