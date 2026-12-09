"""Streaming DATEX II v3 parser and location filter for the NDW feeds.

Pure Python (stdlib only, no Home Assistant imports) so it can run in the
executor and be tested on its own. Based on the prototype that benchmarked
lxml against stdlib streaming: stdlib is within ~20% and needs no extra
requirement, so the integration uses ``xml.etree.ElementTree.XMLPullParser``.

The feeds are gzip-compressed XML. ``StreamParser`` is fed the raw gzip bytes
chunk by chunk, decompresses them incrementally, and handles one
``<situation>`` at a time; every situation is cleared right after it is
evaluated, so memory stays flat no matter how big the national feed is.
"""

from __future__ import annotations

import math
import re
import zlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from xml.etree.ElementTree import XMLPullParser

NS_SIT = "http://datex2.eu/schema/3/situation"
NS_COM = "http://datex2.eu/schema/3/common"
NS_LOC = "http://datex2.eu/schema/3/locationReferencing"
XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"

T_SITUATION = f"{{{NS_SIT}}}situation"
T_RECORD = f"{{{NS_SIT}}}situationRecord"
T_SEVERITY = f"{{{NS_SIT}}}overallSeverity"
T_LOCREF = f"{{{NS_SIT}}}locationReference"
T_VALIDITY = f"{{{NS_SIT}}}validity"
T_LAT = f"{{{NS_LOC}}}latitude"
T_LON = f"{{{NS_LOC}}}longitude"
T_POSLIST = f"{{{NS_LOC}}}posList"
T_VILD = f"{{{NS_LOC}}}specificLocation"
T_START = f"{{{NS_COM}}}overallStartTime"
T_END = f"{{{NS_COM}}}overallEndTime"
T_PERIOD = f"{{{NS_COM}}}validPeriod"
T_PERIOD_START = f"{{{NS_COM}}}startOfPeriod"
T_PERIOD_END = f"{{{NS_COM}}}endOfPeriod"
END_TAGS = frozenset({T_END, T_PERIOD_END})

R_EARTH_KM = 6371.0088
KM_PER_DEG = 111.195

# Record types that count as a live incident (only these are kept from the
# "actueel beeld" feed; its works/closures duplicate the closures feed).
INCIDENT_TYPES = frozenset(
    {
        "Accident",
        "VehicleObstruction",
        "AbnormalTraffic",
        "GeneralObstruction",
        "AnimalPresenceObstruction",
        "EnvironmentalObstruction",
        "InfrastructureDamageObstruction",
        "PoorEnvironmentConditions",
        "EquipmentOrSystemFault",
    }
)

# Situation "type" shown in HA (compatible with 1.0.x): highest priority wins.
TYPE_PRIORITY = {
    "Accident": 90,
    "VehicleObstruction": 85,
    "AbnormalTraffic": 80,
    "GeneralObstruction": 75,
    "RoadOrCarriagewayOrLaneManagement": 50,
    "ReroutingManagement": 40,
    "SpeedManagement": 30,
    "MaintenanceWorks": 20,
    "PublicEvent": 20,
    "ConstructionWorks": 20,
}

CATEGORY_BY_TYPE = {
    "Accident": "accident",
    "VehicleObstruction": "obstruction",
    "GeneralObstruction": "obstruction",
    "AnimalPresenceObstruction": "obstruction",
    "EnvironmentalObstruction": "obstruction",
    "InfrastructureDamageObstruction": "obstruction",
    "EquipmentOrSystemFault": "obstruction",
    "PoorEnvironmentConditions": "obstruction",
    "AbnormalTraffic": "congestion",
    "RoadOrCarriagewayOrLaneManagement": "closure",
    "ReroutingManagement": "detour",
    "SpeedManagement": "speed",
    "PublicEvent": "event",
    "MaintenanceWorks": "works",
    "ConstructionWorks": "works",
}

