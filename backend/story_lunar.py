"""JST lunar milestones for the illustrated morning almanac."""
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
import swisseph as swe

JST = timezone(timedelta(hours=9))
NAMES = ('新月', '上弦', '満月', '下弦')
DAY = timedelta(days=1)

@lru_cache(maxsize=2048)
def angle(moment):
    utc = moment.astimezone(timezone.utc)
    hour = utc.hour + utc.minute/60 + (utc.second + utc.microsecond/1e6)/3600
    jd = swe.julday(utc.year, utc.month, utc.day, hour)
    def longitude(body):
        return swe.calc_ut(jd, body, swe.FLG_SWIEPH)[0][0]
    return (longitude(swe.MOON)-longitude(swe.SUN)) % 360

def events(day, days):
    # Bracket each 90 degree crossing. Round to the nearest minute as in published calendars.
    start = datetime.combine(day, datetime.min.time(), JST)-timedelta(seconds=30)
    for i in range(days):
        lo = start + i * DAY
        hi = lo + DAY
        a, b = angle(lo), angle(hi)
        delta = (b-a) % 360
        if not 0 < delta < 30:
            raise ValueError('Unexpected lunar motion')
        which = int(a // 90 + 1) % 4
        target = which * 90
        if (target-a) % 360 > delta:
            continue
        for _ in range(25):
            mid = lo + (hi-lo)/2
            if (angle(mid)-target+180) % 360 < 180:
                lo = mid
            else:
                hi = mid
        at = (hi + timedelta(seconds=30)).replace(microsecond=0,second=0)
        yield at, NAMES[which]

def moon_lead(day):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    # Start at the civil day's beginning even when the story goes out after a phase change.
    at, name = next(events(day, 12))
    left = (at.date()-day).days
    label = name + ('の月' if name in ('上弦','下弦') else '')
    parts = ['今日は',label] if left==0 else [label+'まで',f'あと{left}日']
    time_label = f'{at.hour}時{at.minute:02d}分'
    return dict(event=name, date=at.date().isoformat(), jst=at.strftime('%H:%M'),
                days=left, heading=parts, time_label=time_label,
                waxing=angle(datetime.combine(day,datetime.min.time(),JST)+timedelta(hours=4))<180)
