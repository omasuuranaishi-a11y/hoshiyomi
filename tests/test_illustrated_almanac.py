"""Release guard for the illustrated daily morning Story."""
from datetime import date, timedelta
import hashlib
import json

import pytest

from backend import story_automation_four as automation, story_illustrated as book
from backend.story_lunar import moon_lead


def test_jst_countdown():
    # Official Dec 2026 / Jan 2027 JST milestones
    references = {
        '2026-12-01': ('下弦','15:09'), '2026-12-09': ('新月','09:52'),
        '2026-12-17': ('上弦','14:43'), '2026-12-24': ('満月','10:28'),
        '2026-12-31': ('下弦','03:59'), '2027-01-08': ('新月','05:24'),
    }
    for when, (phase, hhmm) in references.items():
        dt=date.fromisoformat(when)
        v=moon_lead(dt)
        assert (v['event'],v['jst'])==(phase, hhmm),v
        assert v['days']==0 and ''.join(v['heading']).startswith('今日は'+phase)
        for d in [1,2]:
            v=moon_lead(dt-timedelta(days=d))
            assert v['days']==d and phase in v['heading'][0] and v['heading'][1]==f'あと{d}日',v
    check = None
    for k in range(730):
        d=date(2026,1,1)+timedelta(days=k)
        curr=moon_lead(d)
        assert 0<=curr['days']<=8 and 'あと0日' not in ''.join(curr['heading']), (d,curr)
        if check and check['days']:
            assert check['date']==curr['date'] and curr['days']==check['days']-1
        if check and not check['days']:
            assert curr['event']=={'新月':'上弦','上弦':'満月','満月':'下弦','下弦':'新月'}[check['event']]
        check=curr


def test_inventory_is_complete_with_distinct_illustrations():
    files = sorted(book.ROOT.glob("*.json"))
    assert len(files) == book.stock()["days"] >= 31
    assert {f.stem for f in files} == {f.stem for f in book.ROOT.glob("*.jpg")}
    hashes = set()
    for n, f in enumerate(files):
        day = book.START + timedelta(days=n)
        data = json.loads(f.read_text(encoding="utf-8"))
        assert data["day"] == f.stem == str(day)
        assert data["art_sha256"] not in hashes
        hashes.add(data["art_sha256"])
    assert book.stock()["through_jst"] == files[-1].stem


@pytest.mark.parametrize("key", sorted(p.stem for p in book.ROOT.glob("*.json")))
def test_actual_morning_preview(monkeypatch, tmp_path, key):
    monkeypatch.setattr(automation, "InstagramPublisher", lambda: pytest.fail("No Instagram in preview"))
    monkeypatch.setattr(automation, "_notify_failure", lambda *args: None)
    day = date.fromisoformat(key)
    record = automation.run_story_slot(day, slot="morning", dry_run=True, generated_root=tmp_path)
    assert record["status"] == "dry_run" and not record.get("media_id")
    assert record["quality_check"]["passed"]
    content = record["content"]
    assert content["copy_version"] == "2026-12-15-illustrated-v5"
    assert content["reading_hour_jst"] == 4 and content["side_mode"] == 0
    assert content["moon_milestone"] == moon_lead(day)
    check = content["render_check"]
    assert check["design"] == "astrology_almanac_2026-12-15_illustrated"
    assert check["illustration_asset"] == key + ".jpg"
    preview = tmp_path / "story_assets" / key / "preview-morning.jpg"
    assert preview.read_bytes() == (book.ROOT / (key + ".jpg")).read_bytes()
    assert check["sha256"] == hashlib.sha256(preview.read_bytes()).hexdigest()
    assert not (tmp_path / "story_runs" / (key + "-morning.json")).exists()


def test_missing_wrong_or_damaged_edition_never_falls_back(tmp_path, monkeypatch):
    from scripts.almanac_sky import calculate
    key = str(book.START)
    content = calculate(key)["sky"]
    target = tmp_path / "out.jpg"
    jpeg = (book.ROOT / f"{key}.jpg").read_bytes()
    original = json.loads((book.ROOT / f"{key}.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(book, "ROOT", tmp_path)
    with pytest.raises(RuntimeError, match="Missing illustrated"):
        book.render(content, book.START, target)
    (tmp_path / f"{key}.jpg").write_bytes(jpeg)
    for change in ({"day": "2026-12-14"}, {"moon": {}}, {"sky": {}}, {"sha256": "bad"}):
        (tmp_path / f"{key}.json").write_text(json.dumps({**original, **change}), encoding="utf-8")
        with pytest.raises(RuntimeError, match="mismatch"):
            book.render(content, book.START, target)
    assert not target.exists()
