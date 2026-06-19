import uuid
import httpx
import streamlit as st

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WeatherWise AI",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Backend URL (read from env or default) ───────────────────────────────────
import os
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
API_URL = f"{BACKEND_URL}/api/v1"

# ── Session state ─────────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🌤️ WeatherWise AI")
    st.markdown("---")
    st.markdown("**Session ID**")
    st.code(st.session_state.session_id[:8] + "...", language=None)

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        with httpx.Client() as client:
            client.post(f"{API_URL}/session/clear", json={"session_id": st.session_state.session_id})
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.markdown("---")
    st.markdown("### 💡 Example Queries")
    examples = [
        "What's the weather in Hyderabad?",
        "Will it rain tomorrow in Bangalore?",
        "Compare weather between Delhi and Mumbai",
        "Should I carry an umbrella today in Chennai?",
        "Is it good weather for a beach trip in Goa this weekend?",
        "What's the air quality in Pune?",
        "How's the UV index in Jaipur?",
        "What should I wear in Kolkata today?",
    ]
    for example in examples:
        if st.button(f"▶ {example}", use_container_width=True, key=example):
            st.session_state._pending_query = example
            st.rerun()

    st.markdown("---")

    # Health check
    try:
        resp = httpx.get(f"{API_URL}/health", timeout=3)
        health = resp.json()
        status_color = "🟢" if health["status"] == "healthy" else "🟡"
        st.markdown(f"{status_color} **API**: {health['status'].title()}")
        redis_icon = "🟢" if health["redis"] else "🔴"
        st.markdown(f"{redis_icon} **Redis**: {'Connected' if health['redis'] else 'Disconnected'}")
    except Exception:
        st.markdown("🔴 **API**: Offline")

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("🌤️ WeatherWise AI Agent")
st.markdown("Ask me anything about the weather — forecasts, air quality, travel tips, and more.")
st.markdown("---")

# Render chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Handle example button clicks
pending = st.session_state.pop("_pending_query", None)

# Chat input
user_input = st.chat_input("Ask about weather anywhere in the world...") or pending

if user_input:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Call backend
    with st.chat_message("assistant"):
        with st.spinner("Fetching weather data..."):
            try:
                response = httpx.post(
                    f"{API_URL}/chat",
                    json={"message": user_input, "session_id": st.session_state.session_id},
                    timeout=60.0,
                )
                if response.status_code == 200:
                    answer = response.json()["response"]
                else:
                    answer = f"⚠️ Backend error ({response.status_code}): {response.text}"
            except httpx.ConnectError:
                answer = "❌ Cannot connect to the backend. Make sure the API server is running."
            except httpx.TimeoutException:
                answer = "⏱️ Request timed out. The agent is taking too long — please try again."
            except Exception as exc:
                answer = f"❌ Unexpected error: {exc}"

        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
