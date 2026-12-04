"""Read, validate and de-duplicate applications. Never raises on a bad line."""
import json, re, unicodedata
from datetime import datetime, timezone

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u200e\u200f\u2060\ufeff"), None)


def clean_str(v):
    """NFKC-normalise, drop zero-width characters, trim."""
    if not isinstance(v, str):
        return ""
    return unicodedata.normalize("NFKC", v).translate(ZERO_WIDTH).strip()


def norm_name(v):
    return re.sub(r"\s+", " ", clean_str(v)).casefold()


def parse_ts(v):
    try:
        return datetime.fromisoformat(clean_str(v).replace("Z", "+00:00"))
    except Exception:
        return datetime.min.replace(tzinfo=timezone.utc)


def validate(obj):
    """Return (normalised_app, None) or (None, reason)."""
    if not isinstance(obj, dict):
        return None, "line is not a JSON object"
    app_id = clean_str(obj.get("application_id"))
    if not app_id:
        return None, "missing application_id"
    ap = obj.get("applicant")
    if not isinstance(ap, dict):
        return None, "missing applicant object"
    name = clean_str(ap.get("name"))
    if not name:
        return None, "missing applicant name"
    email, phone = clean_str(ap.get("email")).lower(), clean_str(ap.get("phone"))
    if not email and not phone:
        return None, "no contact method (email and phone both empty)"
    areas_raw = obj.get("requested_areas")
    areas = []
    if isinstance(areas_raw, list):
        for a in areas_raw:
            a = clean_str(a).upper()
            if a and a not in areas:
                areas.append(a)
    if not areas:
        return None, "no requested areas"
    avail = obj.get("availability") if isinstance(obj.get("availability"), dict) else {}
    wl = avail.get("windows")
    windows = [w for w in wl if isinstance(w, dict)] if isinstance(wl, list) else []
    il = obj.get("inductions")
    inds = [i for i in il if isinstance(i, dict)] if isinstance(il, list) else []
    g = obj.get("guardian") if isinstance(obj.get("guardian"), dict) else None
    app = {
        "application_id": app_id,
        "submitted_at": clean_str(obj.get("submitted_at")),
        "channel": clean_str(obj.get("channel")),
        "applicant": {"name": name, "email": email, "phone": phone,
                      "date_of_birth": clean_str(ap.get("date_of_birth")),
                      "stated_age": ap.get("stated_age")},
        "guardian": g,
        "requested_areas": areas,
        "availability": {"timezone": clean_str(avail.get("timezone")) or None,
                         "windows": windows, "notes": clean_str(avail.get("notes"))},
        "experience": obj.get("experience") if isinstance(obj.get("experience"), str) else "",
        "project_idea": obj.get("project_idea") if isinstance(obj.get("project_idea"), str) else "",
        "inductions": inds,
        "emergency_contact": obj.get("emergency_contact") if isinstance(obj.get("emergency_contact"), dict) else None,
    }
    return app, None


def person_key(app):
    """Same person = same normalised name + date of birth. Email alone is NOT
    used: families share one address (e.g. two Kulkarni siblings)."""
    a = app["applicant"]
    dob = a["date_of_birth"] or a["email"] or a["phone"]
    return (norm_name(a["name"]), dob)


def load_applications(path):
    """Returns (current, rejected, superseded).
    rejected: [(line_number, application_id, reason)]; superseded: [(id, replaced_by)]."""
    valid, rejected = [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception as e:
                rejected.append((n, "", f"invalid JSON: {str(e)[:80]}"))
                continue
            app, why = validate(obj)
            if why:
                aid = clean_str(obj.get("application_id")) if isinstance(obj, dict) else ""
                rejected.append((n, aid, why))
                continue
            app["_line"] = n
            valid.append(app)
    # an id reused by a different person is a data error, not a re-application
    owner, ok = {}, []
    for app in valid:
        k = person_key(app)
        if owner.setdefault(app["application_id"], k) != k:
            rejected.append((app["_line"], app["application_id"], "application_id already used by a different applicant"))
        else:
            ok.append(app)
    groups = {}
    for app in ok:
        groups.setdefault(person_key(app), []).append(app)
    current, superseded = [], []
    for grp in groups.values():
        grp.sort(key=lambda a: (parse_ts(a["submitted_at"]), a["_line"]))
        for old in grp[:-1]:
            superseded.append((old["application_id"], grp[-1]["application_id"]))
        current.append(grp[-1])
    current.sort(key=lambda a: a["_line"])
    rejected.sort()
    return current, rejected, superseded
