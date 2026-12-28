"""Config flow for NDW Verkeer."""

from __future__ import annotations

import math
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_INCLUDE_HISTORY,
    CONF_INCLUDE_INCIDENTS,
    CONF_INSTANCE_NAME,
    CONF_LOCATION,
    CONF_NEAR_KM,
    CONF_PLANNED_HORIZON_DAYS,
    CONF_RADIUS_KM,
    CONF_SCAN_INTERVAL,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    DEFAULT_INCLUDE_HISTORY,
    DEFAULT_NEAR_KM,
    DEFAULT_PLANNED_HORIZON_DAYS,
    DEFAULT_RADIUS_KM,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTRY_VERSION,
    MAX_PLANNED_HORIZON_DAYS,
    MAX_RADIUS_KM,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)
from .coordinator import split_terms

OPTION_KEYS = (
    CONF_RADIUS_KM,
    CONF_NEAR_KM,
    CONF_SEARCH_TERMS,
    CONF_USE_HOME,
    CONF_LOCATION,
    CONF_INCLUDE_INCIDENTS,
    CONF_SCAN_INTERVAL,
    CONF_INCLUDE_HISTORY,
    CONF_PLANNED_HORIZON_DAYS,
)


def _home(hass: HomeAssistant) -> dict[str, float]:
    return {"latitude": hass.config.latitude, "longitude": hass.config.longitude}


def _has_home(hass: HomeAssistant) -> bool:
    lat, lon = hass.config.latitude, hass.config.longitude
    return lat is not None and lon is not None and not (lat == 0 and lon == 0)


def _filter_schema(hass: HomeAssistant, current: dict[str, Any]) -> dict:
    km = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0,
            max=MAX_RADIUS_KM,
            step=0.5,
            unit_of_measurement="km",
            mode=selector.NumberSelectorMode.BOX,
        )
    )
    return {
        vol.Required(
            CONF_RADIUS_KM, default=current.get(CONF_RADIUS_KM, DEFAULT_RADIUS_KM)
        ): km,
        vol.Required(
            CONF_NEAR_KM, default=current.get(CONF_NEAR_KM, DEFAULT_NEAR_KM)
        ): km,
        vol.Optional(
            CONF_SEARCH_TERMS,
            description={"suggested_value": current.get(CONF_SEARCH_TERMS, "")},
        ): selector.TextSelector(),
        vol.Required(
            CONF_USE_HOME, default=current.get(CONF_USE_HOME, True)
        ): selector.BooleanSelector(),
        vol.Optional(
            CONF_LOCATION, default=current.get(CONF_LOCATION) or _home(hass)
        ): selector.LocationSelector(selector.LocationSelectorConfig(radius=False)),
        vol.Required(
            CONF_INCLUDE_INCIDENTS, default=current.get(CONF_INCLUDE_INCIDENTS, True)
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_SCAN_INTERVAL,
            default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=MIN_SCAN_INTERVAL,
                max=MAX_SCAN_INTERVAL,
                step=60,
                unit_of_measurement="s",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
    }


def _validate(hass: HomeAssistant, user_input: dict[str, Any]) -> dict[str, str]:
    """Shared checks for the user step and the options flow."""
    errors: dict[str, str] = {}
    radius = float(user_input.get(CONF_RADIUS_KM) or 0)
    terms = split_terms(user_input.get(CONF_SEARCH_TERMS))
    if radius <= 0 and not terms:
        errors["base"] = "radius_or_terms"
    if radius > 0 and user_input.get(CONF_USE_HOME, True) and not _has_home(hass):
        errors[CONF_USE_HOME] = "no_home_location"
    if radius > 0 and not user_input.get(CONF_USE_HOME, True):
        loc = user_input.get(CONF_LOCATION) or {}
        if "latitude" not in loc or "longitude" not in loc:
            errors[CONF_LOCATION] = "no_location"
    scan = int(user_input.get(CONF_SCAN_INTERVAL) or 0)
    if not MIN_SCAN_INTERVAL <= scan <= MAX_SCAN_INTERVAL:
        errors[CONF_SCAN_INTERVAL] = "invalid_scan_interval"
    if CONF_PLANNED_HORIZON_DAYS in user_input and not _valid_horizon(
        user_input[CONF_PLANNED_HORIZON_DAYS]
    ):
        errors[CONF_PLANNED_HORIZON_DAYS] = "invalid_planned_horizon"
    return errors


def _valid_horizon(raw: Any) -> bool:
    """Whole number of days from 0 (unlimited) to MAX_PLANNED_HORIZON_DAYS."""
    if raw is None or raw == "":
        return True
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return False
    return (
        math.isfinite(value)
        and value.is_integer()
        and 0 <= value <= MAX_PLANNED_HORIZON_DAYS
    )


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    options = {key: user_input[key] for key in OPTION_KEYS if key in user_input}
    options[CONF_SEARCH_TERMS] = ", ".join(
        t.strip()
        for t in str(user_input.get(CONF_SEARCH_TERMS) or "").split(",")
        if t.strip()
    )
    options[CONF_SCAN_INTERVAL] = int(
        options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    )
    options[CONF_RADIUS_KM] = float(options.get(CONF_RADIUS_KM, 0))
    options[CONF_NEAR_KM] = float(options.get(CONF_NEAR_KM, DEFAULT_NEAR_KM))
    if CONF_INCLUDE_HISTORY in options:
        options[CONF_INCLUDE_HISTORY] = bool(options[CONF_INCLUDE_HISTORY])
    if CONF_PLANNED_HORIZON_DAYS in options:
        raw = options[CONF_PLANNED_HORIZON_DAYS]
        options[CONF_PLANNED_HORIZON_DAYS] = (
            DEFAULT_PLANNED_HORIZON_DAYS
            if raw is None or raw == ""
            else int(float(raw))
        )
    return options


class NDWVerkeerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for NDW Verkeer."""

    VERSION = ENTRY_VERSION

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input.get(CONF_INSTANCE_NAME) or "").strip()
            if not name:
                errors[CONF_INSTANCE_NAME] = "required"
            errors.update(_validate(self.hass, user_input))
            if not errors:
                self._async_abort_entries_match({CONF_INSTANCE_NAME: name})
                opts = _clean(user_input)
                opts[CONF_INCLUDE_HISTORY] = DEFAULT_INCLUDE_HISTORY
                return self.async_create_entry(
                    title=f"NDW Verkeer ({name})",
                    data={CONF_INSTANCE_NAME: name},
                    options=opts,
                )
        current = user_input or {}
        schema = {
            vol.Required(
                CONF_INSTANCE_NAME, default=current.get(CONF_INSTANCE_NAME, "")
            ): selector.TextSelector(),
            **_filter_schema(self.hass, current),
        }
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(schema), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return NDWVerkeerOptionsFlow()


class NDWVerkeerOptionsFlow(OptionsFlow):
    """Change the filter and the update interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(self.hass, user_input)
            if not errors:
                return self.async_create_entry(data=_clean(user_input))
        current = user_input or dict(self.config_entry.options)
        schema = {
            **_filter_schema(self.hass, current),
            vol.Required(
                CONF_INCLUDE_HISTORY,
                default=current.get(CONF_INCLUDE_HISTORY, True),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_PLANNED_HORIZON_DAYS,
                default=current.get(
                    CONF_PLANNED_HORIZON_DAYS, DEFAULT_PLANNED_HORIZON_DAYS
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0,
                    max=MAX_PLANNED_HORIZON_DAYS,
                    step=1,
                    unit_of_measurement="d",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(schema),
            errors=errors,
        )