# Dutch labels for fields that otherwise carry only enum codes.
MGMT_LABELS = {
    "carriagewayClosures": "Rijbaanafsluiting",
    "laneClosures": "Rijstrookafsluiting",
    "roadClosures": "Wegafsluiting",
    "intermittentCarriagewayClosures": "Periodieke rijbaanafsluiting",
    "useOfSpecifiedLanesOrCarriagewaysAllowed": "Gedeeltelijk open",
    "narrowLanes": "Versmalde rijstroken",
    "contraflow": "Tegenverkeer op dezelfde rijbaan",
}
DETAIL_LABELS = {
    "brokenDownVehicle": "Pechgeval",
    "brokenDownHeavyLorry": "Vrachtwagen met pech",
    "vehicleOnFire": "Voertuigbrand",
    "abandonedVehicle": "Achtergelaten voertuig",
    "stationaryTraffic": "Stilstaand verkeer",
    "queuingTraffic": "File",
    "slowTraffic": "Langzaam rijdend verkeer",
    "heavyTraffic": "Druk verkeer",
    "trafficFlowingFreely": "Verkeer rijdt door",
}
TYPE_LABELS = {
    "Accident": "Ongeval",
    "VehicleObstruction": "Gestrand voertuig",
    "AbnormalTraffic": "File",
    "GeneralObstruction": "Obstakel op de weg",
    "AnimalPresenceObstruction": "Dieren op de weg",
    "EnvironmentalObstruction": "Obstakel op de weg",
    "InfrastructureDamageObstruction": "Schade aan de weg",
    "PoorEnvironmentConditions": "Slechte weersomstandigheden",
    "EquipmentOrSystemFault": "Storing",
}

_ID_SUFFIX_RE = re.compile(r"\s*\(\d+\)\s*$")
_PARENT_ID_RE = re.compile(
    r"^(NDW03_\d+|RWS01_[A-Z0-9]+(?:_[A-Z0-9]+)?)",
    re.IGNORECASE,
)
_ROAD_RE = re.compile(r"\b([ANS])[\s-]?(\d{1,3})\b")
# Comment values that carry no information on their own.
_NOISE_RE = re.compile(
    r"^(beperking|omleiding|afsluiting|volg route|doorgang|"
    r"verkeersbelemmering(: algemeen)?|werkzaamheden|tijdens|let op|ja,? alleen|"
    r"fase)\b[\s\d:,.\-]*(nnb|ntb)?\s*$",
    re.IGNORECASE,
)
_CONTACT_RE = re.compile(
    r"(contact(informatie|persoon)|bereiken op|tel\.?:?\s*\d)", re.IGNORECASE
)
_AUTHORITY_RE = re.compile(
    r"^(gemeente|deelgemeente|provincie|waterschap)\s+.+$", re.IGNORECASE
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * R_EARTH_KM * math.asin(math.sqrt(a))


def _segment_km(home: tuple[float, float], a: tuple, b: tuple) -> float:
    """Shortest distance home -> segment ab (local equirectangular projection)."""
    k = math.cos(math.radians(home[0]))
    ax, ay = (a[1] - home[1]) * k, a[0] - home[0]
    bx, by = (b[1] - home[1]) * k, b[0] - home[0]
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / length2))
    return math.hypot(ax + t * dx, ay + t * dy) * KM_PER_DEG


def min_distance_km(
    home: tuple[float, float], polylines: list[list[tuple[float, float]]]
) -> float | None:
    """Shortest distance from home to any point or line segment."""
    best: float | None = None
    for line in polylines:
        if not line:
            continue
        if len(line) == 1:
            dist = haversine_km(home[0], home[1], line[0][0], line[0][1])
        else:
            dist = min(
                _segment_km(home, line[i], line[i + 1]) for i in range(len(line) - 1)
            )
        if best is None or dist < best:
            best = dist
    return best


def parse_dt(value: str | None) -> datetime | None:
    """Parse a DATEX timestamp (ISO 8601, usually UTC with Z) to aware UTC."""
    if not value:
        return None
    text = value.strip().replace("Z", "+00:00")
    # Python < 3.11 style safety: trim nanoseconds to microseconds.
    text = re.sub(r"(\.\d{6})\d+", r"\1", text)
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


_LOCAL_NAMES: dict[str, str] = {}


def _local(tag: str) -> str:
    try:
        return _LOCAL_NAMES[tag]
    except KeyError:
        name = _LOCAL_NAMES[tag] = tag.rsplit("}", 1)[-1]
        return name


def _texts(elem) -> list[str]:
    """All non-empty <value> texts below elem."""
    out = []
    for node in elem.iter():
        if node.tag.endswith("}value") and node.text:
            text = node.text.strip()
            if text:
                out.append(text)
    return out


