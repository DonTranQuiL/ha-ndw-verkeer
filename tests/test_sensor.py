"""Entities: one device, translated names, states and attributes."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.ndw_verkeer.const import (
    CONF_INCLUDE_HISTORY,
    CONF_PLANNED_HORIZON_DAYS,
    DOMAIN,
)

from .conftest import make_entry, mock_feeds, options


async def _setup(hass, aioclient_mock, **opts):
    mock_feeds(aioclient_mock)
    entry = make_entry(**opts)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_entities_share_one_named_device(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    entry = await _setup(hass, aioclient_mock)
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    device = devices[0]
    assert (DOMAIN, entry.entry_id) in device.identifiers
    assert device.name == "NDW Verkeer (Kerkrade)"
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {e.device_id for e in entities} == {device.id}
    assert {e.entity_id for e in entities} == {
        "sensor.ndw_verkeer_kerkrade",
        "sensor.ndw_verkeer_kerkrade_active_situations",
        "sensor.ndw_verkeer_kerkrade_live_incidents",
        "sensor.ndw_verkeer_kerkrade_last_update_status",
        "sensor.ndw_verkeer_kerkrade_last_update_time",
        "sensor.ndw_verkeer_kerkrade_consecutive_errors",
        "binary_sensor.ndw_verkeer_kerkrade_traffic_disruption_nearby",
    }
    # 1.0.x unique ids are unchanged.
    assert any(e.unique_id == f"{entry.entry_id}_latest_hinder" for e in entities)


async def test_main_sensor(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    await _setup(hass, aioclient_mock)
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    assert state.state == "RoadOrCarriagewayOrLaneManagement"
    attrs = state.attributes
    assert attrs["count"] == len(attrs["items"]) == 6  # 4 planned + 2 closures
    assert attrs["history"] == attrs["items"][1:]
    first = attrs["items"][0]
    for key in ("location", "start", "end", "start_iso", "distance_km", "active"):
        assert key in first
    # What the Lovelace card needs besides the items.
    assert attrs["status"] == "ok"
    assert attrs["near_km"] == 1.0
    assert (attrs["home_latitude"], attrs["home_longitude"]) == (50.866, 6.063)
    assert attrs["last_success"]
    assert {f["state"] for f in attrs["feeds"].values()} == {"fresh"}
    assert all("feed" in i for i in attrs["items"])
    status = hass.states.get("sensor.ndw_verkeer_kerkrade_last_update_status")
    assert status.attributes["feeds"]["planned"]["http_status"] == 200
    assert status.attributes["feed_planned"] == 200
    assert hass.states.get("sensor.ndw_verkeer_kerkrade_active_situations").state == "4"
    assert (
        hass.states.get("sensor.ndw_verkeer_kerkrade_last_update_status").state == "ok"
    )


async def test_nearby_binary_sensor(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    await _setup(hass, aioclient_mock, near_km=2.0)
    state = hass.states.get(
        "binary_sensor.ndw_verkeer_kerkrade_traffic_disruption_nearby"
    )
    assert state.state == "on"  # Peschbeemdenstraat, 1.7 km, active
    assert state.attributes["count"] == 1
    assert "Peschbeemdenstraat Kerkrade" in state.attributes["locations"][0]


async def test_no_incident_sensor_when_disabled(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    await _setup(hass, aioclient_mock, include_incidents=False)
    assert hass.states.get("sensor.ndw_verkeer_kerkrade_live_incidents") is None
    from custom_components.ndw_verkeer.const import FEED_LIVE

    assert FEED_LIVE not in {str(c[1]) for c in aioclient_mock.mock_calls}


async def test_incidents_in_radius(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    # Home on the A67 near Eersel, where the sample has a broken-down vehicle.
    await hass.config.async_update(latitude=51.3776, longitude=5.3353)
    await _setup(hass, aioclient_mock)
    state = hass.states.get("sensor.ndw_verkeer_kerkrade_live_incidents")
    assert state.state == "1"
    assert state.attributes["nearest_location"] == "A67 Eersel (afrit)"
    near = hass.states.get(
        "binary_sensor.ndw_verkeer_kerkrade_traffic_disruption_nearby"
    )
    assert near.state == "on"


async def test_main_sensor_without_history(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """When include_history is off (new installs), history is omitted."""
    await _setup(hass, aioclient_mock, include_history=False)
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    attrs = state.attributes
    assert attrs["count"] == len(attrs["items"]) == 6
    assert "history" not in attrs


async def test_main_sensor_history_toggle(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """Toggling include_history in options removes and restores history."""
    entry = await _setup(hass, aioclient_mock)
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    assert state.attributes["history"] == state.attributes["items"][1:]

    # Turn history off via options flow.
    mock_feeds(aioclient_mock, status=304, live_status=304)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], options(**{CONF_INCLUDE_HISTORY: False})
    )
    await hass.async_block_till_done()
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    assert "history" not in state.attributes
    assert len(state.attributes["items"]) == 6

    # Turn history back on via options flow.
    mock_feeds(aioclient_mock, status=304, live_status=304)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], options(**{CONF_INCLUDE_HISTORY: True})
    )
    await hass.async_block_till_done()
    state = hass.states.get("sensor.ndw_verkeer_kerkrade")
    assert state.attributes["history"] == state.attributes["items"][1:]


def _ids(items):
    return [i["id"] for i in items]


async def test_planned_horizon_default_keeps_all_items(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """Without the option (existing installs) items is the full list."""
    entry = await _setup(hass, aioclient_mock)
    assert CONF_PLANNED_HORIZON_DAYS not in entry.options
    attrs = hass.states.get("sensor.ndw_verkeer_kerkrade").attributes
    assert attrs["count"] == len(attrs["items"]) == 6
    assert "NDW03_577352" in _ids(attrs["items"])  # starts June 2027


async def test_planned_horizon_zero_keeps_all_items(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """Explicit 0 means unlimited, exactly like the default."""
    await _setup(hass, aioclient_mock, **{CONF_PLANNED_HORIZON_DAYS: 0})
    attrs = hass.states.get("sensor.ndw_verkeer_kerkrade").attributes
    assert attrs["count"] == len(attrs["items"]) == 6


async def test_planned_horizon_filters_items_but_not_counts(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """7 and 14 days drop the June 2027 work; counts stay on the full list."""
    entry = await _setup(hass, aioclient_mock)
    for days in (7, 14):
        mock_feeds(aioclient_mock, status=304, live_status=304)
        form = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(
            form["flow_id"], options(**{CONF_PLANNED_HORIZON_DAYS: days})
        )
        await hass.async_block_till_done()
        assert entry.options[CONF_PLANNED_HORIZON_DAYS] == days
        state = hass.states.get("sensor.ndw_verkeer_kerkrade")
        attrs = state.attributes
        ids = _ids(attrs["items"])
        assert "NDW03_577352" not in ids, days
        # Planned work starting tomorrow stays inside 7 and 14 days.
        assert "RWS01_M1193761_MAIN" in ids, days
        # Every active situation is kept.
        full = entry.runtime_data.data.items
        assert {i["id"] for i in full if i["active"]} <= set(ids), days
        assert len(attrs["items"]) == 5, days
        # Counts and the active sensor still reflect the full list.
        assert attrs["count"] == len(full) == 6, days
        assert attrs["active_count"] == sum(1 for i in full if i["active"]), days
        assert attrs["near_count"] == sum(1 for i in full if i.get("near")), days
        assert hass.states.get(
            "sensor.ndw_verkeer_kerkrade_active_situations"
        ).state == str(attrs["active_count"])
        # Legacy history keeps the full list (items[1:] of all situations).
        assert attrs["history"] == full[1:], days
        # start/end (and the ISO pair) are untouched on every kept item.
        by_id = {i["id"]: i for i in full}
        for item in attrs["items"]:
            assert item == by_id[item["id"]], days
            for key in ("start", "end", "start_iso", "end_iso"):
                assert key in item, days
    # Back to 0 restores the full items list.
    mock_feeds(aioclient_mock, status=304, live_status=304)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], options(**{CONF_PLANNED_HORIZON_DAYS: 0})
    )
    await hass.async_block_till_done()
    attrs = hass.states.get("sensor.ndw_verkeer_kerkrade").attributes
    assert attrs["count"] == len(attrs["items"]) == 6


async def test_planned_horizon_long_horizon_keeps_far_future(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """A horizon past June 2027 keeps the far-future planned work."""
    await _setup(hass, aioclient_mock, **{CONF_PLANNED_HORIZON_DAYS: 365})
    attrs = hass.states.get("sensor.ndw_verkeer_kerkrade").attributes
    assert "NDW03_577352" in _ids(attrs["items"])
    assert len(attrs["items"]) == 6


async def test_planned_horizon_via_options_flow(
    hass: HomeAssistant, aioclient_mock, home, frozen_now
) -> None:
    """Setting the horizon in the options flow shortens items after reload."""
    entry = await _setup(hass, aioclient_mock)
    mock_feeds(aioclient_mock, status=304, live_status=304)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], options(**{CONF_PLANNED_HORIZON_DAYS: 7})
    )
    await hass.async_block_till_done()
    assert entry.options[CONF_PLANNED_HORIZON_DAYS] == 7
    assert entry.version == 3
    attrs = hass.states.get("sensor.ndw_verkeer_kerkrade").attributes
    assert "NDW03_577352" not in _ids(attrs["items"])
    assert attrs["count"] == 6
