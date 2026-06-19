from typing import Optional


class WeatherAgentError(Exception):
    """Base exception for the Weather AI Agent."""


class WeatherAPIError(WeatherAgentError):
    """Raised when the OpenWeatherMap API returns an error."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class CityNotFoundError(WeatherAgentError):
    """Raised when a city cannot be geolocated."""


class RedisConnectionError(WeatherAgentError):
    """Raised when Redis is unavailable."""


class AgentError(WeatherAgentError):
    """Raised when the LangChain agent fails."""