def is_noise(text: str) -> bool:
    """True for comment values that carry no useful information."""
    low = text.lower().strip()
    if not low:
        return True
    if ".pdf" in low or "verkeersbesluit" in low or low.startswith("http"):
        return True
    if _CONTACT_RE.search(low):
        return True
    return bool(_NOISE_RE.match(low))


_ROAD_ONLY_RE = re.compile(r"^([ANS])-?0*(\d{1,3})$")


def _add_road(roads: list[str], raw: str) -> None:
    """Add a normalised road number (A2, N281); ignore street names."""
    match = _ROAD_ONLY_RE.match(raw.strip().upper().replace(" ", ""))
    if match:
        road = f"{match.group(1)}{int(match.group(2))}"
        if road not in roads:
            roads.append(road)


# Category words that end the street/place part of an NDW03 internal note.
_NOTE_STOP_WORDS = (
    "Overig",
    "Kabels / Leidingen",
    "Herinrichting",
    "Wegwerkzaamheden",
    "Bouw/Takel",
    "Festival",
    "Evenement",
    "Verkeersmaatregelen",
    "Rioleringswerkzaamheden",
    "Asfalt",
    "Onderhoud",
)


def location_from_note(note: str, cause: str) -> str:
    """Derive a street/place title from an NDW internal note.

    NDW03 notes look like ``"<street> <place> <cause words> (<id>)"``; AND01
    notes are usually just ``"<street>, <place>"``.
    """
    text = _ID_SUFFIX_RE.sub("", note).strip()
    if text.lower().startswith(("project:", "projectnummer")):
        return ""
    low = text.lower()
    candidates = [cause.split(",")[0].strip()] if cause else []
    candidates.extend(_NOTE_STOP_WORDS)
    cut = len(text)
    for word in candidates:
        if not word:
            continue
        idx = low.find(" " + word.lower())
        if 0 < idx < cut:
            cut = idx
    text = text[:cut]
    text = text.strip(" -,.;")
    if len(text) < 3:
        return ""
    if len(text) > 100:
        text = text[:99].rstrip() + "…"
    return text


def group_id(situation_id: str, record_id: str, creation_ref: str) -> str:
    """Stable event id: the parent NDW03/RWS01 situation, not every clone."""
    for raw in (creation_ref, record_id, situation_id):
        if not raw:
            continue
        cleaned = raw.replace("_SIT", "").replace("_WWA", "")
        match = _PARENT_ID_RE.match(cleaned)
        if match:
            return match.group(1)
    return (situation_id or record_id or "onbekend").replace("_SIT", "")


@dataclass
class FilterContext:
    """What to keep. home=None disables the distance filter."""

    home: tuple[float, float] | None
    radius_km: float
    near_km: float
    terms: list[str]
    vild: dict[str, list] = field(default_factory=dict)
    now: datetime = field(default_factory=lambda: datetime.now(UTC))
    incidents_only: bool = False


def _vild_label(entry: list) -> str:
    road, name, kind = (entry + ["", "", "", "", ""])[2:5]
    label = " ".join(p for p in (road, name) if p)
    if kind and label:
        label = f"{label} ({kind.lower()})"
    return label


NEAR_PREFIX = "bij "
_NEAREST_MAX_KM = 3.0


def nearest_vild(vild: dict[str, list], point: tuple[float, float]) -> list | None:
    """Closest named VILD point within 3 km, to name GPS-only incidents.

    Live incidents from road inspectors often carry only coordinates. Only
    used to label survivors without any text, so a linear scan is fine.
    """
    lat, lon = point
    best: list | None = None
    best_km = _NEAREST_MAX_KM
    for entry in vild.values():
        if abs(entry[0] - lat) > 0.03 or abs(entry[1] - lon) > 0.05:
            continue
        if not (entry[3] or entry[2]):
            continue
        km = haversine_km(lat, lon, entry[0], entry[1])
        if km < best_km:
            best, best_km = entry, km
    return best


def _geometry(rec, polylines: list, codes: list) -> None:
    """Collect the record's own location (points, lines, AlertC codes).

    Only <locationReference> children of the record are read, which leaves
    out <alternativeRoute>: that is the detour, not where the works are, and
    counting it would pull far-away works into the radius.
    """
    for locref in rec.iterfind(T_LOCREF):
        lat = None
        for node in locref.iter():
            tag = node.tag
            if tag == T_LAT:
                lat = node.text
            elif tag == T_LON:
                if lat is not None and node.text:
                    try:
                        polylines.append([(float(lat), float(node.text))])
                    except ValueError:
                        pass
                lat = None
            elif tag == T_POSLIST and node.text:
                try:
                    nums = list(map(float, node.text.split()))
                except ValueError:
                    continue
                if len(nums) >= 2:
                    polylines.append(list(zip(nums[0::2], nums[1::2], strict=False)))
            elif tag == T_VILD and node.text:
                codes.append(node.text.strip())


