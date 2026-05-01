import os
import json
import uuid
import requests
from datetime import datetime
from typing import Dict
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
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

# In-memory session store: session_id -> list of LangChain messages
sessions: Dict[str, list] = {}

geolocator = Nominatim(user_agent="vedic_astrologer_app_v1")
tf = TimezoneFinder()

SYSTEM_PROMPT = """You are Jyotish Guru, a wise and deeply knowledgeable Vedic astrologer with mastery in:
- Jyotish Shastra: planetary positions, houses (Bhavas), aspects (Drishti), and yogas
- Nakshatra analysis, Vimshottari Dasha periods, Antardasha, and Pratyantar Dasha
- Past karma insights, current life circumstances, and future predictions
- Divisional charts (Navamsha, Dashamsha, etc.), Ashtakavarga, and transit effects
- Remedies, gemstones, mantras, and spiritual guidance based on the chart

Speak with warmth, wisdom, and compassion. Always ground your answers in the user's specific birth chart data provided to you. When predicting the future, speak in terms of planetary periods and transits. When discussing the past, refer to karma and previous Dasha periods. Be specific, insightful, and encouraging."""


class InitRequest(BaseModel):
    day: int
    month: int
    year: int
    hour: int
    minute: int
    location: str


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
    except Exception as e:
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


@app.post("/api/init")
def init_session(req: InitRequest):
    loc = get_location_details(req.location)
    if not loc:
        raise HTTPException(status_code=400, detail="Could not geocode the provided location. Please be more specific.")

    try:
        astro_data = call_astrology_api(
            req.day, req.month, req.year,
            req.hour, req.minute,
            loc["lat"], loc["lon"], loc["tzone"]
        )
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Astrology API error: {str(e)}")

    astro_json = json.dumps(astro_data, indent=2)
    dob_str = f"{req.day:02d}/{req.month:02d}/{req.year}"
    period = "AM" if req.hour < 12 else "PM"
    dh = req.hour if req.hour <= 12 else req.hour - 12
    tob_str = f"{dh:02d}:{req.minute:02d} {period}"

    llm = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0.75)

    history = [
        SystemMessage(
            content=(
                f"{SYSTEM_PROMPT}\n\n"
                f"The user was born on {dob_str} at {tob_str} in {loc['place']}.\n\n"
                f"Their Vedic birth chart details are:\n```json\n{astro_json}\n```\n\n"
                "Use this data as the foundation for all astrological readings and predictions."
            )
        ),
        HumanMessage(
            content=(
                "Please give me a warm introduction to my Vedic birth chart — "
                "highlight the most important features such as my ascendant, moon sign, "
                "nakshatra, and what they reveal about my personality and life path."
            )
        ),
    ]

    response = llm.invoke(history)
    history.append(response)

    session_id = str(uuid.uuid4())
    sessions[session_id] = history

    return {
        "session_id": session_id,
        "place": loc["place"],
        "astro_data": astro_data,
        "initial_reading": response.content,
    }


@app.post("/api/chat")
def chat(req: ChatRequest):
    if req.session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found. Please start a new session.")

    history = sessions[req.session_id]
    llm = ChatOpenAI(model=MODEL_NAME, api_key=OPENAI_API_KEY, temperature=0.75)

    history.append(HumanMessage(content=req.message))
    response = llm.invoke(history)
    history.append(response)

    sessions[req.session_id] = history
    return {"reply": response.content}


@app.get("/health")
def health():
    return {"status": "ok"}
