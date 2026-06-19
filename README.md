# 🌤️ WeatherWise AI Agent

A production-ready Weather AI Agent that understands natural language queries and delivers real-time weather data, forecasts, air quality, UV index, travel tips, and clothing recommendations — powered by LangGraph, GPT-4o-mini, and OpenWeatherMap.

🔗 **Live Demo:** [http://localhost:8501](http://localhost:8501) &nbsp;|&nbsp; **API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🧠 What It Can Do

| Query | Response |
|---|---|
| *"What's the weather in Hyderabad?"* | Current temp, humidity, wind, visibility |
| *"Will it rain tomorrow in Bangalore?"* | Hourly forecast with rain probability |
| *"Compare Delhi and Mumbai weather"* | Side-by-side city comparison |
| *"Should I carry an umbrella today?"* | Smart yes/no with reasoning |
| *"Good weather for a Goa beach trip?"* | Travel recommendation + AQI check |
| *"What should I wear in Chennai?"* | Clothing advice based on conditions |
| *"What's the air quality in Pune?"* | AQI level + pollutant breakdown |
| *"How's the UV index in Jaipur?"* | UV risk + sun safety advice |

> 🧠 **Memory** — remembers previous cities and context within the same conversation.

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| **AI Agent** | LangGraph `create_react_agent` (ReAct reasoning) |
| **LLM** | OpenAI GPT-4o-mini |
| **Weather Data** | OpenWeatherMap API |
| **Backend** | FastAPI + Uvicorn (async) |
| **Memory** | Redis (conversation history per session) |
| **Frontend** | Streamlit chat UI |
| **Deployment** | Docker + Docker Compose |
| **Logging** | Structlog (JSON in prod, colored in dev) |

---

## 📁 Project Structure

```
weather-ai-agent/
├── app/
│   ├── agent/
│   │   ├── prompts.py          # System prompt / AI persona
│   │   └── weather_agent.py    # LangGraph agent + singleton
│   ├── api/
│   │   ├── routes.py           # FastAPI endpoints
│   │   └── schemas.py          # Request / response models
│   ├── memory/
│   │   └── redis_memory.py     # Redis session history
│   ├── tools/
│   │   ├── weather_client.py   # Async HTTP client (retry logic)
│   │   ├── geolocation.py      # City → lat/lon
│   │   ├── current_weather.py  # Live conditions
│   │   ├── forecast.py         # 7-day + hourly forecast
│   │   ├── air_quality.py      # AQI + pollutants
│   │   └── uv_index.py         # UV Index + sun safety
│   ├── utils/
│   │   ├── exceptions.py       # Custom exception hierarchy
│   │   └── logger.py           # Structured logging setup
│   ├── config.py               # Pydantic settings from .env
│   └── main.py                 # FastAPI app + lifespan
├── tests/
│   ├── test_weather_tools.py   # Async unit tests
│   └── test_api.py             # API endpoint tests
├── docker/
│   ├── Dockerfile.api
│   └── Dockerfile.streamlit
├── streamlit_app.py            # Chat UI
├── docker-compose.yml          # Full stack orchestration
├── requirements.txt
├── setup.sh                    # Local dev setup script
└── .env.example                # Environment variable template
```

---

## ⚙️ Agent Tools

| Tool | API Endpoint | Purpose |
|---|---|---|
| `get_coordinates` | `/geo/1.0/direct` | Convert city name → lat/lon |
| `get_current_weather` | `/data/2.5/weather` | Live weather conditions |
| `get_weather_forecast` | `/data/2.5/forecast` | Up to 7-day daily forecast |
| `get_hourly_forecast` | `/data/2.5/forecast` | Next 24h in 3h slots |
| `get_air_quality` | `/data/2.5/air_pollution` | AQI + PM2.5, PM10, NO₂, O₃ |
| `get_uv_index` | `/data/3.0/onecall` | UV Index + protection advice |

---

## 🚀 Quick Start

### Option 1 — Local Setup

**1. Clone the repo**
```bash
git clone https://github.com/Rajesh709/weather-ai-agent.git
cd weather-ai-agent
```

**2. Configure environment**
```bash
cp .env.example .env
# Edit .env and add your API keys
```

**3. Get API Keys (both free)**
- OpenAI → https://platform.openai.com/api-keys
- OpenWeatherMap → https://openweathermap.org/api

**4. Run setup**
```bash
bash setup.sh
source myenv/bin/activate   # or .venv/bin/activate
```

**5. Start Redis**
```bash
# macOS
brew install redis && brew services start redis

# Linux
sudo apt install redis-server && sudo systemctl start redis
```

**6. Start the API server**
```bash
python3.11 -m uvicorn app.main:app --reload --port 8000
```

**7. Start the Streamlit UI** *(new terminal)*
```bash
python3.11 -m streamlit run streamlit_app.py
```

**8. Open browser**
- 🖥️ Chat UI → http://localhost:8501
- 📖 API Docs → http://localhost:8000/docs

---

### Option 2 — Docker (One Command)

```bash
git clone https://github.com/Rajesh709/weather-ai-agent.git
cd weather-ai-agent
cp .env.example .env   # Add your API keys
docker compose up --build
```

| Service | URL |
|---|---|
| Streamlit UI | http://localhost:8501 |
| FastAPI | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Redis | localhost:6379 |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Health check (API + Redis status) |
| `POST` | `/api/v1/chat` | Send message, get AI response |
| `POST` | `/api/v1/session/clear` | Clear conversation history |
| `GET` | `/api/v1/session/{id}/history` | View session message history |

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the weather in Hyderabad?", "session_id": "my-session"}'
```

**Response:**
```json
{
  "response": "☀️ Current Weather in Hyderabad, IN\nTemperature: 37.7°C (feels like 37.8°C)\nHumidity: 26%\nWind: 3.04 m/s NW\nCondition: Broken Clouds",
  "session_id": "my-session"
}
```

---

## 🔄 How It Works

```
User Message
     ↓
Streamlit UI  ──POST──►  FastAPI  /api/v1/chat
                               ↓
                    Load Redis history (session)
                               ↓
                    LangGraph ReAct Agent
                     ↙           ↘
              GPT-4o-mini    Weather Tools
              (reasoning)   (OWM API calls)
                     ↘           ↙
                    Final AI Response
                               ↓
                    Save to Redis (memory)
                               ↓
Streamlit UI  ◄──────  Response returned
```

---

## 🌍 Environment Variables

```env
# Required
OPENAI_API_KEY=your_openai_key
OPENWEATHER_API_KEY=your_owm_key

# Optional (defaults shown)
OPENAI_MODEL=gpt-4o-mini
OPENWEATHER_BASE_URL=https://api.openweathermap.org
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_TTL=3600
APP_ENV=development
APP_PORT=8000
LOG_LEVEL=INFO
BACKEND_URL=http://localhost:8000
```

---

## 🧪 Run Tests

```bash
pytest                  # Run all tests
pytest -v               # Verbose output
pytest tests/test_weather_tools.py   # Tools only
pytest tests/test_api.py             # API only
```

---

## 🐳 Docker Commands

```bash
docker compose up --build     # Start all services
docker compose up -d          # Run in background
docker compose down           # Stop everything
docker compose logs -f api    # Watch API logs
docker compose logs -f streamlit  # Watch UI logs
```

---

## 📸 Screenshots

### 💬 Chat UI
> Ask anything in plain English — WeatherWise fetches real data and responds intelligently.

### 🔍 API Docs
> Full Swagger UI at http://localhost:8000/docs — test all endpoints directly in browser.

---

## 🛠️ Built With Best Practices

- ✅ Modular architecture (tools / agent / api / memory separated)
- ✅ Async throughout (FastAPI + httpx + redis.asyncio)
- ✅ Retry logic with exponential backoff (tenacity)
- ✅ Custom exception hierarchy
- ✅ Structured JSON logging (structlog)
- ✅ Pydantic v2 settings + validation
- ✅ Type hints across all modules
- ✅ Environment-based config (no hardcoded secrets)
- ✅ Docker-ready with health checks

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## 👤 Author

**Rajesh** — [github.com/Rajesh709](https://github.com/Rajesh709)

> Built with ❤️ using LangGraph, FastAPI, and OpenWeatherMap
