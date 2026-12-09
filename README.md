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

<p align="center"><img src="docs/card.png" alt="NDW Verkeer card with real NDW data around Utrecht" width="420"></p>

<sub>The card above, rendered with real NDW data of 9 December 2026 for a 10 km radius around Utrecht centre.</sub>

## 🚀 Features

* ✅ **Radius around your home**: shows everything within a radius (default 10 km) of your home zone or a point you pick. The distance is measured to the works themselves, points *and* road segments, using the GPS geometry NDW publishes for almost every situation. Detour routes are ignored, so works 30 km away do not show up because their detour passes your street.
* ✅ **Nearby flag**: situations within the "nearby" distance (default 1 km) are marked and switch on a *Traffic disruption nearby* binary sensor, handy for automations.
* ✅ **Live incidents**: optionally adds NDW's live feed (*actueel beeld*) with accidents, broken-down vehicles and jams, checked every 5 minutes.
* ✅ **Search terms (optional fallback)**: road numbers, streets or places, comma separated (e.g. `A76, Heerlen`). The radius decides for every situation that has a location (GPS, or a road location from the VILD table). Search terms are only used for the few situations that have neither. If you set the radius to `0`, the radius is switched off and the search terms decide for everything, nationwide.
* ✅ **Readable locations**: the street and place (e.g. `Peschbeemdenstraat Kerkrade`, `A76 Simpelveld (afrit)`) instead of only *Gemeente X*. When NDW gives no coordinates, the bundled VILD location table (NDW's road location codes) is used.
* ✅ **Light on NDW and on your Home Assistant**: unchanged feeds are not downloaded again (HTTP ETag / 304), the XML is streamed and parsed in a worker thread, and only situations near you are processed fully. The national planning feed (14 MB compressed, about 11,000 situations) takes about 3 seconds and 25-30 MB of memory on a desktop CPU; expect a few times longer on a Raspberry Pi.
* ✅ **Up to date with NDW**: a situation is shown as long as it is in the latest NDW feed and its end (the latest end across all its records) has not passed. It disappears as soon as NDW removes it from the feed or its end has passed. Situations without any end time stay as long as NDW keeps them in the feed.
* ✅ **Local times**: start and end are shown in your Home Assistant time zone.
* ✅ **Honest status**: when NDW cannot be reached the sensors become *unavailable* instead of showing stale data, and the diagnostic sensors show what failed.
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
| Instance name | | Used in the device and entity names, e.g. `Kerkrade` gives `sensor.ndw_verkeer_kerkrade`. |
| Radius (km) | 10 | Keep situations within this distance. `0` = no radius (search terms only, nationwide). |
| "Nearby" distance (km) | 1 | Situations this close are flagged `near` and switch on the nearby sensor. |
| Search terms | empty | Optional, comma separated. Fallback for situations without a location. With radius `0`: term-only mode, nationwide. |
| Use the home location | on | Measures from your home zone. Turn off to pick another point on the map. |
| Custom location | home | Only used when *Use the home location* is off. |
| Live incidents | on | Adds the live incidents feed (checked every 5 minutes). |
| Update interval (s) | 3600 | How often the large planning feed is checked. Minimum 900: NDW renews it every 15 minutes. Road closures and live incidents are checked every 5 minutes. |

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
| `items` | All situations, sorted by start. Used by the card. |
| `incidents` | Live incidents, nearest first. |
| `count`, `active_count`, `near_count`, `radius_km` | Totals. |
| `history` | Kept for 1.0 dashboards: `items` without the first one. |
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

## 🎨 Lovelace card

The card ships with the integration and **loads automatically**: you don't need to copy any file or add a dashboard resource. After installing or updating, restart Home Assistant and refresh your browser. If you added `/local/ndw_verkeer-card.js` as a resource by hand in an older version, remove that resource (and the file in `/config/www/`).

```yaml
type: custom:ndw_verkeer-card
entity: sensor.ndw_verkeer_<your_instance>
# Optional:
# title: Werk in de wijk
# sort: distance            # distance | start_asc | start_desc | end_asc | end_desc
# default_date: "2026-09-20"  # YYYY-MM-DD; leave out for all dates
# date_mode: active         # active = running that day; starting = starts that day
# show_incidents: true      # live incidents block
# max_items: 80
```

The card shows live incidents at the top, then the situations with category, *Nu* (active now), the distance (red when nearby), the times, the impact and the description. Click a row for the full text. It follows the Home Assistant language (Dutch or English).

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
