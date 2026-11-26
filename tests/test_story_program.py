from datetime import date,timedelta
import json
import pytest
from backend.story_program import (
    START,DICTIONARY,HOROSCOPE_COPY_START,HOROSCOPE_COPY_VERSION,
    LEGACY_HOUSE_OPENINGS,SIGN_NAMES,VERSION,build_program_content,
)
import backend.story_automation_four as automation


def sky(day):
    return {"target_date":str(day),"positions":[{"planet":"太陽","longitude":165},{"planet":"月","longitude":150}],"moon":{"sign":"乙女座"},"moon_phase":{"name":"新月","illumination_percent":0},"moon_ingress":None,"major_aspects":[]}


def test_rollout_starts_with_column_not_morning_backfill():
    assert build_program_content(sky(START-timedelta(days=1)),"night") is None
    assert build_program_content(sky(START),"morning") is None
    assert build_program_content(sky(START),"noon") is None
    assert build_program_content(sky(START),"night")["content_kind"]=="column_20260907"
    assert build_program_content(sky(START),"evening")["content_kind"]=="dictionary_20260907"
    assert build_program_content(sky(START+timedelta(days=1)),"noon")["content_kind"]=="horoscope_20260907"


def test_dictionary_two_distinct_rounds_include_numerology_and_runes():
    assert len(DICTIONARY["cycle"])==7
    assert {"numerology","runes"} <= set(DICTIONARY["cycle"])
    assert "palmistry" not in DICTIONARY["cycle"]
    posts=[build_program_content(sky(START+timedelta(days=i)),"evening") for i in range(28)]
    assert len({p["headline"] for p in posts})==28
    assert all([p["cycle_index"] for p in posts[start:start+7]]==list(range(7)) for start in range(0,28,7))
    assert [p["round_index"] for p in posts[::7]]==list(range(4))
    added=posts[14:]
    astrology_or_tarot=sum(("占星術" in p["category"] and "ルネーション" not in p["category"]) or "タロット" in p["category"] for p in added)
    assert astrology_or_tarot==11
    assert all("手相" not in p["category"] for p in posts)


def test_twelve_signs_use_sky_positions_in_zodiac_order():
    facts=sky(START+timedelta(days=1))
    post=build_program_content(facts,"noon")
    assert [p["sign"] for p in post["items"]]==list(SIGN_NAMES)
    assert len({p["house"] for p in post["items"]})==12
    assert post["items"][5]["house"]==1
    assert post["source_positions"]==facts["positions"]
    assert post["reading_hour_jst"]==5


def test_daily_life_copy_starts_on_september_30_and_changes_each_day():
    before=build_program_content(sky(HOROSCOPE_COPY_START-timedelta(days=1)),"noon")
    first=build_program_content(sky(HOROSCOPE_COPY_START),"noon")
    second=build_program_content(sky(HOROSCOPE_COPY_START+timedelta(days=1)),"noon")
    assert before["copy_version"]==VERSION
    assert before["items"][0]["text"].startswith(LEGACY_HOUSE_OPENINGS[before["items"][0]["house"]-1])
    assert first["copy_version"]==HOROSCOPE_COPY_VERSION
    assert first["items"][0]["text"]!=second["items"][0]["text"]
    assert all(item["text"].count("。")==2 for item in first["items"])
    five_days=[build_program_content(sky(HOROSCOPE_COPY_START+timedelta(days=i)),"noon")["items"][0]["text"] for i in range(5)]
    assert len(set(five_days))==5


@pytest.mark.parametrize("slot,hour",[("morning",4),("noon",5),("night",11),("evening",17)])
def test_preview_uses_slot_hour_without_overwriting_live_record(monkeypatch,tmp_path,slot,hour):
    day=START+timedelta(days=1)
    record=tmp_path/"story_runs"/f"{day}-{slot}.json"
    record.parent.mkdir(parents=True)
    original=json.dumps({"status":"published","media_id":"existing","slot":slot})
    record.write_text(original,encoding="utf-8")
    image=tmp_path/"story_assets"/str(day)/f"{slot}.jpg"
    image.parent.mkdir(parents=True)
    image.write_bytes(b"live-image-must-not-change")
    hours=[]
    monkeypatch.setattr(automation,"build_daily_sky",lambda target,reading_hour: hours.append(reading_hour) or sky(target))
    monkeypatch.setattr(automation,"render_slot_story",lambda *args: args[-1])
    monkeypatch.setattr(automation,"validate_story_asset",lambda *args:{"passed":True})
    monkeypatch.setattr(automation,"InstagramPublisher",lambda:pytest.fail("Preview must not contact Instagram"))
    result=automation.run_story_slot(day,slot=slot,dry_run=True,generated_root=tmp_path)
    assert hours==[hour]
    assert result["status"]=="dry_run"
    assert result["asset_url"].endswith(f"preview-{slot}.jpg")
    assert record.read_text(encoding="utf-8")==original
    assert image.read_bytes()==b"live-image-must-not-change"
    assert (record.parent/f"{day}-{slot}-preview.json").exists()


def test_published_marker_skips_before_generating_or_posting(monkeypatch,tmp_path):
    record=tmp_path/"story_runs"/f"{START}-night.json"
    record.parent.mkdir(parents=True)
    record.write_text(json.dumps({"status":"published","media_id":"existing"}),encoding="utf-8")
    monkeypatch.setattr(automation,"build_daily_sky",lambda *args,**kwargs:pytest.fail("Already published must skip"))
    result=automation.run_story_slot(START,slot="night",generated_root=tmp_path)
    assert result["skipped"] and result["media_id"]=="existing"


@pytest.mark.parametrize("slot", ["noon", "evening"])
@pytest.mark.parametrize("force", [False, True])
def test_stopped_slots_never_generate_or_publish(monkeypatch, tmp_path, slot, force):
    monkeypatch.setattr(automation, "build_daily_sky",
                        lambda *args, **kwargs: pytest.fail("Stopped slot must not generate"))
    monkeypatch.setattr(automation, "InstagramPublisher",
                        lambda: pytest.fail("Stopped slot must not contact Instagram"))
    with pytest.raises(ValueError, match="Only the 04:00 almanac"):
        automation.run_story_slot("2026-11-11", slot=slot, force=force, generated_root=tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("target", ["2026-11-27", "2026-12-17", "2027-01-11"])
def test_daily_almanac_keeps_the_photo_after_the_trial(monkeypatch, tmp_path, target):
    from PIL import Image, ImageChops, ImageStat
    from backend.story_almanac import PHOTO_DAILY_DESIGN, PHOTO_TRIAL_ASSETS

    monkeypatch.setattr(automation, "build_daily_sky",
                        lambda day, **kwargs: sky(day))
    monkeypatch.setattr(automation, "InstagramPublisher",
                        lambda: pytest.fail("Preview must not contact Instagram"))
    result = automation.run_story_slot(target, slot="morning", dry_run=True, generated_root=tmp_path)
    check = result["content"]["render_check"]
    assert result["quality_check"]["passed"]
    assert check["design"] == PHOTO_DAILY_DESIGN
    with Image.open(result["asset_file"]) as rendered, Image.open(PHOTO_TRIAL_ASSETS / check["photo_asset"]) as photo:
        difference = ImageChops.difference(rendered.crop((404, 337, 986, 617)), photo)
        assert max(ImageStat.Stat(difference).mean) < 3
