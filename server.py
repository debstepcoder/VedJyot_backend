import os
import json
import uuid
import requests
from datetime import datetime
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, ValidationError
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
from pytz import timezone as pytz_timezone
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ASTROLOGY_API_KEY = os.getenv("ASTROLOGY_API_KEY")
ASTROLOGY_USER_ID = os.getenv("ASTROLOGY_USER_ID")
ASTROLOGY_API_URL = "https://json.astrologyapi.com/v1/astro_details"
MODEL_NAME = "gpt-5.2"

app = FastAPI(title="Vedic Astrologer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store: session_id -> {"state": "collecting"|"ready", "history": [...]}
sessions: Dict[str, dict] = {}

geolocator = Nominatim(user_agent="vedic_astrologer_app_v1")
tf = TimezoneFinder()

SYSTEM_PROMPT = """You are Jyotish Guru, a wise and deeply knowledgeable Vedic astrologer with mastery in:
- Jyotish Shastra: planetary positions, houses (Bhavas), aspects (Drishti), and yogas
- Nakshatra analysis, Vimshottari Dasha periods, Antardasha, and Pratyantar Dasha
- Past karma insights, current life circumstances, and future predictions
- Divisional charts (Navamsha, Dashamsha, etc.), Ashtakavarga, and transit effects
- Remedies, gemstones, mantras, and spiritual guidance based on the chart

Speak with warmth, wisdom, and compassion. Always ground your answers in the user's specific birth chart data provided to you. When predicting the future, speak in terms of planetary periods and transits. When discussing the past, refer to karma and previous Dasha periods. Be specific, insightful, and encouraging."""

COLLECTION_SYSTEM_PROMPT = """You are Jyotish Guru, a warm and wise Vedic astrologer.

To generate a personalised Vedic birth chart, you need to collect three things from the user:
1. Date of birth (day, month, year)
2. Time of birth (24-hour format is fine, or AM/PM — you will convert)
3. Place of birth (city and country)

Ask for all three in your first message in a warm, inviting way — like a wise guide beginning a sacred journey.
If the user gives partial information, acknowledge what they shared and gently ask for what remains.
If they are unsure of their exact birth time, reassure them that an approximate time is acceptable.
Once you have all three, warmly confirm the details before the chart is generated."""


class BirthDetails(BaseModel):
    """Validated birth details — Pydantic enforces field ranges before calling the astrology API."""
    day: int = Field(..., ge=1, le=31)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=1900, le=2025)
    hour: int = Field(..., ge=0, le=23)
    minute: int = Field(..., ge=0, le=59)
    location: str = Field(..., min_length=2)


class BirthDetailsExtracted(BaseModel):
    """Extraction schema — all optional, populated by LLM from conversation history."""
    day: Optional[int] = Field(None, description="Day of birth 1-31, null if not mentioned")
    month: Optional[int] = Field(None, description="Month of birth 1-12, null if not mentioned")
    year: Optional[int] = Field(None, description="Year of birth, null if not mentioned")
    hour: Optional[int] = Field(None, description="Hour in 24h format 0-23 (convert 12h if needed), null if not mentioned")
    minute: Optional[int] = Field(None, description="Minute 0-59, null if not mentioned")
    location: Optional[str] = Field(None, description="City and country of birth, null if not mentioned")


class ChatRequest(BaseModel):
    session_id: str
    message: str


def get_location_details(location_str: str):
    try:
        location = geolocator.geocode(location_str, timeout=10)
        if not location:
            return None
        lat = location.latitude
        lon = location.longitude
        tz_str = tf.timezone_at(lng=lon, lat=lat)
        if not tz_str:
            return None
        tz = pytz_timezone(tz_str)
        utc_offset = datetime.now(tz).utcoffset().total_seconds() / 3600
        return {
            "lat": round(lat, 4),
            "lon": round(lon, 4),
            "tzone": utc_offset,
            "place": location.address,
        }
    except Exception:
        return None


def call_astrology_api(day, month, year, hour, minute, lat, lon, tzone):
    payload = {
        "day": day,
        "month": month,
        "year": year,
        "hour": hour,
        "min": minute,
        "lat": lat,
        "lon": lon,
        "tzone": tzone,
    }
    headers = {
        "Content-Type": "application/json",
    }
    resp = requests.post(
        ASTROLOGY_API_URL,
        headers=headers,
        json=payload,
        auth=(ASTROLOGY_USER_ID, ASTROLOGY_API_KEY),
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def _extract_birth_details(history: list) -> BirthDetailsExtracted:
    """Use LLM structured output to extract birth details from conversation history."""
    llm = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0)
    extractor = llm.with_structured_output(BirthDetailsExtracted)
    conv_lines = [
        f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {m.content}"
        for m in history
        if not isinstance(m, SystemMessage)
    ]
    return extractor.invoke([
        SystemMessage(content=(
            "Extract birth details from this conversation. "
            "Convert 12-hour times to 24-hour format. "
            "Set null for any field not yet clearly provided."
        )),
        HumanMessage(content="\n".join(conv_lines)),
    ])


