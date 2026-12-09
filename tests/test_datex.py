"""Parser and location filter tests on real NDW feed samples."""

from __future__ import annotations

import gzip
from datetime import UTC, datetime

import pytest

from custom_components.ndw_verkeer import datex
from custom_components.ndw_verkeer.datex import FilterContext, parse_bytes

from .conftest import HOME, fixture_bytes, load_vild

NOW = datetime(2026, 12, 9, 20, 30, tzinfo=UTC)
VILD = load_vild()
# Midpoint of the signed detour (alternativeRoute) of RWS01_SP464012_D2;
# the works themselves are ~20 km away from it.
DETOUR_POINT = (51.698532, 4.202252)


def ctx(**kwargs) -> FilterContext:
    base = {
        "home": HOME,
        "radius_km": 10.0,
        "near_km": 1.0,
        "terms": [],
        "vild": VILD,
        "now": NOW,
    }
    base.update(kwargs)
    return FilterContext(**base)


@pytest.fixture(scope="module")
def planning() -> bytes:
    return fixture_bytes("planning_sample.xml.gz")


def test_radius_keeps_only_nearby_current_situations(planning):
    result = parse_bytes(planning, ctx())
    assert set(result) == {
        "NDW03_655718",  # Middelburgstraat Heerlen, 5.7 km
        "NDW03_649318",  # Peschbeemdenstraat Kerkrade, 1.7 km
        "NDW03_577352",  # Pinkpop closure Landgraaf, 2.8 km
        "RWS01_M1193761_MAIN",  # A76 closure, 5.1 km
    }
    assert result["NDW03_649318"]["distance_km"] == pytest.approx(1.71, abs=0.02)
    assert all(item["distance_km"] <= 10 for item in result.values())


def test_location_title_comes_from_internal_note_not_warning(planning):
    result = parse_bytes(planning, ctx())
    heerlen = result["NDW03_655718"]
    # 1.0.x showed the warning "Weg dicht in beide richtingen" as location.
    assert heerlen["location"] == "Middelburgstraat Heerlen"
    assert heerlen["impact"] == "Weg dicht in beide richtingen"
    assert heerlen["description"] == "Kabels / Leidingen"
    assert heerlen["municipality"] == "Gemeente Heerlen"
    assert result["NDW03_649318"]["location"] == "Peschbeemdenstraat Kerkrade"
    assert result["NDW03_577352"]["location"] == "Mensheggerweg Schaesberg Landgraaf"


def test_rws_location_from_vild_table(planning):
    a76 = parse_bytes(planning, ctx())["RWS01_M1193761_MAIN"]
    assert a76["location"] == "A76 Simpelveld (afrit)"
    assert a76["road"] == "A76"
    assert a76["located_by"] == "gps"


def test_times_are_utc_iso_and_periods_kept(planning):
    item = parse_bytes(planning, ctx())["NDW03_655718"]
    assert item["start"] == "2026-12-09T06:00:00+00:00"
    assert item["end"] == "2026-12-18T15:00:00+00:00"
    assert item["periods"]


def test_alternative_route_geometry_is_ignored(planning):
    """A detour passing the location must not pull in far-away works."""
    near_detour = parse_bytes(planning, ctx(home=DETOUR_POINT, radius_km=10))
    assert "RWS01_P464012_3" not in near_detour
    # Sanity check: the situation itself is in the sample, 20 km from the detour.
    wide = parse_bytes(planning, ctx(home=DETOUR_POINT, radius_km=25))
    assert wide["RWS01_P464012_3"]["distance_km"] == pytest.approx(20.1, abs=0.2)
    # RWS "Project: ..." notes are not a place; the VILD road name is used.
    assert wide["RWS01_P464012_3"]["location"].startswith(("A", "N"))


def test_search_terms_are_combined_with_radius(planning):
    result = parse_bytes(planning, ctx(terms=["kerkrade"]))
    assert set(result) == {"NDW03_649318"}


def test_search_terms_without_radius_search_the_whole_country(planning):
    result = parse_bytes(planning, ctx(home=None, radius_km=0, terms=["emmen"]))
    assert set(result) == {"NDW03_653976"}
    assert result["NDW03_653976"]["distance_km"] is None


def test_expired_situation_is_dropped(planning):
    result = parse_bytes(
        planning, ctx(home=None, radius_km=0, terms=["and01_886d6290"])
    )
    assert result == {}


def test_vild_fallback_when_there_is_no_gps(planning):
    code = "22370"
    assert code in VILD
    point = (VILD[code][0], VILD[code][1])
    result = parse_bytes(planning, ctx(home=point, radius_km=1))
    vild_only = [v for v in result.values() if v["located_by"] == "vild"]
    assert len(vild_only) == 1
    assert vild_only[0]["distance_km"] < 0.01