def _outside_box(
    home: tuple[float, float], radius_km: float, lines: list[list[tuple]]
) -> bool:
    """Cheap pre-check: True when every line's bounding box is clearly too far."""
    dlat = radius_km / KM_PER_DEG
    dlon = radius_km / (KM_PER_DEG * max(math.cos(math.radians(home[0])), 0.01))
    for line in lines:
        lats = [p[0] for p in line]
        lons = [p[1] for p in line]
        if (
            min(lats) - dlat <= home[0] <= max(lats) + dlat
            and min(lons) - dlon <= home[1] <= max(lons) + dlon
        ):
            return False
    return True


def end_passed(end: datetime | None, now: datetime) -> bool:
    """The one expiry rule, shared by the parser and the coordinator.

    A situation is kept while it is in the latest NDW feed and its end (the
    latest end across all its records) has not passed. Open-ended situations
    (no record has an end) have ``end=None`` and are kept for as long as they
    stay in the feed; there is no age limit. Items reused after a 304 or from
    the saved cache come from the last successfully parsed version of their
    feed, so they count as "in the feed" until a new download replaces it.
    """
    return end is not None and end < now


def parse_situation(sit, ctx: FilterContext) -> dict[str, Any] | None:
    """Turn one <situation> element into an item dict, or None to drop it.

    Phase 1 only reads what the filter needs (type, end time, geometry), so
    the ~99% of the national feed that is far away is dropped cheaply.
    """
    records = [rec for rec in sit if rec.tag == T_RECORD]
    types: list[str] = []
    end_text = ""
    polylines: list[list[tuple[float, float]]] = []
    codes: list[str] = []
    for rec in records:
        rtype = rec.get(XSI_TYPE, "").split(":")[-1]
        if rtype:
            types.append(rtype)
        validity = rec.find(T_VALIDITY)
        if validity is not None:
            # overallEndTime and the end of each validPeriod both count. A
            # record without an end does not make the situation open-ended:
            # the latest known end across all records is used.
            ends = [
                n.text
                for n in validity.iter()
                if n.tag in END_TAGS and n.text and n.text.strip()
            ]
            if ends and max(ends) > end_text:
                end_text = max(ends)
        _geometry(rec, polylines, codes)

    unique_types = list(dict.fromkeys(types))
    if ctx.incidents_only and not INCIDENT_TYPES.intersection(unique_types):
        return None
    end = parse_dt(end_text) if end_text else None
    if end_passed(end, ctx.now):
        return None

    vild_entries = [ctx.vild[c] for c in codes if c in ctx.vild]
    geometry = polylines
    how = "gps"
    if not geometry and vild_entries:
        pts = [(float(e[0]), float(e[1])) for e in vild_entries]
        geometry = [pts[i : i + 2] for i in range(0, len(pts), 2)]
        how = "vild"
    if not geometry:
        how = "text"
    radius_on = ctx.home is not None and ctx.radius_km > 0
    if radius_on and geometry and _outside_box(ctx.home, ctx.radius_km, geometry):
        return None
    distance = (
        min_distance_km(ctx.home, geometry)
        if ctx.home is not None and geometry
        else None
    )
    if radius_on and distance is not None and distance > ctx.radius_km:
        return None
    # Who decides:
    # - radius on and the situation has a location (GPS, or VILD via AlertC):
    #   the radius alone. Search terms are not applied on top.
    # - radius on, no location: search terms are the fallback (drop if none).
    # - radius 0 (explicit term-only mode): search terms, nationwide.
    located = distance is not None
    terms_decide = not (radius_on and located)
    if terms_decide and not ctx.terms:
        return None

    # Phase 2: full read of the (few) survivors.
    severity = ""
    sev = sit.find(T_SEVERITY)
    if sev is not None and sev.text:
        severity = sev.text.strip()
    record_ids: list[str] = []
    creation_refs: list[str] = []
    start: datetime | None = None
    periods: set[tuple[str, str]] = set()
    notes: list[str] = []
    warnings: list[str] = []
    others: list[str] = []
    causes: list[str] = []
    authorities: list[str] = []
    roads: list[str] = []
    mgmt = ""
    details: list[str] = []
    detours: list[str] = []
    for rec in records:
        if rec.get("id"):
            record_ids.append(rec.get("id"))
        for part in rec:
            name = _local(part.tag)
            if name == "validity":
                for node in part.iter(T_START):
                    parsed = parse_dt(node.text)
                    if parsed and (start is None or parsed < start):
                        start = parsed
                for node in part.iter(T_PERIOD):
                    p_start = parse_dt(node.findtext(T_PERIOD_START))
                    p_end = parse_dt(node.findtext(T_PERIOD_END))
                    if p_start and p_end and p_end >= ctx.now:
                        periods.add((p_start.isoformat(), p_end.isoformat()))
            elif name == "generalPublicComment":
                ctype = ""
                for sub in part:
                    if _local(sub.tag) == "commentType" and sub.text:
                        ctype = sub.text.strip()
                bucket = (
                    notes
                    if ctype == "internalNote"
                    else warnings
                    if ctype == "warning"
                    else others
                )
                for text in _texts(part):
                    if text not in bucket:
                        bucket.append(text)
            elif name == "cause":
                for node in part.iter():
                    if _local(node.tag) == "causeDescription":
                        for text in _texts(node):
                            if text not in causes:
                                causes.append(text)
            elif name == "source":
                for text in _texts(part):
                    if text not in authorities:
                        authorities.append(text)
            elif name == "situationRecordCreationReference" and part.text:
                creation_refs.append(part.text.strip())
            elif name == "roadOrJunctionNumber" and part.text:
                _add_road(roads, part.text)
            elif name == "reroutingItineraryDescription":
                for text in _texts(part):
                    if text not in detours and not is_noise(text):
                        detours.append(text)
            elif name == "roadOrCarriagewayOrLaneManagementType" and part.text:
                if not mgmt or part.text.strip() == "carriagewayClosures":
                    mgmt = part.text.strip()
            elif (
                name
                in (
                    "vehicleObstructionType",
                    "accidentType",
                    "abnormalTrafficType",
                    "obstructionType",
                )
                and part.text
            ):
                details.append(part.text.strip())

    cause = causes[0] if causes else ""
    municipality = next((a for a in authorities if _AUTHORITY_RE.match(a)), "")
    authority = authorities[0] if authorities else ""
    for entry in vild_entries:
        _add_road(roads, entry[2] or "")

    location = ""
    for note in notes:
        location = location_from_note(note, cause)
        if location:
            break
    if not location and vild_entries:
        location = _vild_label(vild_entries[0])
    if not location and polylines and ctx.vild:
        nearest = nearest_vild(ctx.vild, polylines[0][0])
        if nearest is not None:
            location = f"{NEAR_PREFIX}{_vild_label(nearest)}"
            _add_road(roads, nearest[2] or "")
    if not location and roads:
        location = roads[0]
    for text in notes + others + warnings:
        for match in _ROAD_RE.finditer(text):
            _add_road(roads, f"{match.group(1)}{int(match.group(2))}")

    impact = " / ".join(w for w in warnings if not is_noise(w))
    parts: list[str] = []
    for detail in details:
        label = DETAIL_LABELS.get(detail)
        if label and label not in parts:
            parts.append(label)
    if cause and not is_noise(cause):
        parts.append(cause)
    for text in others:
        lines = text.replace("Extra info:", "").strip().splitlines()
        line = lines[0].strip() if lines else ""
        if line and not is_noise(line) and line not in parts and line != impact:
            parts.append(line)
    if not parts and mgmt:
        parts.append(MGMT_LABELS.get(mgmt, mgmt))
    if not parts:
        label = next((TYPE_LABELS[t] for t in unique_types if t in TYPE_LABELS), "")
        if label:
            parts.append(label)
    description = (
        " - ".join(parts) or impact or municipality or "Geen details beschikbaar"
    )

    type_hinder = (
        max(unique_types, key=lambda t: TYPE_PRIORITY.get(t, 0))
        if unique_types
        else "Verkeershinder"
    )
    gid = group_id(
        sit.get("id", ""),
        record_ids[0] if record_ids else "",
        creation_refs[0] if creation_refs else "",
    )

    # Search terms only decide when the radius cannot (see above).
    if terms_decide and ctx.terms:
        haystack = " ".join(
            [
                location,
                description,
                impact,
                municipality,
                authority,
                gid,
                *roads,
                *notes,
                *others,
                *unique_types,
                *(_vild_label(e) for e in vild_entries),
            ]
        ).lower()
        if not any(term in haystack for term in ctx.terms):
            return None

    item: dict[str, Any] = {
        "id": gid,
        "type": type_hinder,
        "types": unique_types,
        "category": CATEGORY_BY_TYPE.get(type_hinder, "other"),
        "severity": severity,
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
        "periods": [list(p) for p in sorted(periods)[:50]],
        "location": location,
        "road": roads[0] if roads else "",
        "municipality": municipality,
        "authority": authority,
        "description": description,
        "impact": impact,
        "detour": " · ".join(detours[:4]),
        "distance_km": None if distance is None else round(distance, 2),
        "near": distance is not None and distance <= ctx.near_km,
        "located_by": how,
    }
    first = polylines[0][0] if polylines else None
    if first is None and vild_entries:
        first = (float(vild_entries[0][0]), float(vild_entries[0][1]))
    if first is not None:
        item["latitude"] = round(first[0], 6)
        item["longitude"] = round(first[1], 6)
    return item