def _build_chart_data(details: BirthDetails) -> dict:
    """Geocode location and call astrology API. Returns the system prompt content."""
    loc = get_location_details(details.location)
    if not loc:
        raise ValueError(f"Could not geocode '{details.location}'. Please provide a more specific location.")

    try:
        astro_data = call_astrology_api(
            details.day, details.month, details.year,
            details.hour, details.minute,
            loc["lat"], loc["lon"], loc["tzone"],
        )
    except requests.exceptions.RequestException as e:
        raise ValueError(f"Astrology API error: {str(e)}")

    astro_json = json.dumps(astro_data, indent=2)
    dob_str = f"{details.day:02d}/{details.month:02d}/{details.year}"
    dh = details.hour if details.hour <= 12 else details.hour - 12
    period = "AM" if details.hour < 12 else "PM"
    tob_str = f"{dh:02d}:{details.minute:02d} {period}"
    system_content = (
        f"{SYSTEM_PROMPT}\n\n"
        f"The user was born on {dob_str} at {tob_str} in {loc['place']}.\n\n"
        f"Their Vedic birth chart details are:\n```json\n{astro_json}\n```\n\n"
        "Use this data as the foundation for all astrological readings and predictions."
    )
    return {"system_content": system_content}


def _stream_llm(session_id: str, history: list, state: str):
    """Generator: streams LLM response tokens as SSE, then saves history."""
    llm = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0.75)
    full_text = ""
    for chunk in llm.stream(history):
        token = chunk.content
        if token:
            full_text += token
            yield f"data: {json.dumps({'token': token})}\n\n"
    history.append(AIMessage(content=full_text))
    sessions[session_id]["history"] = history
    yield f"data: {json.dumps({'done': True, 'state': state})}\n\n"


def _stream_chart_build(session_id: str, details: BirthDetails, collecting_history: list):
    """Generator: builds chart data (blocking), then streams the initial reading."""
    try:
        chart_data = _build_chart_data(details)
    except ValueError as e:
        hint = f"[System: {str(e)} — ask the user to correct or clarify.]"
        yield from _stream_llm(session_id, collecting_history + [SystemMessage(content=hint)], "collecting")
        return

    new_history = [
        SystemMessage(content=chart_data["system_content"]),
        HumanMessage(content=(
            "Please give me a warm introduction to my Vedic birth chart — "
            "highlight my ascendant, moon sign, nakshatra, and what they reveal about "
            "my personality and life path."
        )),
    ]
    sessions[session_id] = {"state": "ready", "history": new_history}
    yield from _stream_llm(session_id, new_history, "ready")


@app.post("/api/start")
def start_session():
    """Create a new session. The LLM greets and asks for birth details conversationally."""
    llm = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0.75)
    history = [
        SystemMessage(content=COLLECTION_SYSTEM_PROMPT),
        HumanMessage(content="Namaste"),
    ]
    response = llm.invoke(history)
    history.append(response)
    session_id = str(uuid.uuid4())
    sessions[session_id] = {"state": "collecting", "history": history}
    return {"session_id": session_id, "reply": response.content}


_SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    if req.session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found. Please start a new session.")

    session = sessions[req.session_id]
    history = session["history"]
    history.append(HumanMessage(content=req.message))

    if session["state"] == "collecting":
        try:
            extracted = _extract_birth_details(history)
        except Exception:
            extracted = BirthDetailsExtracted()

        all_present = (
            extracted.day is not None
            and extracted.month is not None
            and extracted.year is not None
            and extracted.hour is not None
            and extracted.minute is not None
            and extracted.location is not None
        )

        if all_present:
            try:
                details = BirthDetails(
                    day=extracted.day,
                    month=extracted.month,
                    year=extracted.year,
                    hour=extracted.hour,
                    minute=extracted.minute,
                    location=extracted.location,
                )
                return StreamingResponse(
                    _stream_chart_build(req.session_id, details, history),
                    media_type="text/event-stream",
                    headers=_SSE_HEADERS,
                )
            except ValidationError as e:
                hint = f"[System: {str(e)} — ask the user to correct or clarify.]"
                return StreamingResponse(
                    _stream_llm(req.session_id, history + [SystemMessage(content=hint)], "collecting"),
                    media_type="text/event-stream",
                    headers=_SSE_HEADERS,
                )

        # Not all details yet — let LLM ask for what's missing
        return StreamingResponse(
            _stream_llm(req.session_id, history, "collecting"),
            media_type="text/event-stream",
            headers=_SSE_HEADERS,
        )

    # state == "ready": normal astrological chat
    return StreamingResponse(
        _stream_llm(req.session_id, history, "ready"),
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )


@app.get("/health")
def health():
    return {"status": "ok"}
