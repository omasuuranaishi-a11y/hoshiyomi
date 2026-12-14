"""Calculate the same 04:00 JST sky when typesetting and when publishing."""
import json
import sys
from datetime import date
from backend.story_lunar import moon_lead
from backend.story_program import build_program_content
from backend.story_sky_daily import build_daily_sky


def calculate(key):
    day = date.fromisoformat(key)
    info = build_program_content(build_daily_sky(day, "Asia/Tokyo", 4), "morning")
    return {"sky": info, "moon": moon_lead(day)}


if __name__ == "__main__":
    print(json.dumps({key: calculate(key) for key in sys.argv[1:]}))