def test_text_fallback_without_coordinates(planning):
    """Strip the geometry of a real situation: only search terms can match it."""
    raw = gzip.decompress(planning)
    start = raw.index(b'<sit:situation id="NDW03_649318')
    end = raw.index(b"</sit:situation>", start)
    sit = raw[start:end]
    while b"<sit:locationReference" in sit:
        a = sit.index(b"<sit:locationReference")
        b = sit.index(b"</sit:locationReference>", a) + len(b"</sit:locationReference>")
        sit = sit[:a] + sit[b:]
    stripped = gzip.compress(raw[:start] + sit + raw[end:])
    assert "NDW03_649318" not in parse_bytes(stripped, ctx())
    result = parse_bytes(stripped, ctx(terms=["peschbeemden"]))
    assert result["NDW03_649318"]["located_by"] == "text"
    assert result["NDW03_649318"]["distance_km"] is None


def test_live_feed_keeps_incidents_only():
    live = fixture_bytes("live_sample.xml.gz")
    result = parse_bytes(
        live, ctx(home=(52.1, 5.3), radius_km=300, incidents_only=True)
    )
    types = {item["type"] for item in result.values()}
    assert "RoadOrCarriagewayOrLaneManagement" not in types
    assert {"Accident", "VehicleObstruction", "AbnormalTraffic"} <= types
    breakdown = next(v for k, v in result.items() if k.startswith("NDW06_5aea"))
    assert breakdown["description"] == "Pechgeval"
    assert breakdown["location"] == "A67 Eersel (afrit)"
    assert breakdown["category"] == "obstruction"
    jam = next(v for v in result.values() if v["type"] == "AbnormalTraffic")
    assert jam["description"].startswith("Stilstaand verkeer")


def test_chunk_boundaries_do_not_matter(planning):
    assert parse_bytes(planning, ctx(), chunk=97) == parse_bytes(planning, ctx())


def test_segment_distance_counts_the_line_not_only_its_ends():
    line = [[(50.80, 6.063), (50.93, 6.063)]]  # ~14 km north-south through home
    assert datex.min_distance_km(HOME, line) < 0.01
    ends_only = [[(50.80, 6.063)], [(50.93, 6.063)]]
    assert datex.min_distance_km(HOME, ends_only) > 7


def test_near_flag():
    planning = fixture_bytes("planning_sample.xml.gz")
    result = parse_bytes(planning, ctx(near_km=2.0))
    assert result["NDW03_649318"]["near"] is True
    assert result["NDW03_655718"]["near"] is False


@pytest.mark.parametrize(
    ("note", "cause", "expected"),
    [
        (
            "Middelburgstraat Heerlen Kabels / Leidingen (655718)",
            "Kabels / Leidingen",
            "Middelburgstraat Heerlen",
        ),
        (
            "Mensheggerweg Schaesberg Landgraaf Overig Pinkpop fase 3 (577352)",
            "Festival, Pinkpop fase 3",
            "Mensheggerweg Schaesberg Landgraaf",
        ),
        ("Gilzerbaan, Tilburg", "Asfaltering / wegverharding", "Gilzerbaan, Tilburg"),
        ("(12345)", "", ""),
    ],
)
def test_location_from_note(note, cause, expected):
    assert datex.location_from_note(note, cause) == expected


@pytest.mark.parametrize(
    ("text", "noise"),
    [
        ("Beperking 1", True),
        ("Volg route nnb", True),
        ("Verkeersbelemmering: Algemeen -", True),
        ("Bij calamiteiten 24/7 te bereiken op: 0800-4448881", True),
        ("Weg dicht in beide richtingen", False),
        ("Afsluiting Pinkpop Fase 3 Einsteinstraat", False),
    ],
)
def test_is_noise(text, noise):
    assert datex.is_noise(text) is noise


def test_parse_dt_handles_nanoseconds():
    parsed = datex.parse_dt("2026-12-09T20:22:33.939009191Z")
    assert parsed == datetime(2026, 12, 9, 20, 22, 33, 939009, tzinfo=UTC)
    assert datex.parse_dt("garbage") is None


def test_gps_only_incident_is_named_after_nearest_vild_point() -> None:
    # The Maarsseveen junction from the 2026-12-09 live feed: a road
    # inspector's report with coordinates and no text at all.
    entry = datex.nearest_vild(VILD, (52.136227, 5.065368))
    assert entry is not None
    assert datex._vild_label(entry) == "N230 Maarsseveen (kruising)"
    # Nothing within 3 km in the North Sea.
    assert datex.nearest_vild(VILD, (52.6, 3.5)) is None
