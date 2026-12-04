"""Deterministic rule checks. No model involved."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
REF_MONDAY = date(2026, 12, 7)  # a week with no DST change in any zone we see
MIN_OVERLAP = 60


def load_areas(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return {a["area_id"]: a for a in d["areas"]}, d


def age_on(dob, asof):
    return asof.year - dob.year - ((asof.month, asof.day) < (dob.month, dob.day))


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y, mo = y + d.year, mo + 1
    for day in (d.day, 28):
        try:
            return date(y, mo, day)
        except ValueError:
            continue


def _hm(s):
    h, m = str(s).split(":")
    return int(h), int(m)


def _span(day, f, t, tz):
    """Window in REF_MONDAY's week; 'to' <= 'from' (e.g. 00:00) means the next day."""
    base = REF_MONDAY + timedelta(days=DAYS.index(day))
    fh, fm = _hm(f)
    th, tm = _hm(t)
    s = datetime(base.year, base.month, base.day, fh, fm, tzinfo=tz)
    e = datetime(base.year, base.month, base.day, th, tm, tzinfo=tz)
    if e <= s:
        e += timedelta(days=1)
    return s, e


def check_availability(app, area, slot_tz_name):
    av = app["availability"]
    if not av["windows"]:
        note = f" (notes: '{av['notes']}')" if av["notes"] else ""
        return "unclear", "no availability windows given" + note
    if not av["timezone"]:
        return "unclear", "applicant gave no time zone, so windows cannot be compared"
    try:
        atz, stz = ZoneInfo(av["timezone"]), ZoneInfo(slot_tz_name)
    except Exception:
        return "unclear", f"unknown time zone '{av['timezone']}'"
    best, best_txt = 0, ""
    for w in av["windows"]:
        try:
            ws, we = _span(w["day"], w["from"], w["to"], atz)
        except Exception:
            return "unclear", f"unreadable window {w}"
        for d, f, t in area["open_slots"]:
            ss0, se0 = _span(d, f, t, stz)
            for shift in (-7, 0, 7):  # week wrap after zone conversion
                ss, se = ss0 + timedelta(days=shift), se0 + timedelta(days=shift)
                mins = (min(we, se) - max(ws, ss)).total_seconds() / 60
                if mins > best:
                    best, best_txt = mins, f"{d} {f}-{t}"
    if best >= MIN_OVERLAP:
        return "pass", f"{int(best)} min overlap with {best_txt} ({slot_tz_name})"
    return "fail", f"best overlap {int(best)} min (need {MIN_OVERLAP}); compared in {slot_tz_name}"


def check_application(app, areas, meta):
    """Rows: (application_id, area_id, check, result, detail)."""
    asof = date.fromisoformat(meta["as_of"])
    rows, aid = [], app["application_id"]
    try:
        age = age_on(date.fromisoformat(app["applicant"]["date_of_birth"]), asof)
    except Exception:
        age = None
    g = app["guardian"]
    has_guardian = bool(g and str(g.get("name", "")).strip())
    for area_id in app["requested_areas"]:
        a = areas.get(area_id)
        if a is None:
            rows.append((aid, area_id, "area_open", "unclear", "unknown area_id; not in areas.json"))
            continue
        if a["status"] != "open":
            extra = f" until {a['closed_until']}" if a.get("closed_until") else ""
            rows.append((aid, area_id, "area_open", "fail", f"area is {a['status']}{extra}. {a.get('note', '')}".strip()))
            continue
        rows.append((aid, area_id, "area_open", "pass", "area is open"))
        if age is None:
            rows.append((aid, area_id, "age", "unclear", "date of birth missing or unreadable"))
        elif age < a["min_age"]:
            rows.append((aid, area_id, "age", "fail", f"age {age} is below minimum {a['min_age']}"))
        elif age < a["guardian_below"] and not has_guardian:
            rows.append((aid, area_id, "age", "fail", f"age {age} is under {a['guardian_below']} and no named guardian"))
        elif age < a["guardian_below"]:
            rows.append((aid, area_id, "age", "pass", f"age {age}; guardian named ({g['name']})"))
        else:
            rows.append((aid, area_id, "age", "pass", f"age {age} meets minimum {a['min_age']}"))
        # induction valid 12 months from completion (expires on the anniversary)
        res, detail = "fail", f"no {a['induction']} on record"
        for ind in app["inductions"]:
            if ind.get("induction") != a["induction"]:
                continue
            try:
                done = date.fromisoformat(str(ind.get("completed_on")))
            except Exception:
                res, detail = "unclear", "induction record has an unreadable date"
                continue
            exp = add_months(done, 12)
            if done > asof:
                res, detail = "unclear", f"completed_on {done} is in the future"
            elif asof < exp:
                res, detail = "pass", f"{a['induction']} completed {done}, valid until {exp}"
                break
            else:
                res, detail = "fail", f"{a['induction']} completed {done}, expired {exp}"
        rows.append((aid, area_id, "induction", res, detail))
        res, det = check_availability(app, a, meta["slot_timezone"])
        rows.append((aid, area_id, "availability", res, det))
    return rows