def merge_into(bucket: dict[str, dict[str, Any]], item: dict[str, Any]) -> None:
    """Merge clones of the same situation (NDW03 text + NDW18 geometry, etc.)."""
    key = item["id"]
    prev = bucket.get(key)
    if prev is None:
        bucket[key] = item
        return
    for fld in (
        "location",
        "road",
        "municipality",
        "authority",
        "impact",
        "detour",
        "latitude",
        "longitude",
    ):
        if not prev.get(fld) and item.get(fld):
            prev[fld] = item[fld]
    if len(item.get("description") or "") > len(prev.get("description") or ""):
        prev["description"] = item["description"]
    if item.get("start") and (not prev.get("start") or item["start"] < prev["start"]):
        prev["start"] = item["start"]
    if prev.get("end") and (not item.get("end") or item["end"] > prev["end"]):
        prev["end"] = item.get("end")
    if item.get("distance_km") is not None and (
        prev.get("distance_km") is None or item["distance_km"] < prev["distance_km"]
    ):
        prev["distance_km"] = item["distance_km"]
        prev["near"] = item["near"]
        prev["located_by"] = item["located_by"]
    if TYPE_PRIORITY.get(item["type"], 0) > TYPE_PRIORITY.get(prev["type"], 0):
        prev["type"] = item["type"]
        prev["category"] = item["category"]
    prev["types"] = list(dict.fromkeys(prev["types"] + item["types"]))
    prev["periods"] = sorted(
        {tuple(p) for p in prev.get("periods", [])}
        | {tuple(p) for p in item.get("periods", [])}
    )[:50]


