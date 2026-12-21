"""Shared fixtures for the NDW Verkeer tests."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ndw_verkeer.const import (
    CONF_INCLUDE_INCIDENTS,
    CONF_INSTANCE_NAME,
    CONF_NEAR_KM,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    DOMAIN,
    ENTRY_VERSION,
    FEED_CLOSURES,
    FEED_LIVE,
    FEED_PLANNED,
)

FIXTURES = Path(__file__).parent / "fixtures"
VILD_PATH = (
    Path(__file__).parent.parent
    / "custom_components"
    / "ndw_verkeer"
    / "data"
    / "vild_points.json.gz"
)
# Kerkrade centre; the fixtures were cut from the feeds of 2026-12-09 ~20:30 UTC.
HOME = (50.866, 6.063)
NOW = "2026-12-09T20:30:00+00:00"


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def load_vild() -> dict[str, list]:
    with gzip.open(VILD_PATH, "rt", encoding="utf-8") as handle:
        return json.load(handle)["points"]


@pytest.fixture(autouse=True, scope="session")
def mock_bluetooth_adapters():
    """Skip Bluetooth adapter mocking (ndw_verkeer does not use Bluetooth)."""
    return


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading custom components during testing."""
    return


@pytest.fixture
def frozen_now(freezer):
    freezer.move_to(NOW)
    return freezer


@pytest.fixture
async def home(hass):
    await hass.config.async_update(latitude=HOME[0], longitude=HOME[1])
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    return HOME


def options(**overrides: Any) -> dict[str, Any]:
    base = {
        CONF_RADIUS_KM: 10.0,
        CONF_NEAR_KM: 1.0,
        CONF_SEARCH_TERMS: "",
        CONF_USE_HOME: True,
        CONF_INCLUDE_INCIDENTS: True,
        CONF_SCAN_INTERVAL: 3600,
    }
    base.update(overrides)
    return base


def make_entry(**overrides: Any) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="NDW Verkeer (Kerkrade)",
        data={CONF_INSTANCE_NAME: "Kerkrade"},
        options=options(**overrides),
        version=ENTRY_VERSION,
    )


def mock_feeds(aioclient_mock, *, live_status: int = 200, status: int = 200) -> None:
    """Serve the real-data fixtures with ETags, like opendata.ndw.nu does."""
    for url, name, code in (
        (FEED_PLANNED, "planning_sample.xml.gz", status),
        (FEED_CLOSURES, "closures_sample.xml.gz", status),
        (FEED_LIVE, "live_sample.xml.gz", live_status),
    ):
        aioclient_mock.get(
            url,
            status=code,
            content=fixture_bytes(name) if code == 200 else b"",
            headers={
                "ETag": f'"{name}"',
                "Last-Modified": "Wed, 09 Dec 2026 20:15:11 GMT",
            },
        )
