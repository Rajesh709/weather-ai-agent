from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_community.chat_message_histories import RedisChatMessageHistory
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from app.config import get_settings
from app.tools.weather_client import WeatherClient
from app.tools.current_weather import CurrentWeatherTool
from app.tools.forecast import ForecastTool
from app.tools.air_quality import AirQualityTool
from app.tools.uv_index import UVIndexTool
from app.tools.geolocation import GeolocationTool
from app.memory.redis_memory import get_redis_url
from app.agent.prompts import SYSTEM_PROMPT
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WeatherAgent:
    """LangGraph ReAct agent wired to all weather tools with Redis-backed memory."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = WeatherClient()
        self._redis_url = get_redis_url()
        self._redis_ttl = settings.redis_ttl

        self._llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0.3,
        )

        # Build tools
        geo_tool = GeolocationTool(self._client).as_tool()
        current_tool = CurrentWeatherTool(self._client).as_tool()
        forecast_tool, hourly_tool = ForecastTool(self._client).as_tool()
        air_tool = AirQualityTool(self._client).as_tool()
        uv_tool = UVIndexTool(self._client).as_tool()

        self._tools = [geo_tool, current_tool, forecast_tool, hourly_tool, air_tool, uv_tool]

        # LangGraph ReAct agent with in-process memory checkpointing
        # (Redis history loaded/saved manually per session below)
        self._checkpointer = MemorySaver()
        self._graph = create_react_agent(
            self._llm,
            tools=self._tools,
            checkpointer=self._checkpointer,
            prompt=SYSTEM_PROMPT,
        )

    def _load_redis_history(self, session_id: str) -> list:
        """Load previous messages from Redis for this session."""
        try:
            history = RedisChatMessageHistory(
                session_id=session_id,
                url=self._redis_url,
                ttl=self._redis_ttl,
                key_prefix="weather_agent:chat:",
            )
            return history.messages
        except Exception as exc:
            logger.warning("redis_history_load_failed", session_id=session_id, error=str(exc))
            return []

    def _save_to_redis(self, session_id: str, human_msg: str, ai_msg: str) -> None:
        """Persist the latest exchange to Redis."""
        try:
            history = RedisChatMessageHistory(
                session_id=session_id,
                url=self._redis_url,
                ttl=self._redis_ttl,
                key_prefix="weather_agent:chat:",
            )
            history.add_user_message(human_msg)
            history.add_ai_message(ai_msg)
        except Exception as exc:
            logger.warning("redis_history_save_failed", session_id=session_id, error=str(exc))

    async def chat(self, session_id: str, user_message: str) -> str:
        """Send a message and get a response, maintaining per-session history."""
        logger.info("agent_chat", session_id=session_id, message_length=len(user_message))

        try:
            # Build message list: system + prior history + new user message
            prior_messages = self._load_redis_history(session_id)

            messages = [SystemMessage(content=SYSTEM_PROMPT)] + prior_messages + [HumanMessage(content=user_message)]

            config = {"configurable": {"thread_id": session_id}}
            result = await self._graph.ainvoke({"messages": messages}, config=config)

            # Extract the last AI message
            ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
            response = ai_messages[-1].content if ai_messages else "I could not generate a response. Please try again."

            # Persist to Redis
            self._save_to_redis(session_id, user_message, response)

            logger.info("agent_response", session_id=session_id, response_length=len(response))
            return response

        except Exception as exc:
            logger.error("agent_error", session_id=session_id, error=str(exc))
            return f"I encountered an error while processing your request: {exc}"

    async def close(self) -> None:
        await self._client.close()


# Singleton for the FastAPI app lifetime
_agent_instance: Optional[WeatherAgent] = None


def get_agent() -> WeatherAgent:
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = WeatherAgent()
    return _agent_instance