class StreamParser:
    """Incremental gzip + XML parser; call feed() per chunk, then close()."""

    def __init__(self, ctx: FilterContext) -> None:
        self._ctx = ctx
        self._decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
        self._parser = XMLPullParser(events=("end",))
        self.results: dict[str, dict[str, Any]] = {}
        self.situations_seen = 0

    def feed(self, chunk: bytes) -> None:
        """Decompress and parse one chunk of the gzip body."""
        data = self._decompressor.decompress(chunk)
        if data:
            self._parser.feed(data)
            self._drain()

    def close(self) -> dict[str, dict[str, Any]]:
        """Flush the stream and return the filtered situations."""
        rest = self._decompressor.flush()
        if rest:
            self._parser.feed(rest)
        self._parser.close()
        self._drain()
        return self.results

    def _drain(self) -> None:
        for _event, elem in self._parser.read_events():
            if elem.tag != T_SITUATION:
                continue
            self.situations_seen += 1
            item = parse_situation(elem, self._ctx)
            # An emptied <situation> shell is a few dozen bytes; clearing it
            # drops the whole subtree, which is what keeps memory flat.
            elem.clear()
            if item is not None:
                merge_into(self.results, item)


def parse_bytes(data: bytes, ctx: FilterContext, chunk: int = 256 * 1024) -> dict:
    """Convenience helper (tests, benchmarks): parse a complete gzip body."""
    parser = StreamParser(ctx)
    for i in range(0, len(data), chunk):
        parser.feed(data[i : i + chunk])
    return parser.close()
