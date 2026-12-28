"""planned_horizon_days: option normalisation and the items filter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.ndw_verkeer.const import (
    CONF_PLANNED_HORIZON_DAYS,
    normalize_planned_horizon_days,
)
from custom_components.ndw_verkeer.coordinator import filter_planned_horizon

NOW = datetime(2026, 12, 9, 20, 30, tzinfo=UTC)


def _item(item_id, start_iso, active=False):
    return {
        "id": item_id,
        "active": active,
        "start": "x",
        "end": "y",
        "start_iso": start_iso,
        "end_iso": "z",
    }


def _iso(days: float) -> str:
    return (NOW + timedelta(days=days)).isoformat()


ITEMS = [
    _item("active_old", _iso(-400), active=True),
    _item("active_future_start", _iso(3), active=True),
    _item("started_inactive", _iso(-2)),
    _item("in_3_days", _iso(3)),
    _item("in_7_days_exact", _iso(7)),
    _item("in_10_days", _iso(10)),
    _item("in_14_days_exact", _iso(14)),
    _item("in_40_days", _iso(40)),
    _item("no_start", None),
    _item("bad_start", "not a date"),
]


def _ids(items):
    return [i["id"] for i in items]


def test_default_and_zero_do_not_filter() -> None:
    assert filter_planned_horizon(ITEMS, 0, NOW) is ITEMS
    assert filter_planned_horizon(ITEMS, -3, NOW) is ITEMS


def test_seven_days() -> None:
    kept = _ids(filter_planned_horizon(ITEMS, 7, NOW))
    assert kept == [
        "active_old",
        "active_future_start",
        "started_inactive",
        "in_3_days",
        "in_7_days_exact",
        "no_start",
        "bad_start",
    ]


def test_fourteen_days() -> None:
    kept = _ids(filter_planned_horizon(ITEMS, 14, NOW))
    assert "in_10_days" in kept
    assert "in_14_days_exact" in kept
    assert "in_40_days" not in kept


def test_active_always_kept_even_far_future() -> None:
    items = [_item("active_far", _iso(300), active=True), _item("far", _iso(300))]
    assert _ids(filter_planned_horizon(items, 1, NOW)) == ["active_far"]


def test_local_offset_and_naive_start_are_compared_in_utc() -> None:
    """start_iso is local (+01:00 in winter); naive values are read as UTC."""
    # 7 days after NOW is 2026-12-16 20:30 UTC = 21:30 +01:00.
    inside = _item("inside", "2026-12-16T21:00:00+01:00")
    outside = _item("outside", "2026-12-16T22:00:00+01:00")
    # Same instant written in UTC and with a +02:00 offset.
    utc_same = _item("utc", "2026-12-16T20:00:00+00:00")
    zulu = _item("z", "2026-12-16T20:00:00Z")
    naive = _item("naive", "2026-12-16T20:00:00")
    kept = _ids(
        filter_planned_horizon([inside, outside, utc_same, zulu, naive], 7, NOW)
    )
    assert kept == ["inside", "utc", "z", "naive"]


def test_filter_does_not_mutate_items() -> None:
    before = [dict(i) for i in ITEMS]
    filter_planned_horizon(ITEMS, 7, NOW)
    assert ITEMS == before


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, 0),
        (0, 0),
        (7, 7),
        (7.0, 7),
        ("14", 14),
        (-5, 0),
        (1000, 365),
        ("abc", 0),
        (True, 0),
        (float("nan"), 0),
    ],
)
def test_normalize_planned_horizon_days(raw, expected) -> None:
    assert normalize_planned_horizon_days(raw) == expected


def test_valid_horizon_edge_values() -> None:
    from custom_components.ndw_verkeer.config_flow import _clean, _valid_horizon

    assert _valid_horizon(None)
    assert _valid_horizon("")
    assert _valid_horizon(0)
    assert _valid_horizon("365")
    assert not _valid_horizon("abc")
    assert not _valid_horizon(float("nan"))
    assert not _valid_horizon(float("inf"))
    assert not _valid_horizon(-1)
    assert not _valid_horizon(1.5)
    assert not _valid_horizon(366)
    # A cleared field is stored as 0 (unlimited).
    assert _clean({CONF_PLANNED_HORIZON_DAYS: None})[CONF_PLANNED_HORIZON_DAYS] == 0
    assert _clean({CONF_PLANNED_HORIZON_DAYS: ""})[CONF_PLANNED_HORIZON_DAYS] == 0
    assert _clean({CONF_PLANNED_HORIZON_DAYS: 7.0})[CONF_PLANNED_HORIZON_DAYS] == 7
