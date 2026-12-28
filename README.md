<div align="center">

# 🌌 NDW Verkeer Integration for Home Assistant
**Road works, closures, events and live incidents around your home, from the Dutch NDW open data feeds.**
</div>

<p align="center">
  <!-- Release / License -->
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/releases">
    <img src="https://img.shields.io/github/v/release/DonTranQuiL/ha-ndw-verkeer?style=for-the-badge&color=007ec6" alt="Latest Release">
  </a>
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/DonTranQuiL/ha-ndw-verkeer?style=for-the-badge&color=007ec6" alt="License">
  </a>

  <!-- CI / Quality -->
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/DonTranQuiL/ha-ndw-verkeer/codechecker.yml?style=for-the-badge&label=CODE%20CHECKS&color=5dbb0f" alt="Code Checks">
  </a>
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/DonTranQuiL/ha-ndw-verkeer/pytest.yml?style=for-the-badge&label=TESTS&color=5dbb0f" alt="Tests">
  </a>
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/DonTranQuiL/ha-ndw-verkeer/hacs.yaml?style=for-the-badge&label=HACS%20VALIDATION&color=5dbb0f" alt="HACS Validation">
  </a>
  <a href="https://github.com/DonTranQuiL/ha-ndw-verkeer/actions/workflows/codeql.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/DonTranQuiL/ha-ndw-verkeer/codeql.yml?style=for-the-badge&label=CodeQL" alt="CodeQL">
  </a>

  <!-- Code Quality -->
  <a href="https://github.com/pre-commit/pre-commit">
    <img src="https://img.shields.io/badge/pre--commit-enabled-5dbb0f?style=for-the-badge" alt="pre-commit">
  </a>
  <a href="https://github.com/astral-sh/ruff">
    <img src="https://img.shields.io/badge/code%20style-ruff-000000?style=for-the-badge" alt="Ruff">
  </a>
  <a href="https://codecov.io/gh/DonTranQuiL/ha-ndw-verkeer">
  <img 
    src="https://codecov.io/gh/DonTranQuiL/ha-ndw-verkeer/branch/main/graph/badge.svg"
    alt="Coverage"
    style="height:28px;"
  >
</a>

  <!-- Ecosystem -->
  <a href="https://hacs.xyz/">
    <img src="https://img.shields.io/badge/HACS-CUSTOM-ff6e27?style=for-the-badge" alt="HACS">
  </a>
  <a href="https://www.home-assistant.io/">
    <img src="https://img.shields.io/badge/Home%20Assistant-2025.1%2B-007ec6?style=for-the-badge" alt="Home Assistant">
  </a>

  <!-- Social / Support -->
  <a href="https://github.com/DonTranQuiL">
    <img src="https://img.shields.io/badge/maintainer-%40DonTranQuiL-007ec6?style=for-the-badge" alt="Maintainer">
  </a>
  <a href="https://ko-fi.com/DonTranQuiL">
    <img src="https://img.shields.io/badge/buy%20me%20a%20coffee-donate-ffdd00?style=for-the-badge" alt="Donate">
  </a>
  <a href="https://liberapay.com/Malosaaa/donate">
    <img src="https://liberapay.com/assets/widgets/donate.svg" alt="Donate using Liberapay" height="28">
  </a>
  <a href="https://liberapay.com/Malosaaa/donate">
    <img src="https://img.shields.io/liberapay/patrons/Malosaaa.svg?logo=liberapay&style=for-the-badge" alt="Liberapay patrons">
  </a>
  <a href="https://liberapay.com/Malosaaa/donate">
    <img src="https://img.shields.io/liberapay/goal/Malosaaa.svg?logo=liberapay&style=for-the-badge" alt="Liberapay goal">
  </a>
  <a href="https://community.home-assistant.io/">
    <img src="https://img.shields.io/badge/community-forum-007ec6?style=for-the-badge" alt="Community">
  </a>
  <a href="https://discord.gg/qaHPTTKHae">
    <img src="https://img.shields.io/badge/Discord-join%20community-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Discord">
  </a>
</p>

</div>

