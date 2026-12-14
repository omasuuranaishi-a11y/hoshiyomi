"""Deliver the exact typeset page for the JST day after checking its live ephemeris."""
from __future__ import annotations

from datetime import date, timedelta
import json
from pathlib import Path

from .story_delivery import inspect_story_image
from .story_lunar import moon_lead

START = date(2026, 12, 15)
DESIGN = "astrology_almanac_2026-12-15_illustrated"
COPY_VERSION = "2026-12-15-illustrated-v5"
ROOT = Path(__file__).parent / "assets" / "almanac-illustrated"


def stock():
    day = START
    while (ROOT / f"{day}.json").is_file() and (ROOT / f"{day}.jpg").is_file():
        day += timedelta(days=1)
    return {
        "design": DESIGN, "copy_version": COPY_VERSION, "effective_from_jst": str(START),
        "through_jst": str(day - timedelta(days=1)), "days": (day - START).days,
    }


def expected_sky(content):
    aspect = content.get("aspect") or {}
    return {
        "moon_sign": content["moon_sign"], "moon_line": content["moon_line"],
        "illumination": content["illumination"],
        "planets": aspect.get("planets"), "aspect": aspect.get("aspect"),
    }


def render(content, day, path):
    # A missing page must never select an old photo or another day's illustration.
    entry = ROOT / f"{day}.json"
    jpeg = ROOT / f"{day}.jpg"
    if not entry.is_file() or not jpeg.is_file():
        raise RuntimeError(f"Missing illustrated almanac for {day}")
    issue = json.loads(entry.read_text(encoding="utf-8"))
    lead = moon_lead(day)
    if (content["slot"] != "morning" or issue["day"] != str(day)
            or issue["design"] != DESIGN or issue["moon"] != lead
            or issue["sky"] != expected_sky(content)):
        raise RuntimeError(f"Almanac date or sky mismatch for {day}")

    payload = jpeg.read_bytes()
    check = inspect_story_image(payload)
    if (check["sha256"] != issue["sha256"] or (check["width"], check["height"]) != (1080, 1920)
            or not issue["layout"]["overlap_free"] or issue["layout"]["minimum_px"] < 32
            or issue["layout"]["body_px"] < 38):
        raise RuntimeError(f"Almanac image or layout mismatch for {day}")
    content.update(
        title="月と暦", copy_version=COPY_VERSION, reading_hour_jst=4,
        scene_key=f"illustrated-{day}", design_variant=DESIGN,
        moon_milestone=lead, calendar=issue["calendar"], headline=issue["headline"],
        hint="".join(issue["reading"]), season_note="".join(issue["season_lines"]),
        season_title=issue["season"], thinking=issue["action"], star_words=issue["action"],
        render_check={
            **issue["layout"], "design": DESIGN, "illustration_asset": jpeg.name,
            "sha256": check["sha256"], "art_sha256": issue["art_sha256"],
        },
    )
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(payload)
    return output
