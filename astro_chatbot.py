import os
import json
import re
import requests
from datetime import datetime
from dotenv import load_dotenv
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
from pytz import timezone as pytz_timezone
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ASTROLOGY_API_KEY = os.getenv("ASTROLOGY_API_KEY")
ASTROLOGY_API_URL = "https://json.astrologyapi.com/v1/astro_details"
MODEL_NAME = "gpt-5-nano"

STATE_COLLECT_DOB = "collect_dob"
STATE_COLLECT_TIME = "collect_time"
STATE_COLLECT_LOCATION = "collect_location"
STATE_READY = "ready"

SYSTEM_PROMPT = """you are a vedic astrologer you will give predictions on past , present and future

Speak with warmth, wisdom, and compassion. Always ground your answers in the user's specific birth chart data provided to you. When predicting the future, speak in terms of planetary periods and transits. When discussing the past, refer to karma and previous Dasha periods. Be specific, insightful, and encouraging."""


class VedicAstrologerBot:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=MODEL_NAME,
            api_key=OPENAI_API_KEY,
            temperature=0.75,
        )
        self.state = STATE_COLLECT_DOB
        self.user_data = {}
        self.astro_data = None
        self.conversation_history = []
        self.geolocator = Nominatim(user_agent="vedic_astrologer_bot_v1")
        self.tf = TimezoneFinder()

    def get_location_details(self, location_str: str):
        try:
            location = self.geolocator.geocode(location_str, timeout=10)
            if not location:
                return None
            lat = location.latitude
            lon = location.longitude
            tz_str = self.tf.timezone_at(lng=lon, lat=lat)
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

    def call_astrology_api(self) -> dict:
        payload = {
            "day": self.user_data["day"],
            "month": self.user_data["month"],
            "year": self.user_data["year"],
            "hour": self.user_data["hour"],
            "min": self.user_data["min"],
            "lat": self.user_data["lat"],
            "lon": self.user_data["lon"],
            "tzone": self.user_data["tzone"],
        }
        headers = {
            "x-astrologyapi-key": ASTROLOGY_API_KEY,
            "Content-Type": "application/json",
        }
        resp = requests.post(ASTROLOGY_API_URL, headers=headers, json=payload, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def parse_date(self, text: str):
        months_map = {
            "january": 1, "february": 2, "march": 3, "april": 4,
            "may": 5, "june": 6, "july": 7, "august": 8,
            "september": 9, "october": 10, "november": 11, "december": 12,
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        }
        t = text.lower().strip()

        # DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY
        m = re.search(r"\b(\d{1,2})[/\-\.](\d{1,2})[/\-\.](\d{4})\b", t)
        if m:
            return int(m.group(1)), int(m.group(2)), int(m.group(3))

        # DD MonthName YYYY
        m = re.search(
            r"\b(\d{1,2})\s+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?"
            r"|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{4})\b",
            t,
        )
        if m:
            return int(m.group(1)), months_map[m.group(2).lower()], int(m.group(3))

        # MonthName DD, YYYY
        m = re.search(
            r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?"
            r"|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(\d{1,2})[,\s]+(\d{4})\b",
            t,
        )
        if m:
            return int(m.group(2)), months_map[m.group(1).lower()], int(m.group(3))

        return None

    def parse_time(self, text: str):
        t = text.lower().strip()
        m = re.search(r"\b(\d{1,2}):(\d{2})\s*(am|pm)?\b", t)
        if m:
            hour = int(m.group(1))
            minute = int(m.group(2))
            period = m.group(3)
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            return hour, minute
        # Plain number like "14 hours 30" or "2 am"
        m = re.search(r"\b(\d{1,2})\s*(am|pm)\b", t)
        if m:
            hour = int(m.group(1))
            period = m.group(2)
            minute = 0
            if period == "pm" and hour != 12:
                hour += 12
            elif period == "am" and hour == 12:
                hour = 0
            return hour, minute
        return None

    def chat(self, user_input: str) -> str:
        user_input = user_input.strip()

        if self.state == STATE_COLLECT_DOB:
            result = self.parse_date(user_input)
            if result:
                day, month, year = result
                if 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100:
                    self.user_data["day"] = day
                    self.user_data["month"] = month
                    self.user_data["year"] = year
                    self.state = STATE_COLLECT_TIME
                    return (
                        f"Thank you. I have noted your date of birth as "
                        f"{day:02d}/{month:02d}/{year}.\n\n"
                        "Now please tell me your time of birth (e.g., 10:30 AM or 22:45)."
                    )
            return (
                "I could not recognise that date. Please provide your date of birth in a clear format,\n"
                "such as DD/MM/YYYY (e.g., 11/03/1996) or '11 March 1996'."
            )

        if self.state == STATE_COLLECT_TIME:
            result = self.parse_time(user_input)
            if result:
                hour, minute = result
                if 0 <= hour <= 23 and 0 <= minute <= 59:
                    self.user_data["hour"] = hour
                    self.user_data["min"] = minute
                    self.state = STATE_COLLECT_LOCATION
                    period = "AM" if hour < 12 else "PM"
                    display_hour = hour if hour <= 12 else hour - 12
                    return (
                        f"Noted. Time of birth: {display_hour:02d}:{minute:02d} {period}.\n\n"
                        "Please tell me your place of birth — provide the city and country "
                        "(e.g., 'Mumbai, India' or 'New York, USA')."
                    )
            return (
                "I could not parse that time. Please use a format like '10:30 AM', '22:45', or '2 PM'."
            )

        if self.state == STATE_COLLECT_LOCATION:
            location_details = self.get_location_details(user_input)
            if location_details:
                self.user_data.update(location_details)
                try:
                    self.astro_data = self.call_astrology_api()
                except requests.exceptions.RequestException as e:
                    return (
                        f"There was an error fetching your birth chart from the astrology API: {e}\n"
                        "Please check your API key and try again."
                    )

                astro_json = json.dumps(self.astro_data, indent=2)
                dob_str = (
                    f"{self.user_data['day']:02d}/{self.user_data['month']:02d}/{self.user_data['year']}"
                )
                hour = self.user_data["hour"]
                minute = self.user_data["min"]
                period = "AM" if hour < 12 else "PM"
                dh = hour if hour <= 12 else hour - 12
                tob_str = f"{dh:02d}:{minute:02d} {period}"

                self.conversation_history = [
                    SystemMessage(
                        content=(
                            f"{SYSTEM_PROMPT}\n\n"
                            f"The user was born on {dob_str} at {tob_str} in {location_details['place']}.\n\n"
                            f"Their Vedic birth chart details retrieved from the astrology API are:\n"
                            f"```json\n{astro_json}\n```\n\n"
                            "Use this data as the foundation for all your astrological readings and predictions."
                        )
                    )
                ]

                intro_msg = HumanMessage(
                    content=(
                        "Please give me a warm introduction to my Vedic birth chart — "
                        "highlight the most important features such as my ascendant, moon sign, "
                        "nakshatra, and what they reveal about my personality and life path."
                    )
                )
                self.conversation_history.append(intro_msg)
                response = self.llm.invoke(self.conversation_history)
                self.conversation_history.append(response)
                self.state = STATE_READY

                return (
                    f"Birth chart retrieved for {location_details['place']}.\n\n"
                    + response.content
                )
            return (
                "I could not locate that place. Please be more specific, "
                "e.g., 'Ranchi, Jharkhand, India' or 'Chicago, USA'."
            )

        if self.state == STATE_READY:
            self.conversation_history.append(HumanMessage(content=user_input))
            response = self.llm.invoke(self.conversation_history)
            self.conversation_history.append(response)
            return response.content

        return "Something went wrong. Please restart the chatbot."


def main():
    print("=" * 65)
    print("           JYOTISH GURU — Vedic Astrology Chatbot")
    print("=" * 65)
    print()
    print("Namaste! I am Jyotish Guru, your personal Vedic astrologer.")
    print("Through the ancient science of Jyotish, I will reveal insights")
    print("about your past, present, and future.")
    print()
    print("To begin, please provide your date of birth.")
    print("(Formats accepted: DD/MM/YYYY, '11 March 1996', 'March 11, 1996')")
    print()
    print("Type 'quit' or 'exit' at any time to end the session.")
    print("-" * 65)
    print()

    bot = VedicAstrologerBot()

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nJyotish Guru: Farewell! May the stars guide your path.")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "bye", "goodbye"}:
            print("\nJyotish Guru: Farewell! May the stars guide your path.")
            break

        response = bot.chat(user_input)
        print(f"\nJyotish Guru: {response}\n")


if __name__ == "__main__":
    main()