This custom integration shows road works, closures, planned events and live incidents (accidents, broken-down vehicles, jams) **around your home** in Home Assistant. It reads the official open [NDW (Nationaal Dataportaal Wegverkeer)](https://opendata.ndw.nu/) DATEX II feeds directly; no account or API key is needed.

This integration was created with significant collaboration, testing, and debugging from **TranQuiL (@Malosaaa)**.

<p align="center"><img src="docs/card.png" alt="The NDW Verkeer dashboard card with the map open, real NDW data around Amsterdam" width="420"></p>

<sub>The new dashboard card, rendered with real NDW data of 10 December 2026 for a 15 km radius around Amsterdam centre (not a real home).</sub>

## 🚀 Features

* ✅ **Radius around your home**: shows everything within a radius (default 10 km) of your home zone or a point you pick. The distance is measured to the works themselves, points *and* road segments, using the GPS geometry NDW publishes for almost every situation. Detour routes are ignored, so works 30 km away do not show up because their detour passes your street.
* ✅ **Nearby flag**: situations within the "nearby" distance (default 1 km) are marked and switch on a *Traffic disruption nearby* binary sensor, handy for automations.
* ✅ **Live incidents**: optionally adds NDW's live feed (*actueel beeld*) with accidents, broken-down vehicles and jams, checked every 5 minutes.
* ✅ **Search terms (optional fallback)**: road numbers, streets or places, comma separated (e.g. `A76, Heerlen`). The radius decides for every situation that has a location (GPS, or a road location from the VILD table). Search terms are only used for the few situations that have neither. If you set the radius to `0`, the radius is switched off and the search terms decide for everything, nationwide.
* ✅ **Readable locations**: the street and place (e.g. `Middelburgstraat Heerlen`, `A76 Simpelveld (afrit)`) instead of only *Gemeente X*. When NDW gives no coordinates, the bundled VILD location table (NDW's road location codes) is used.
* ✅ **Light on NDW and on your Home Assistant**: unchanged feeds are not downloaded again (HTTP ETag / 304), the XML is streamed and parsed in a worker thread, and only situations near you are processed fully. The national planning feed (14 MB compressed, about 11,000 situations) takes about 3 seconds and 25-30 MB of memory on a desktop CPU; expect a few times longer on a Raspberry Pi.
* ✅ **Up to date with NDW**: a situation is shown as long as it is in the latest NDW feed and its end (the latest end across all its records) has not passed. It disappears as soon as NDW removes it from the feed or its end has passed. Situations without any end time stay as long as NDW keeps them in the feed.
* ✅ **Local times**: start and end are shown in your Home Assistant time zone.
* ✅ **Honest status**: when NDW cannot be reached the sensors become *unavailable* instead of showing stale data, and the diagnostic sensors show what failed.
* ✅ **A new dashboard card**: *Live now*, *Close to home* and *Planned* tabs, status chips, feed status and an optional map. See [New dashboard card](#-new-dashboard-card).
* ✅ **Dutch and English** for the setup screens, entities and the card.

## 🛠 Installation

### HACS (recommended)

1. Open **HACS** and search for **NDW Verkeer**.
2. Open it and click **Download**.
3. **Restart Home Assistant.**

On Home Assistant 2026.11 and newer you can also search for **NDW Verkeer** in **Settings > Marketplace** and select **Install**:

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DonTranQuiL&repository=ha-ndw-verkeer&category=integration)

<details>
<summary>Not found in the search? Add it as a custom repository</summary>

1. In HACS, click the three dots (⋮) in the top right → **Custom repositories**.
2. Paste `https://github.com/DonTranQuiL/ha-ndw-verkeer`, choose category **Integration** and click **Add**.
3. Continue with step 2 above.

</details>

### Manual

1. Download the `custom_components/ndw_verkeer` folder from this repository.
2. Copy it into your Home Assistant `custom_components/` directory.
3. **Restart Home Assistant.**

## ⚙️ Configuration

Go to **Settings > Devices & services > Add integration** and search for **NDW Verkeer**. Everything except the name can be changed later with **Configure**.

| Option | Default | Meaning |
| :--- | :--- | :--- |
| Instance name | | Used in the device and entity names, e.g. `Utrecht` gives `sensor.ndw_verkeer_utrecht`. |
| Radius (km) | 10 | Keep situations within this distance. `0` = no radius (search terms only, nationwide). |
| "Nearby" distance (km) | 1 | Situations this close are flagged `near` and switch on the nearby sensor. |
| Search terms | empty | Optional, comma separated. Fallback for situations without a location. With radius `0`: term-only mode, nationwide. |
| Use the home location | on | Measures from your home zone. Turn off to pick another point on the map. |
| Custom location | home | Only used when *Use the home location* is off. |
| Live incidents | on | Adds the live incidents feed (checked every 5 minutes). |
| Update interval (s) | 3600 | How often the large planning feed is checked. Minimum 900: NDW renews it every 15 minutes. Road closures and live incidents are checked every 5 minutes. |
| Planned works horizon (days) | 0 | Options only (**Configure**). `0` = unlimited: `items` keeps every planned work, as before. With a value from 1 to 365, `items` keeps all active situations and planned works that start within that many days. `count`, `active_count` and `near_count` always count the full list, and the `start`/`end` fields are unchanged. |

You need either a radius or at least one search term.

### Upgrading from 1.0.x

Your existing entries are migrated automatically to the radius mode: they get the default radius of 10 km around your home zone, and your search terms are kept as the fallback for situations without a location. The placeholder terms `Gemeente` and `wegnummer` from the 1.0.x example are removed. The old 5-hour default interval and any interval above 24 hours (for example 180000000 seconds) become the new 1-hour default.

The migration also deletes the old 1.0.x cache and debug files (`.ndw_verkeer_<name>.json` and `.ndw_verkeer_debug_<name>.txt`) in your config folder (`/config`). They are no longer used.

## 📊 Entities

All entities belong to one device, *NDW Verkeer (&lt;instance&gt;)*.

| Entity | State |
| :--- | :--- |
| `sensor.ndw_verkeer_<instance>` | Type of the first situation (or `Geen meldingen`). Attributes below. |
| `sensor.ndw_verkeer_<instance>_active_situations` | Number of situations that are active right now. |
| `sensor.ndw_verkeer_<instance>_live_incidents` | Number of live incidents in the radius (only with *Live incidents* on). Attributes `items`, `nearest_location`, `nearest_distance_km`. |
| `binary_sensor.ndw_verkeer_<instance>_traffic_disruption_nearby` | On when an active situation or incident is within the nearby distance (only when a location is set). |
| Diagnostic: last update status / time, consecutive errors | `ok`, `partial` (one feed failed) or `error`, with the result per feed. |

### Main sensor attributes

| Attribute | Content |
| :--- | :--- |
| `items` | All situations, sorted by start. Used by the card. With the optional *Planned works horizon* set, far-future planned works are left out (active situations are always kept). |
| `incidents` | Live incidents, nearest first. |
| `count`, `active_count`, `near_count`, `radius_km`, `near_km` | Totals, the radius and the nearby distance. The totals always use the full list, also when a planned works horizon shortens `items`. |
| `status`, `last_success`, `feeds` | `ok` / `partial` / `error`, the time of the last good update and per feed `fresh` / `unchanged` (HTTP 304) / `error` with HTTP status, error and times. Also on the *last update status* sensor. |
| `home_latitude`, `home_longitude` | The point the radius is measured from (used by the card map). |
| `history` | Optional legacy attribute for 1.0 dashboards (`items` without the first one). Deprecated; off by default for new installs, on for existing installs (toggle in the integration options). |
| `id`, `type`, `start`, `end`, `description`, `location`, `municipality` | The first situation, as in 1.0. |

Each item has:

| Field | Content |
| :--- | :--- |
| `location` | Street and place or road and exit, e.g. `Middelburgstraat Heerlen`, `A76 Simpelveld (afrit)`. |
| `road`, `municipality`, `authority` | Road number, `Gemeente …` and the source. |
| `type`, `types`, `category` | DATEX type(s) and a simple category: `works`, `closure`, `detour`, `event`, `speed`, `accident`, `obstruction`, `congestion`, `other`. |
| `description`, `impact` | Text from NDW, in Dutch. |
| `start`, `end` | Local time as `DD-MM-YYYY HH:MM` (`Onbekend` when open-ended). |
| `start_iso`, `end_iso` | The same as ISO 8601 with time zone, for templates and automations. |
| `feed`, `detour` | The NDW feed the item came from (`planned`, `closures` or `live`) and the detour text when NDW gives one (e.g. `Volg route K`). |
| `active`, `next_start`, `next_end` | Active right now, and the next period for works that only run at night or on some days. |
| `distance_km`, `near` | Distance from your location to the works, and whether it is within the nearby distance. |
| `latitude`, `longitude`, `located_by` | A point of the works and how it was located: `gps`, `vild` (location code) or `text`. |

The `items`, `history` and `incidents` attributes are not stored in the recorder database.

## 🛠 Actions

| Action | Description |
| :--- | :--- |
| `ndw_verkeer.refresh` | Checks the NDW feeds now. Optional: `config_entry_id` for one entry. |
| `ndw_verkeer.clear_files` | Clears the stored feed state, so the next update downloads everything again. Optional: `config_entry_id`. |

## 🐞 Troubleshooting

Go to **Settings > Devices & services > NDW Verkeer**, open the three dots (⋮) of your entry and choose **Download diagnostics**. The file shows per feed the last HTTP status, errors, how many situations were read and a sample of what matched (your location is left out). Attach it when you open an issue. There is no debug file in the integration folder any more.

## 🎨 New dashboard card

<table>
  <tr>
    <td align="center"><img src="docs/card-live-map-light.png" alt="Live now with the map, light theme" width="320"><br><sub>Live now with the map (light)</sub></td>
    <td align="center"><img src="docs/card-live-map-dark.png" alt="Live now with the map, dark theme" width="320"><br><sub>Live now with the map (dark)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/card-planned-light.png" alt="Planned tab, light theme" width="320"><br><sub>Planned (light)</sub></td>
    <td align="center"><img src="docs/card-planned-dark.png" alt="Planned tab, dark theme" width="320"><br><sub>Planned (dark)</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/card-settings-light.png" alt="Settings with the Accidents only switch, light theme" width="320"><br><sub>Settings with the <em>Accidents only</em> switch (light)</sub></td>
    <td align="center"><img src="docs/card-settings-dark.png" alt="Settings with the Accidents only switch, dark theme" width="320"><br><sub>Settings with the <em>Accidents only</em> switch (dark)</sub></td>
  </tr>
</table>

<sub>All screenshots use real NDW data of 10 December 2026 for a 15 km radius around Amsterdam centre.</sub>

The card ships with the integration and **loads automatically** (it is bundled, so HACS installs it together with the integration): you don't need to copy any file or add a dashboard resource. After installing or updating, restart Home Assistant and refresh your browser. If you added `/local/ndw_verkeer-card.js` as a resource by hand in an older version, remove that resource (and the file in `/config/www/`).

Add it from the card picker (**NDW Verkeer**, with a visual editor) or in YAML. Existing dashboards keep working: the card type `custom:ndw_verkeer-card` and its old options (`sort`, `default_date`, `date_mode`, `show_incidents`, `max_items`) are unchanged.

```yaml
type: custom:ndw_verkeer-card
entity: sensor.ndw_verkeer_<your_instance>
# Everything below is optional:
# title: Traffic near me
# sections: [live, near, planned]   # which tabs, in this order
# default_section: auto             # auto | live | near | planned
# mode: full                        # full | compact
# max_items: 25                     # rows per tab before "Show more"
# radius_km: 0                      # extra card-side radius filter, 0 = off
# near_km: 1                        # override what "Close to home" means
# planned_filter: upcoming          # upcoming | active | all
# ending_soon_hours: 24
# show_map: false                   # open the map from the start
# show_incidents: true
# sort: distance                    # distance | start_asc | start_desc | end_asc | end_desc
```

### What it shows

* **Live now**: live incidents (accidents, broken-down vehicles, obstructions, jams) plus the active items of NDW's temporary closures feed. When there is nothing live, the tab says so.
* **Close to home**: everything within the nearby distance (1 km by default), highlighted. Active first, then by distance.
* **Planned**: the planning feed sorted by start. By default the upcoming items; the chips in the tab switch to the active (running) works or to all.
* **Per item**: type icon, road or street, place, distance from home, local start and end with relative labels (*vandaag*, *morgen*, *over 3 dagen*) and a status chip. Tap a row for the full description, the whole period, the source and the **detour text** when NDW gives one.
* **Header**: counts per tab, when the data was last updated and the feed status. Tap the status chip for the result per feed.
* **Map** (off by default; the map button switches it on, or `show_map: true`): your home, the radius, the nearby circle and a marker per item of the open tab; tap a marker to open its row. It uses free OpenStreetMap tiles, like Home Assistant's own map (dark theme included), only while the map is open. No other library or CDN is used.
* **Settings** (the sliders icon): search, type and date filters, the sort order and the **Accidents only** switch (off by default). When on, only the sudden reports from the live feed are shown, in every tab and on the map; roadworks and closures are hidden. With the switch off, incidents appear on their own in *Live now* and disappear again when NDW no longer lists them.
* **Compact or full**, light and dark themes (it follows your theme), small animations that are switched off with *reduce motion*, and Dutch or English like Home Assistant.

### Status chips

| Chip | Meaning |
| :--- | :--- |
| **Actief / Active** | In effect now (for works with day or night periods: the current period). |
| **Gepland / Planned** | Has not started yet. |
| **Eindigt binnenkort / Ending soon** | Active and ending within `ending_soon_hours` (24 h by default). |

### Feed status in the header

| Chip | Meaning |
| :--- | :--- |
| **Vers / Fresh** | NDW sent new data (HTTP 200) at the last check. |
| **Ongewijzigd (304) / Unchanged (304)** | NDW said nothing changed since the last download; the data is current. |
| **Deels / Partial** | At least one feed failed; the others (and the last good data of the failed one) are used. |
| **Fout / Error** | All feeds failed, or the sensor is unavailable. |

### All options

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `entity` | required | The main NDW Verkeer sensor (`sensor.ndw_verkeer_<instance>`). |
| `title` | translated | Card title. |
| `sections` | `[live, near, planned]` | The tabs to show, in this order. |
| `default_section` | `auto` | Tab opened first; `auto` is the first tab with items. |
| `mode` | `full` | `full`, or `compact` for one-line rows (details still open on tap). |
| `max_items` | `25` | Rows per tab before **Show more**. |
| `radius_km` | `0` (off) | Extra card-side radius filter (also the circle on the map). The radius of the integration still applies. |
| `near_km` | the sensor's flag | Override what counts as *Close to home*. |
| `planned_filter` | `upcoming` | What the Planned tab lists: `upcoming`, `active` or `all`. |
| `ending_soon_hours` | `24` | Active items ending within this many hours get *Ending soon*. |
| `show_map` | `false` | Open the map from the start. |
| `show_incidents` | `true` | Include the live incidents. |
| `sort` | per tab | `distance`, `start_asc`, `start_desc`, `end_asc`, `end_desc`. |
| `default_date`, `date_mode` | | Date filter as in the 1.0.x card (`active` = running that day, `starting` = starts that day). |
| `status_entity` | auto | Use another *last update status* sensor. |

The compact layout:

<p align="center"><img src="docs/card-compact-dark.png" alt="Compact mode, dark theme" width="320"></p>

## 🎨 Markdown card

If you prefer a plain Markdown card:

```yaml
type: markdown
content: |
  {% set entity = 'sensor.ndw_verkeer_JOUWPLAATS' -%}
  {% set icons = {'works': '🚧', 'closure': '⛔', 'detour': '🔄', 'event': '🎉',
     'accident': '💥', 'obstruction': '🚗', 'congestion': '🐌'} -%}
  ## 🚦 Verkeershinder in de buurt
  {% for item in state_attr(entity, 'incidents') or [] %}
  🚨 **{{ item.location }}** ({{ item.distance_km }} km) {{ item.impact }}
  {% endfor %}
  {% for item in state_attr(entity, 'items') or [] -%}
  {{ icons.get(item.category, '⚠️') }} **{{ item.location or item.municipality }}**
  {%- if item.distance_km is not none %} · {{ item.distance_km }} km{% endif %}
  {%- if item.active %} · **nu**{% endif %}
  {{ item.start }} t/m {{ item.end }}{% if item.impact %} · *{{ item.impact }}*{% endif %}

  ---
  {% else -%}
  🎉 Geen werkzaamheden of hinder in de buurt.
  {% endfor %}
```

Replace `JOUWPLAATS` with your instance name.

## ℹ️ Data

* NDW open data: planning feed (*wegwerkzaamheden en evenementen*), temporary traffic measures (*afsluitingen*) and *actueel beeld*, published under the NDW open data terms.
* The bundled VILD location table (`data/vild_points.json.gz`, version 6.14.A) is built from NDW's VILD release with `scripts/build_vild.py`.

## 🔒 Security & Privacy

- **Automated security scanning:** Continuously scanned on every commit, pull request, and weekly schedule with [GitHub CodeQL](https://github.com/DonTranQuiL/ha-ndw-verkeer/actions/workflows/codeql.yml) and **Dependabot** vulnerability alerts.
- **No telemetry or tracking:** This integration does not collect analytics or phone home — it only communicates with its configured data source and your local Home Assistant instance.
- **Responsible disclosure:** Private vulnerability reporting is enabled. See [SECURITY.md](https://github.com/DonTranQuiL/ha-ndw-verkeer/security/policy) to report a security issue privately.
