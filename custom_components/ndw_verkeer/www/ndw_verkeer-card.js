/**
 * NDW Verkeer Lovelace card (v2.0.0), bundled with the integration.
 *
 * Auto-loaded by the integration (no dashboard resource needed). YAML:
 *   type: custom:ndw_verkeer-card
 * The elements `ndw-verkeer-card` and `ndw-verkeer-card-test` are aliases of the same card.
 * Vanilla web component, no libraries, no CDN. The optional map loads free
 * OpenStreetMap raster tiles (like Home Assistant's own map) only when switched on.
 *
 * Needs the main NDW Verkeer sensor (attributes `items` and `incidents`). Works with every
 * 1.1.x build; newer builds add attributes (`feed`, `detour`, `feeds`, `status`,
 * `last_success`, `home_latitude`, ...) that the card uses when present and replaces with
 * sensible fallbacks when not.
 *
 * Config (only `entity` is required; the options of the old 1.0.x card still work):
 *   entity:            sensor.ndw_verkeer_<name>   the main sensor
 *   title:             card title
 *   sections:          [live, near, planned]       sections (tabs) to show, in this order
 *   default_section:   auto | live | near | planned  tab opened first (auto = first with items)
 *   mode:              full | compact
 *   max_items:         rows per section before "show more" (default 25)
 *   radius_km:         extra card-side radius filter, 0 = off (default)
 *   near_km:           override the "close to home" distance (default: the sensor's near flag)
 *   planned_filter:    upcoming | active | all     what the Planned tab lists (default upcoming)
 *   ending_soon_hours: active items ending within this many hours get "ending soon" (default 24)
 *   show_map:          true | false                map open from the start (default false)
 *   show_incidents:    true | false                include live incidents (default true)
 *   sort:              distance | start_asc | start_desc | end_asc | end_desc  (override)
 *   default_date, date_mode: date filter (date_mode: active | starting)
 *   status_entity:     override the auto-detected "last update status" sensor
 * Language: Home Assistant language (Dutch or English).
 *
 * Icons: Material Design Icons (Pictogrammers, Apache-2.0), inlined as SVG paths.
 */
(() => {
"use strict";
const NDW_T_VERSION = "2.0.0";
const NDW_T_TYPE = "ndw_verkeer-card"; // the original element name (dashboards keep working)
const NDW_T_ALIASES = ["ndw-verkeer-card", "ndw-verkeer-card-test"];

const NDW_T_STR = {
  nl: {
    title: "Verkeershinder in de buurt",
    entity_missing: "Entiteit niet gevonden",
    unavailable: "NDW Verkeer is op dit moment niet beschikbaar.",
    live: "Nu live",
    near: "Dichtbij",
    planned: "Gepland",
    near_tag: "dichtbij",
    st_active: "Actief",
    st_planned: "Gepland",
    st_ending: "Eindigt binnenkort",
    fs_fresh: "Vers",
    fs_unchanged: "Ongewijzigd (304)",
    fs_partial: "Deels",
    fs_error: "Fout",
    fs_pending: "Nog niet opgehaald",
    feed_planned: "Planning",
    feed_closures: "Afsluitingen",
    feed_live: "Live",
    fs_planned_hint: "nieuw opgehaald",
    fs_unchanged_hint: "304 ongewijzigd",
    updated: "Bijgewerkt",
    just_now: "zojuist",
    ago_min: "min geleden",
    ago_hour: "u geleden",
    ago_day: "d geleden",
    checked: "gecontroleerd",
    radius: "straal",
    nationwide: "landelijk",
    start: "Start",
    end: "Einde",
    period: "Periode",
    until: "t/m",
    since: "sinds",
    from: "vanaf",
    open_end: "open einde",
    total: "Totaal",
    detour: "Omleiding",
    authority: "Bron",
    today: "vandaag",
    tomorrow: "morgen",
    day_after: "overmorgen",
    yesterday: "gisteren",
    day_before: "eergisteren",
    in_days: "over {n} dagen",
    days_ago: "{n} dagen geleden",
    empty_live: "Geen live meldingen of afsluitingen op dit moment.",
    empty_near: "Niets binnen {km} van huis.",
    empty_planned: "Niets gepland voor dit filter.",
    empty_filter: "Geen meldingen voor dit filter.",
    more: "Toon meer",
    all: "Alles",
    works: "Werkzaamheden",
    detour_cat: "Omleiding",
    closure: "Afsluiting",
    event: "Evenement",
    accident: "Ongeval",
    obstruction: "Obstakel",
    congestion: "File",
    speed: "Snelheid",
    other: "Overig",
    all_dates: "Alle data",
    today_chip: "Vandaag",
    week: "7 dagen",
    date: "Datum",
    search: "Zoek in beschrijving, weg of plaats...",
    unknown_location: "Onbekende locatie",
    sort_distance: "Afstand",
    sort_start: "Start",
    sort_end: "Einde",
    upcoming: "Aankomend",
    active_f: "Actief",
    all_f: "Alles",
    map: "Kaart",
    filters: "Filters",
    home: "Thuis",
    map_attr: "© OpenStreetMap-bijdragers",
    map_no_home: "Geen thuislocatie bekend.",
    map_none: "Geen items met een locatie in dit tabblad.",
    // editor
    e_entity: "NDW Verkeer-sensor",
    e_title: "Titel",
    e_sections: "Secties",
    e_default_section: "Eerst openen",
    e_mode: "Weergave",
    e_max_items: "Items per sectie",
    e_radius_km: "Straalfilter (km, 0 = uit)",
    e_planned_filter: "Tabblad Gepland toont",
    e_ending: "Eindigt binnenkort (uur)",
    e_show_map: "Kaart standaard open",
    e_show_incidents: "Live incidenten tonen",
    e_sort: "Sortering",
    e_auto: "Automatisch",
    e_full: "Volledig",
    e_compact: "Compact",
    sort_label: "Sorteer",
    sort_auto: "automatisch",
    sort_end_desc: "Einde ↓",
    accidents_only: "Alleen ongevallen",
    accidents_hint: "Alleen plotselinge meldingen uit de live feed (ongevallen, pech, obstakels).",
    on: "Aan",
    off: "Uit",
    settings: "Instellingen",
    empty_accidents: "Geen ongevallen of andere live meldingen op dit moment.",
  },
  en: {
    title: "Traffic disruption nearby",
    entity_missing: "Entity not found",
    unavailable: "NDW Verkeer is not available right now.",
    live: "Live now",
    near: "Close to home",
    planned: "Planned",
    near_tag: "nearby",
    st_active: "Active",
    st_planned: "Planned",
    st_ending: "Ending soon",
    fs_fresh: "Fresh",
    fs_unchanged: "Unchanged (304)",
    fs_partial: "Partial",
    fs_error: "Error",
    fs_pending: "Not fetched yet",
    feed_planned: "Planning",
    feed_closures: "Closures",
    feed_live: "Live",
    fs_planned_hint: "freshly downloaded",
    fs_unchanged_hint: "304 not modified",
    updated: "Updated",
    just_now: "just now",
    ago_min: "min ago",
    ago_hour: "h ago",
    ago_day: "d ago",
    checked: "checked",
    radius: "radius",
    nationwide: "nationwide",
    start: "Start",
    end: "End",
    period: "Period",
    until: "until",
    since: "since",
    from: "from",
    open_end: "open end",
    total: "Total",
    detour: "Detour",
    authority: "Source",
    today: "today",
    tomorrow: "tomorrow",
    day_after: "in 2 days",
    yesterday: "yesterday",
    day_before: "2 days ago",
    in_days: "in {n} days",
    days_ago: "{n} days ago",
    empty_live: "No live incidents or closures right now.",
    empty_near: "Nothing within {km} of home.",
    empty_planned: "Nothing planned for this filter.",
    empty_filter: "No situations for this filter.",
    more: "Show more",
    all: "All",
    works: "Works",
    detour_cat: "Detour",
    closure: "Closure",
    event: "Event",
    accident: "Accident",
    obstruction: "Obstruction",
    congestion: "Congestion",
    speed: "Speed",
    other: "Other",
    all_dates: "All dates",
    today_chip: "Today",
    week: "7 days",
    date: "Date",
    search: "Search description, road or place...",
    unknown_location: "Unknown location",
    sort_distance: "Distance",
    sort_start: "Start",
    sort_end: "End",
    upcoming: "Upcoming",
    active_f: "Active",
    all_f: "All",
    map: "Map",
    filters: "Filters",
    home: "Home",
    map_attr: "© OpenStreetMap contributors",
    map_no_home: "No home location known.",
    map_none: "No items with a location in this tab.",
    e_entity: "NDW Verkeer sensor",
    e_title: "Title",
    e_sections: "Sections",
    e_default_section: "Open first",
    e_mode: "Layout",
    e_max_items: "Items per section",
    e_radius_km: "Radius filter (km, 0 = off)",
    e_planned_filter: "Planned tab shows",
    e_ending: "Ending soon (hours)",
    e_show_map: "Map open by default",
    e_show_incidents: "Show live incidents",
    e_sort: "Sort",
    e_auto: "Automatic",
    e_full: "Full",
    e_compact: "Compact",
    sort_label: "Sort",
    sort_auto: "automatic",
    sort_end_desc: "End ↓",
    accidents_only: "Accidents only",
    accidents_hint: "Only sudden reports from the live feed (accidents, breakdowns, obstructions).",
    on: "On",
    off: "Off",
    settings: "Settings",
    empty_accidents: "No accidents or other live incidents right now.",
  },
};

// Material Design Icons paths (Apache-2.0, https://pictogrammers.com/library/mdi/)
const NDW_T_ICON = {
  works: "M17 15L18 19H21V22H3V19H6L7 15H17M15 8L16 12H8L9 8H15M13 1L14 5H10L11 1H13Z",
  closure:
    "M12 2C17.5 2 22 6.5 22 12S17.5 22 12 22 2 17.5 2 12 6.5 2 12 2M12 4C10.1 4 8.4 4.6 7.1 5.7L18.3 16.9C19.3 15.5 20 13.8 20 12C20 7.6 16.4 4 12 4M16.9 18.3L5.7 7.1C4.6 8.4 4 10.1 4 12C4 16.4 7.6 20 12 20C13.9 20 15.6 19.4 16.9 18.3Z",
  event:
    "M19 19H5V8H19M16 1V3H8V1H6V3H5C3.9 3 3 3.9 3 5V19C3 20.11 3.9 21 5 21H19C20.11 21 21 20.11 21 19V5C21 3.9 20.11 3 19 3H18V1M10.88 12H7.27L10.19 14.11L9.08 17.56L12 15.43L14.92 17.56L13.8 14.12L16.72 12H13.12L12 8.56L10.88 12Z",
  accident:
    "M11 0V3H13V0H11M7.88 1.46L6.46 2.87L8.59 5L10 3.58L7.88 1.46M16.12 1.46L14 3.58L15.41 5L17.54 2.88L16.12 1.46M12 5A2 2 0 0 0 10 7V8H6.5C5.84 8 5.28 8.42 5.08 9L3 15V23A1 1 0 0 0 4 24H5A1 1 0 0 0 6 23V22H18V23A1 1 0 0 0 19 24H20A1 1 0 0 0 21 23V15L18.92 9C18.72 8.42 18.16 8 17.5 8H14V7A2 2 0 0 0 12 5M6.5 9.5H17.5L19 14H5L6.5 9.5M6.5 16A1.5 1.5 0 0 1 8 17.5A1.5 1.5 0 0 1 6.5 19A1.5 1.5 0 0 1 5 17.5A1.5 1.5 0 0 1 6.5 16M17.5 16A1.5 1.5 0 0 1 19 17.5A1.5 1.5 0 0 1 17.5 19A1.5 1.5 0 0 1 16 17.5A1.5 1.5 0 0 1 17.5 16Z",
  other: "M13 14H11V9H13M13 18H11V16H13M1 21H23L12 2L1 21Z",
  detour:
    "M3,4V12.5L6,9.5L9,13C10,14 10,15 10,15V21H14V14C14,14 14,13 13.47,12C12.94,11 12,10 12,10L9,6.58L11.5,4M18,4L13.54,8.47L14,9C14,9 14.93,10 15.47,11C15.68,11.4 15.8,11.79 15.87,12.13L21,7",
  congestion:
    "M8,11L9.5,6.5H18.5L20,11M18.5,16A1.5,1.5 0 0,1 17,14.5A1.5,1.5 0 0,1 18.5,13A1.5,1.5 0 0,1 20,14.5A1.5,1.5 0 0,1 18.5,16M9.5,16A1.5,1.5 0 0,1 8,14.5A1.5,1.5 0 0,1 9.5,13A1.5,1.5 0 0,1 11,14.5A1.5,1.5 0 0,1 9.5,16M19.92,6C19.71,5.4 19.14,5 18.5,5H9.5C8.86,5 8.29,5.4 8.08,6L6,12V20A1,1 0 0,0 7,21H8A1,1 0 0,0 9,20V19H19V20A1,1 0 0,0 20,21H21A1,1 0 0,0 22,20V12L19.92,6M14.92,3C14.71,2.4 14.14,2 13.5,2H4.5C3.86,2 3.29,2.4 3.08,3L1,9V17A1,1 0 0,0 2,18H3A1,1 0 0,0 4,17V12.91C3.22,12.63 2.82,11.77 3.1,11C3.32,10.4 3.87,10 4.5,10H4.57L5.27,8H3L4.5,3.5H15.09L14.92,3Z",
  speed:
    "M12 16C13.66 16 15 14.66 15 13C15 11.88 14.39 10.9 13.5 10.39L3.79 4.77L9.32 14.35C9.82 15.33 10.83 16 12 16M12 3C10.19 3 8.5 3.5 7.03 4.32L9.13 5.53C10 5.19 11 5 12 5C16.42 5 20 8.58 20 13C20 15.21 19.11 17.21 17.66 18.65H17.65C17.26 19.04 17.26 19.67 17.65 20.06C18.04 20.45 18.68 20.45 19.07 20.07C20.88 18.26 22 15.76 22 13C22 7.5 17.5 3 12 3M2 13C2 15.76 3.12 18.26 4.93 20.07C5.32 20.45 5.95 20.45 6.34 20.06C6.73 19.67 6.73 19.04 6.34 18.65C4.89 17.2 4 15.21 4 13C4 12 4.19 11 4.54 10.1L3.33 8C2.5 9.5 2 11.18 2 13Z",
  obstruction:
    "M11,15H13V17H11V15M11,7H13V13H11V7M12,3A9,9 0 0,0 3,12A9,9 0 0,0 12,21A9,9 0 0,0 21,12A9,9 0 0,0 12,3M12,19C8.14,19 5,15.86 5,12C5,8.14 8.14,5 12,5C15.86,5 19,8.14 19,12C19,15.86 15.86,19 12,19M20.5,20.5C22.66,18.31 24,15.31 24,12C24,8.69 22.66,5.69 20.5,3.5L19.42,4.58C21.32,6.5 22.5,9.11 22.5,12C22.5,14.9 21.32,17.5 19.42,19.42L20.5,20.5M4.58,19.42C2.68,17.5 1.5,14.9 1.5,12C1.5,9.11 2.68,6.5 4.58,4.58L3.5,3.5C1.34,5.69 0,8.69 0,12C0,15.31 1.34,18.31 3.5,20.5L4.58,19.42Z",
  pin: "M12,11.5A2.5,2.5 0 0,1 9.5,9A2.5,2.5 0 0,1 12,6.5A2.5,2.5 0 0,1 14.5,9A2.5,2.5 0 0,1 12,11.5M12,2A7,7 0 0,0 5,9C5,14.25 12,22 12,22C12,22 19,14.25 19,9A7,7 0 0,0 12,2Z",
  chevron: "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
  clock:
    "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z",
  tune: "M3,17V19H9V17H3M3,5V7H13V5H3M13,21V19H21V17H13V15H11V21H13M7,9V11H3V13H7V15H9V9H7M21,13V11H11V13H21M15,9H17V7H21V5H17V3H15V9Z",
  refresh:
    "M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z",
  home: "M12,3L2,12H5V20H19V12H22L12,3M12,7.7C14.1,7.7 15.8,9.4 15.8,11.5C15.8,14.5 12,18 12,18C12,18 8.2,14.5 8.2,11.5C8.2,9.4 9.9,7.7 12,7.7M12,10A1.5,1.5 0 0,0 10.5,11.5A1.5,1.5 0 0,0 12,13A1.5,1.5 0 0,0 13.5,11.5A1.5,1.5 0 0,0 12,10Z",
  map: "M20.5,3L20.34,3.03L15,5.1L9,3L3.36,4.9C3.15,4.97 3,5.15 3,5.38V20.5A0.5,0.5 0 0,0 3.5,21L3.66,20.97L9,18.9L15,21L20.64,19.1C20.85,19.03 21,18.85 21,18.62V3.5A0.5,0.5 0 0,0 20.5,3M10,5.47L14,6.87V18.53L10,17.13V5.47M5,6.46L8,5.45V17.15L5,18.31V6.46M19,17.54L16,18.55V6.86L19,5.7V17.54Z",
  check:
    "M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M10 17L5 12L6.41 10.59L10 14.17L17.59 6.58L19 8L10 17Z",
  alert:
    "M13,13H11V7H13M13,17H11V15H13M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z",
};

const NDW_T_COLOR = {
  works: "#f59e0b",
  closure: "#ef4444",
  detour: "#3b82f6",
  event: "#8b5cf6",
  accident: "#dc2626",
  obstruction: "#f97316",
  congestion: "#eab308",
  speed: "#64748b",
  other: "#6b7280",
};

const NDW_T_SECTIONS = ["live", "near", "planned"];

/** Category for items that have no `category` field. */
function ndwTCategory(item) {
  if (item.category) return item.category;
  const key = String(item.type || "").toLowerCase();
  if (key.includes("maintenance") || key.includes("construction")) return "works";
  if (key.includes("rerout")) return "detour";
  if (key.includes("roadorcarriageway") || key.includes("lane") || key.includes("closure")) return "closure";
  if (key.includes("event")) return "event";
  if (key.includes("accident")) return "accident";
  if (key.includes("obstruction")) return "obstruction";
  if (key.includes("abnormaltraffic")) return "congestion";
  if (key.includes("speed")) return "speed";
  return "other";
}

const pad2 = (n) => String(n).padStart(2, "0");

class NdwVerkeerCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "";
    this._tabTouched = false;
    this._expanded = new Set();
    this._selected = "";
    this._filter = "all";
    this._sort = "";
    this._date = "";
    this._dateMode = "active";
    this._datePreset = "all";
    this._search = "";
    this._mapOn = null;
    this._filtersOpen = false;
    this._feedOpen = false;
    this._limit = {};
    this._plannedFilter = "";
    this._accidentsOnly = false;
    this._rev = 0;
    this._fingerprint = "";
    this._dtf = {};
    this._searchTimer = null;
    this._focusSearch = null;
    this._ro = null;
    this._lastWidth = 0;
    this._onClick = this._onClick.bind(this);
    this._onChange = this._onChange.bind(this);
    this._onInput = this._onInput.bind(this);
    this._onKey = this._onKey.bind(this);
  }

  // ------------------------------------------------------------------ config
  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Please define an entity (the NDW Verkeer main sensor).");
    }
    const sections = (Array.isArray(config.sections) ? config.sections : NDW_T_SECTIONS).filter((s) =>
      NDW_T_SECTIONS.includes(s)
    );
    this.config = {
      ...config,
      sections: sections.length ? sections : NDW_T_SECTIONS,
      mode: config.mode === "compact" ? "compact" : "full",
    };
    this._sort = config.sort ? String(config.sort) : "";
    if (config.default_date) {
      this._date = String(config.default_date);
      this._datePreset = "pick";
    }
    if (config.date_mode) this._dateMode = String(config.date_mode);
    this._plannedFilter = ["upcoming", "active", "all"].includes(config.planned_filter)
      ? config.planned_filter
      : "upcoming";
    this._mapOn = config.show_map === true;
    this._tab = "";
    this._tabTouched = false;
    this._limit = {};
    this._fingerprint = "";
    this._sibCache = {};
    this._accidentsOnly = false;
    if (this._hass) this.hass = this._hass;
  }

  static getStubConfig(hass) {
    const states = (hass && hass.states) || {};
    const entity = Object.keys(states).find(
      (id) => id.startsWith("sensor.ndw_verkeer") && states[id].attributes && states[id].attributes.items
    );
    return { entity: entity || "sensor.ndw_verkeer", sections: ["live", "near", "planned"], mode: "full" };
  }

  static getConfigElement() {
    return document.createElement("ndw-verkeer-card-editor");
  }

  getCardSize() {
    return this.config && this.config.mode === "compact" ? 5 : 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  connectedCallback() {
    if (typeof ResizeObserver === "function" && !this._ro) {
      this._ro = new ResizeObserver(() => {
        const w = Math.round(this.getBoundingClientRect().width);
        if (w && Math.abs(w - this._lastWidth) > 24 && this._mapOn) {
          this._lastWidth = w;
          this._drawMap();
        }
      });
    }
    if (this._ro) this._ro.observe(this);
  }

  disconnectedCallback() {
    if (this._ro) this._ro.disconnect();
  }

  // -------------------------------------------------------------------- hass
  set hass(hass) {
    this._hass = hass;
    if (!this.config) return;
    const stateObj = hass.states[this.config.entity];
    if (!stateObj) {
      this.shadowRoot.innerHTML = `<ha-card><div style="padding:16px;color:var(--error-color)">${this._t(
        "entity_missing"
      )}: ${this._esc(this.config.entity)}</div></ha-card>`;
      this._fingerprint = "";
      return;
    }
    const status = this._statusObj(hass);
    const fingerprint = JSON.stringify([
      stateObj.last_updated,
      status ? status.last_updated : "",
      hass.language,
      this._dark(),
      Math.floor(Date.now() / 60000),
      this._rev,
    ]);
    if (fingerprint === this._fingerprint) return;
    this._fingerprint = fingerprint;
    this._render(stateObj, status);
  }

  _dark() {
    return !!(this._hass && this._hass.themes && this._hass.themes.darkMode);
  }

  /** The sibling sensor of this integration (by device, else by entity id). */
  _sibling(translationKey, suffix) {
    const hass = this._hass;
    const entity = this.config.entity;
    const key = `${translationKey}|${entity}`;
    this._sibCache = this._sibCache || {};
    if (this._sibCache[key] && hass.states[this._sibCache[key]]) return hass.states[this._sibCache[key]];
    let found = "";
    const reg = hass.entities && hass.entities[entity];
    if (reg && reg.device_id) {
      found =
        Object.keys(hass.entities).find(
          (id) => hass.entities[id].device_id === reg.device_id && hass.entities[id].translation_key === translationKey
        ) || "";
    }
    if (!found && hass.states[`${entity}_${suffix}`]) found = `${entity}_${suffix}`;
    this._sibCache[key] = found;
    return found ? hass.states[found] : null;
  }

  _statusObj(hass) {
    const cfg = this.config.status_entity;
    if (cfg) return hass.states[cfg] || null;
    return this._sibling("last_update_status", "last_update_status");
  }

  // ---------------------------------------------------------------- strings
  _lang() {
    const lang = String((this._hass && this._hass.language) || "nl").slice(0, 2);
    return NDW_T_STR[lang] ? lang : "en";
  }

  _t(key, vars) {
    let s = NDW_T_STR[this._lang()][key] || NDW_T_STR.en[key] || key;
    if (vars) for (const k of Object.keys(vars)) s = s.replace(`{${k}}`, vars[k]);
    return s;
  }

  _esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _svg(name, cls) {
    return `<svg class="ic ${cls || ""}" viewBox="0 0 24 24" aria-hidden="true"><path d="${NDW_T_ICON[name] || NDW_T_ICON.other}"/></svg>`;
  }

  // ------------------------------------------------------------------- time
  _tz() {
    const h = this._hass;
    if (h && h.locale && h.locale.time_zone === "server" && h.config && h.config.time_zone) return h.config.time_zone;
    return undefined;
  }

  _locale() {
    return this._lang() === "nl" ? "nl-NL" : "en-GB";
  }

  _parts(date) {
    const tz = this._tz();
    const key = tz || "local";
    if (!this._dtf[key]) {
      this._dtf[key] = new Intl.DateTimeFormat("en-GB", {
        timeZone: tz,
        year: "numeric",
        month: "numeric",
        day: "numeric",
        hour: "numeric",
        minute: "numeric",
        hourCycle: "h23",
      });
    }
    const out = {};
    for (const p of this._dtf[key].formatToParts(date)) out[p.type] = Number(p.value);
    return out;
  }

  _dayNum(date) {
    const p = this._parts(date);
    return Date.UTC(p.year, p.month - 1, p.day) / 864e5;
  }

  _fmtDay(date, now) {
    const opts = { weekday: "short", day: "numeric", month: "short", timeZone: this._tz() };
    if (this._parts(date).year !== this._parts(now).year) opts.year = "numeric";
    return date.toLocaleDateString(this._locale(), opts);
  }

  _fmtClock(date) {
    const p = this._parts(date);
    if ((p.hour === 0 && p.minute === 0) || (p.hour === 23 && p.minute === 59)) return "";
    return `${pad2(p.hour)}:${pad2(p.minute)}`;
  }

  /** "vandaag 06:00", "morgen 20:00", "over 3 dagen · ma 14 dec 06:00". */
  _when(date, now) {
    if (!date) return "";
    const diff = this._dayNum(date) - this._dayNum(now);
    const clock = this._fmtClock(date);
    const withClock = (s) => (clock ? `${s} ${clock}` : s);
    if (diff === 0) return withClock(this._t("today"));
    if (diff === 1) return withClock(this._t("tomorrow"));
    if (diff === -1) return withClock(this._t("yesterday"));
    if (diff === 2) return withClock(this._t("day_after"));
    if (diff === -2) return withClock(this._t("day_before"));
    const abs = withClock(this._fmtDay(date, now));
    if (Math.abs(diff) <= 14) {
      const rel = diff > 0 ? this._t("in_days", { n: diff }) : this._t("days_ago", { n: -diff });
      return `${rel} · ${abs}`;
    }
    return abs;
  }

  _ago(date, now) {
    const min = Math.max(0, Math.round((now - date) / 60000));
    if (min < 1) return this._t("just_now");
    if (min < 60) return `${min} ${this._t("ago_min")}`;
    const h = Math.round(min / 60);
    if (h < 48) return `${h} ${this._t("ago_hour")}`;
    return `${Math.round(h / 24)} ${this._t("ago_day")}`;
  }

  _clockOf(date, now) {
    const c = `${pad2(this._parts(date).hour)}:${pad2(this._parts(date).minute)}`;
    return this._dayNum(date) === this._dayNum(now) ? c : `${this._fmtDay(date, now)} ${c}`;
  }

  _iso(value) {
    if (!value) return null;
    const d = new Date(value);
    return Number.isNaN(d.getTime()) ? null : d;
  }

  /** Prefer ISO fields; fall back to "DD-MM-YYYY HH:MM" of 1.0.x items. */
  _dateOf(item, field) {
    const iso = this._iso(item[`${field}_iso`]);
    if (iso) return iso;
    const s = String(item[field] || "").trim();
    const m = s.match(/^(\d{2})-(\d{2})-(\d{4})(?:\s+(\d{2}):(\d{2}))?/);
    if (m) return new Date(+m[3], +m[2] - 1, +m[1], +(m[4] || 0), +(m[5] || 0));
    return this._iso(s);
  }

  _km(km) {
    const n = Number(km);
    if (!Number.isFinite(n)) return "";
    if (n < 1) return `${Math.round(n * 1000)} m`;
    const text = n < 10 ? n.toFixed(1) : String(Math.round(n));
    return `${this._lang() === "nl" ? text.replace(".", ",") : text} km`;
  }

  // ----------------------------------------------------------------- models
  _model(item, incident, now, soonMs) {
    const cat = ndwTCategory(item);
    const start = this._dateOf(item, "start");
    const end = this._dateOf(item, "end");
    const pStart = this._iso(item.next_start);
    const pEnd = this._iso(item.next_end);
    let active;
    if (incident) active = true;
    else if (pStart && pEnd) active = pStart <= now && now <= pEnd;
    else if (start || end) active = (!start || start <= now) && (!end || end >= now);
    else active = item.active !== false;
    let status = "planned";
    if (active) status = end && end - now <= soonMs ? "ending" : "active";
    const road = String(item.road || "").trim();
    const loc = String(item.location || "").trim();
    const mun = String(item.municipality || "").replace(/^Gemeente\s+/i, "").trim();
    const title = road || loc || mun || this._t("unknown_location");
    let sub = "";
    if (road && loc) sub = loc.toLowerCase().startsWith(road.toLowerCase()) ? loc.slice(road.length).trim() : loc;
    const subParts = [sub, mun].filter((x) => x && !title.toLowerCase().includes(x.toLowerCase()));
    const feed = item.feed || (/_CLOSED$/.test(String(item.id || "")) ? "closures" : "");
    return {
      item,
      id: String(item.id || `${title}-${start || ""}`),
      cat,
      incident,
      feed,
      title,
      sub: subParts.join(" · "),
      start,
      end,
      pStart,
      pEnd,
      active,
      status,
      dist: item.distance_km == null ? null : Number(item.distance_km),
      near: !!item.near,
      lat: Number(item.latitude),
      lon: Number(item.longitude),
    };
  }

  _models(attrs, now) {
    const cfg = this.config;
    const soonMs = (Number(cfg.ending_soon_hours) > 0 ? Number(cfg.ending_soon_hours) : 24) * 3600e3;
    const list = [];
    const items = Array.isArray(attrs.items) ? attrs.items : Array.isArray(attrs.history) ? attrs.history : [];
    for (const it of items) list.push(this._model(it, false, now, soonMs));
    if (cfg.show_incidents !== false && Array.isArray(attrs.incidents)) {
      for (const it of attrs.incidents) list.push(this._model(it, true, now, soonMs));
    }
    const radius = Number(cfg.radius_km) || 0;
    const nearKm = Number(cfg.near_km) || 0;
    return list.filter((m) => {
      if (m.end && m.end < now) return false;
      if (radius > 0 && m.dist != null && m.dist > radius) return false;
      if (nearKm > 0) m.near = m.dist != null && m.dist <= nearKm;
      return true;
    });
  }

  _overlaps(m, from, to) {
    const s = m.start || from;
    const e = m.end || to;
    return s <= to && e >= from;
  }

  _uiFilter(list, now) {
    let out = list;
    if (this._filter !== "all") out = out.filter((m) => m.cat === this._filter);
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const endOf = (d, plus) => {
      const e = new Date(d);
      e.setDate(e.getDate() + plus);
      e.setHours(23, 59, 59);
      return e;
    };
    if (this._datePreset === "today") out = out.filter((m) => this._overlaps(m, today, endOf(today, 0)));
    else if (this._datePreset === "7d") out = out.filter((m) => this._overlaps(m, today, endOf(today, 6)));
    else if (this._datePreset === "pick" && this._date) {
      const day = new Date(`${this._date}T00:00:00`);
      out = out.filter((m) => {
        if (this._dateMode === "starting") {
          const s = m.start;
          return !!s && s.getFullYear() === day.getFullYear() && s.getMonth() === day.getMonth() && s.getDate() === day.getDate();
        }
        return this._overlaps(m, day, endOf(day, 0));
      });
    }
    const q = this._search.trim().toLowerCase();
    if (q) {
      out = out.filter((m) =>
        [m.item.description, m.item.location, m.item.road, m.item.municipality, m.item.impact, m.item.detour]
          .filter(Boolean)
          .join(" ")
          .toLowerCase()
          .includes(q)
      );
    }
    return out;
  }

  _sections(models) {
    const pf = this._plannedFilter;
    const out = {
      live: models.filter((m) => m.incident || (m.feed === "closures" && m.active)),
      near: models.filter((m) => m.near),
      planned: models.filter((m) => {
        if (m.incident) return false;
        if (pf === "all") return true;
        if (pf === "active") return m.active && m.feed !== "closures";
        return !m.active;
      }),
    };
    const dist = (a, b) => (a.dist ?? 1e9) - (b.dist ?? 1e9);
    const startOf = (m) => (m.pStart || m.start || new Date(0)).getTime();
    const endOfM = (m) => (m.pEnd || m.end || new Date(8.64e15)).getTime();
    const sorter = {
      distance: dist,
      start_asc: (a, b) => startOf(a) - startOf(b),
      start_desc: (a, b) => startOf(b) - startOf(a),
      end_asc: (a, b) => endOfM(a) - endOfM(b),
      end_desc: (a, b) => endOfM(b) - endOfM(a),
    };
    for (const key of Object.keys(out)) {
      const custom = sorter[this._sort];
      if (custom) out[key].sort(custom);
      else if (key === "planned") out[key].sort((a, b) => startOf(a) - startOf(b) || dist(a, b));
      else if (key === "near") out[key].sort((a, b) => (b.active ? 1 : 0) - (a.active ? 1 : 0) || dist(a, b));
      else out[key].sort(dist);
    }
    return out;
  }

  // ------------------------------------------------------------ feed status
  _feedInfo(stateObj, attrs, statusObj, now) {
    let feeds = attrs.feeds || (statusObj && statusObj.attributes && statusObj.attributes.feeds) || null;
    if (!feeds && statusObj && statusObj.attributes) {
      // Integration 1.1.0-beta.1: feed_<key> = HTTP status, or the error text.
      const derived = {};
      for (const [k, v] of Object.entries(statusObj.attributes)) {
        if (!k.startsWith("feed_") || v == null) continue;
        const code = typeof v === "number" ? v : null;
        derived[k.slice(5)] = {
          state: code === 304 ? "unchanged" : code === 200 ? "fresh" : "error",
          http_status: code,
          error: code == null ? String(v) : null,
        };
      }
      if (Object.keys(derived).length) feeds = derived;
    }
    let overall = attrs.status || (statusObj && ["ok", "partial", "error"].includes(statusObj.state) ? statusObj.state : "");
    if (stateObj.state === "unavailable") overall = "error";
    const list = feeds ? Object.values(feeds) : [];
    if (!overall && list.length) overall = list.every((f) => f.state === "error") ? "error" : list.some((f) => f.state === "error") ? "partial" : "ok";
    let kind = "";
    if (overall === "error") kind = "error";
    else if (overall === "partial") kind = "partial";
    else if (list.length && list.every((f) => f.state === "unchanged")) kind = "unchanged";
    else if (list.length && list.every((f) => f.state === "pending")) kind = "pending";
    else if (overall === "ok" || list.length) kind = "fresh";
    let last = this._iso(attrs.last_success);
    if (!last) {
      const t = this._sibling("last_update_time", "last_update_time");
      if (t && t.state && t.state !== "unknown" && t.state !== "unavailable") last = this._iso(t.state);
    }
    if (!last && stateObj.state !== "unavailable") last = this._iso(stateObj.last_updated);
    return { feeds, kind, last, now };
  }

  // ----------------------------------------------------------------- events
  _bump() {
    this._rev += 1;
    this._fingerprint = "";
    if (this._hass) this.hass = this._hass;
  }

  _onClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target) {
      const mk = event.target.closest("[data-mk]");
      if (mk) this._select(mk.getAttribute("data-mk"));
      return;
    }
    const action = target.getAttribute("data-action");
    if (action === "toggle") {
      const id = target.getAttribute("data-id") || "";
      const open = !this._expanded.has(id);
      if (open) this._expanded.add(id);
      else this._expanded.delete(id);
      target.classList.toggle("open", open);
      target.setAttribute("aria-expanded", String(open));
      return;
    }
    if (action === "tab") {
      this._tab = target.getAttribute("data-tab");
      this._tabTouched = true;
    } else if (action === "map") this._mapOn = !this._mapOn;
    else if (action === "filters") this._filtersOpen = !this._filtersOpen;
    else if (action === "feed") this._feedOpen = !this._feedOpen;
    else if (action === "more") {
      const sec = target.getAttribute("data-sec");
      this._limit[sec] = (this._limit[sec] || this._max()) + this._max();
    } else if (action === "filter") this._filter = target.getAttribute("data-filter") || "all";
    else if (action === "accidents-only") this._accidentsOnly = !this._accidentsOnly;
    else if (action === "planned-filter") this._plannedFilter = target.getAttribute("data-pf") || "upcoming";
    else if (action === "date-preset") {
      this._datePreset = target.getAttribute("data-preset") || "all";
      if (this._datePreset !== "pick") this._date = "";
    } else return;
    this._bump();
  }

  _onKey(event) {
    if ((event.key === "Enter" || event.key === " ") && event.target.matches && event.target.matches("article.row")) {
      event.preventDefault();
      event.target.click();
    }
  }

  _onChange(event) {
    const t = event.target;
    if (!t || !t.name) return;
    if (t.name === "ndw-date") {
      this._date = t.value || "";
      this._datePreset = this._date ? "pick" : "all";
    } else if (t.name === "ndw-sort") this._sort = t.value || "";
    else if (t.name === "ndw-search") {
      // Chrome fires "change" on a text field that is removed while focused;
      // the debounced input handler already applied this value.
      if ((t.value || "") === this._search) return;
      this._search = t.value || "";
      this._focusSearch = null;
    } else return;
    this._bump();
  }

  _onInput(event) {
    const t = event.target;
    if (!t || t.name !== "ndw-search") return;
    clearTimeout(this._searchTimer);
    this._searchTimer = setTimeout(() => {
      this._search = t.value || "";
      this._focusSearch = t.selectionStart;
      this._bump();
    }, 300);
  }

  _select(id) {
    this._expanded.add(id);
    this._selected = id;
    this._bump();
    const row = [...this.shadowRoot.querySelectorAll("article.row")].find((r) => r.getAttribute("data-id") === id);
    if (row && row.scrollIntoView) row.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  _max() {
    return Math.max(1, Number(this.config.max_items) || 25);
  }

  /** The order a tab uses when `sort` is automatic. */
  _autoSort(tab) {
    return tab === "planned" ? "start_asc" : "distance";
  }

  // ---------------------------------------------------------------- render
  _row(m, now) {
    const open = this._expanded.has(m.id);
    const compact = this.config.mode === "compact";
    const it = m.item;
    const color = NDW_T_COLOR[m.cat] || NDW_T_COLOR.other;
    const statusLabel = this._t(m.status === "active" ? "st_active" : m.status === "ending" ? "st_ending" : "st_planned");
    const s = m.pStart || m.start;
    const e = m.pEnd || m.end;
    // One-line time for compact rows and the collapsed summary.
    let short = "";
    if (m.active) short = e ? `${this._t("until")} ${this._when(e, now)}` : s ? `${this._t("since")} ${this._when(s, now)}` : this._t("open_end");
    else short = s ? `${this._t("from")} ${this._when(s, now)}` : "";
    const periodic = !!(m.pStart && m.pEnd);
    const times = `<div class="times">
        ${s ? `<span class="t">${this._svg("clock")}<b>${this._t(periodic ? "period" : "start")}</b> ${this._esc(this._when(s, now))}</span>` : ""}
        <span class="t">${this._svg("clock")}<b>${this._t("end")}</b> ${this._esc(e ? this._when(e, now) : this._t("open_end"))}</span>
      </div>`;
    const total =
      periodic && (m.start || m.end)
        ? `<p class="kv"><b>${this._t("total")}</b> ${this._esc(m.start ? this._when(m.start, now) : "?")} → ${this._esc(m.end ? this._when(m.end, now) : this._t("open_end"))}</p>`
        : "";
    const desc = String(it.description || "");
    const dist = m.dist != null ? `<span class="dist ${m.near ? "is-near" : ""}">${this._svg("pin")}${this._esc(this._km(m.dist))}</span>` : "";
    return `<article class="row st-${m.status} ${m.near ? "near" : ""} ${open ? "open" : ""} ${this._selected === m.id ? "sel" : ""}" data-action="toggle" data-id="${this._esc(m.id)}" style="--c:${color}" tabindex="0" role="button" aria-expanded="${open}">
      <div class="ico">${this._svg(m.cat)}</div>
      <div class="body">
        <div class="l1"><h3>${this._esc(m.title)}</h3><span class="chip st-${m.status}"><i class="dot"></i>${this._esc(statusLabel)}</span></div>
        <div class="l2">${m.sub ? `<span class="sub">${this._esc(m.sub)}</span>` : ""}${dist}${m.near ? `<span class="tag">${this._t("near_tag")}</span>` : ""}<span class="cat">${this._esc(this._t(m.cat === "detour" ? "detour_cat" : m.cat))}</span></div>
        ${compact ? `<div class="short">${this._esc(short)}</div>` : times}
        ${!compact && it.impact ? `<p class="impact">${this._esc(it.impact)}</p>` : ""}
        ${!compact && desc ? `<p class="desc">${this._esc(desc)}</p>` : ""}
        <div class="more"><div class="more-in">
          ${compact ? times : ""}
          ${total}
          ${compact && it.impact ? `<p class="impact">${this._esc(it.impact)}</p>` : ""}
          ${desc ? `<p class="fulltext">${this._esc(desc)}</p>` : ""}
          ${it.detour ? `<p class="detour">${this._svg("detour")}<span><b>${this._t("detour")}:</b> ${this._esc(it.detour)}</span></p>` : ""}
          ${it.authority ? `<p class="kv"><b>${this._t("authority")}</b> ${this._esc(it.authority)}</p>` : ""}
        </div></div>
      </div>
      ${this._svg("chevron", "chev")}
    </article>`;
  }

  _feedHtml(info) {
    if (!info.feeds) return "";
    return `<div class="feeds">${Object.entries(info.feeds)
      .map(([key, f]) => {
        const label = this._t(`feed_${key}`) === `feed_${key}` ? key : this._t(`feed_${key}`);
        const st = f.state || "pending";
        const text =
          st === "fresh"
            ? `${this._t("fs_fresh")} (${f.http_status || 200})`
            : st === "unchanged"
            ? this._t("fs_unchanged")
            : st === "error"
            ? `${this._t("fs_error")}: ${f.error || (f.http_status ? `HTTP ${f.http_status}` : "?")}`
            : this._t("fs_pending");
        const checked = this._iso(f.checked);
        return `<div class="feed fs-${st}"><i class="dot"></i><b>${this._esc(label)}</b> ${this._esc(text)}${
          checked ? ` · ${this._t("checked")} ${this._esc(this._ago(checked, info.now))}` : ""
        }</div>`;
      })
      .join("")}</div>`;
  }

  _render(stateObj, statusObj) {
    const now = new Date();
    const attrs = stateObj.attributes || {};
    const cfg = this.config;
    const compact = cfg.mode === "compact";
    const unavailable = stateObj.state === "unavailable";
    const info = this._feedInfo(stateObj, attrs, statusObj, now);
    const models = unavailable ? [] : this._models(attrs, now);
    const all = this._sections(this._uiFilter(models, now));
    if (this._accidentsOnly) {
      // Setting "Accidents only": keep the sudden reports of the live feed everywhere.
      for (const key of Object.keys(all)) all[key] = all[key].filter((m) => m.incident);
    }
    const sections = cfg.sections;
    if (!this._tabTouched || !sections.includes(this._tab)) {
      this._tab = (sections.find((s) => all[s].length) || sections[0]) || "live";
      if (cfg.default_section && sections.includes(cfg.default_section) && cfg.default_section !== "auto") this._tab = cfg.default_section;
    }
    const tab = this._tab;
    const list = all[tab] || [];
    const limit = this._limit[tab] || this._max();
    const radius = Number(attrs.radius_km || 0);
    const nearKm = Number(cfg.near_km) || Number(attrs.near_km) || 1;
    const scope = radius ? `${radius} km ${this._t("radius")}` : this._t("nationwide");
    const homeLat = Number(attrs.home_latitude ?? (this._hass.config && this._hass.config.latitude));
    const homeLon = Number(attrs.home_longitude ?? (this._hass.config && this._hass.config.longitude));
    this._home = Number.isFinite(homeLat) && Number.isFinite(homeLon) && !(homeLat === 0 && homeLon === 0) ? [homeLat, homeLon] : null;
    this._mapRadius = Number(cfg.radius_km) > 0 ? Number(cfg.radius_km) : radius;
    this._nearKm = nearKm;
    this._mapItems = list.slice(0, limit);

    const chipKind = info.kind;
    const chipText = chipKind ? this._t(`fs_${chipKind}`) : "";
    const updated = info.last
      ? `${this._svg("refresh")}${this._t("updated")} ${this._esc(this._clockOf(info.last, now))} <span class="ago">(${this._esc(this._ago(info.last, now))})</span>`
      : "";
    const tabs = sections
      .map(
        (s) =>
          `<button type="button" role="tab" aria-selected="${s === tab}" class="tab ${s === tab ? "on" : ""} t-${s}" data-action="tab" data-tab="${s}"><span>${this._t(s)}</span><b class="count">${all[s].length}</b></button>`
      )
      .join("");

    const cats = ["all", ...new Set(models.map((m) => m.cat))];
    const filters = this._filtersOpen
      ? `<div class="filters">
          <button type="button" class="setting" role="switch" aria-checked="${this._accidentsOnly}" data-action="accidents-only">
            <span class="setting-txt"><b>${this._t("accidents_only")}</b><small>${this._t("accidents_hint")}</small></span>
            <span class="switch ${this._accidentsOnly ? "on" : ""}" aria-hidden="true"><i></i></span>
          </button>
          <input class="search" type="search" name="ndw-search" placeholder="${this._esc(this._t("search"))}" value="${this._esc(this._search)}" />
          <div class="chips">${cats
            .map(
              (c) =>
                `<button type="button" class="fchip ${this._filter === c ? "on" : ""}" data-action="filter" data-filter="${c}">${c === "all" ? "" : this._svg(c)}${this._esc(this._t(c === "detour" ? "detour_cat" : c))}</button>`
            )
            .join("")}</div>
          <div class="chips">
            ${[["all", this._t("all_dates")], ["today", this._t("today_chip")], ["7d", this._t("week")]]
              .map(([v, l]) => `<button type="button" class="fchip ${this._datePreset === v ? "on" : ""}" data-action="date-preset" data-preset="${v}">${l}</button>`)
              .join("")}
            <label class="fchip ${this._datePreset === "pick" ? "on" : ""}">${this._t("date")} <input type="date" name="ndw-date" value="${this._esc(this._date)}" /></label>
            <label class="fchip sort">⇅ ${this._t("sort_label")}: <select name="ndw-sort" aria-label="${this._t("sort_label")}">${[["", `${this._t("sort_auto")} (${this._t(this._autoSort(tab) === "start_asc" ? "sort_start" : "sort_distance").toLowerCase()}${this._autoSort(tab) === "start_asc" ? " ↑" : ""})`], ["distance", this._t("sort_distance")], ["start_asc", `${this._t("sort_start")} ↑`], ["start_desc", `${this._t("sort_start")} ↓`], ["end_asc", `${this._t("sort_end")} ↑`], ["end_desc", this._t("sort_end_desc")]]
              .map(([v, l]) => `<option value="${v}" ${this._sort === v ? "selected" : ""}>${this._esc(l)}</option>`)
              .join("")}</select></label>
          </div>
        </div>`
      : "";
    const plannedBar =
      tab === "planned"
        ? `<div class="chips pf">${[["upcoming", this._t("upcoming")], ["active", this._t("active_f")], ["all", this._t("all_f")]]
            .map(([v, l]) => `<button type="button" class="fchip ${this._plannedFilter === v ? "on" : ""}" data-action="planned-filter" data-pf="${v}">${l}</button>`)
            .join("")}</div>`
        : "";
    const emptyKey =
      this._accidentsOnly && !this._search && this._filter === "all" && this._datePreset === "all"
        ? "empty_accidents"
        : this._search || this._filter !== "all" || this._datePreset !== "all"
        ? "empty_filter"
        : `empty_${tab}`;
    const rows = list.slice(0, limit).map((m) => this._row(m, now)).join("");
    const more = list.length > limit ? `<button type="button" class="more-btn" data-action="more" data-sec="${tab}">${this._t("more")} (${list.length - limit})</button>` : "";

    this.shadowRoot.innerHTML = `
      <style>${this._css()}</style>
      <ha-card class="${this._dark() ? "dark" : "light"} ${compact ? "m-compact" : "m-full"}">
        <div class="hd">
          <div class="hd-top">
            <h2>${this._esc(cfg.title || this._t("title"))}</h2>
            <div class="btns">
              <button type="button" class="ib ${this._mapOn ? "on" : ""}" data-action="map" title="${this._t("map")}" aria-label="${this._t("map")}" aria-pressed="${!!this._mapOn}">${this._svg("map")}</button>
              <button type="button" class="ib ${this._filtersOpen ? "on" : ""}" data-action="filters" title="${this._t("filters")}" aria-label="${this._t("filters")}" aria-pressed="${this._filtersOpen}">${this._svg("tune")}</button>
            </div>
          </div>
          <div class="meta">
            ${updated ? `<span class="upd">${updated}</span>` : ""}
            ${chipKind ? `<button type="button" class="chip fs-${chipKind}" data-action="feed" aria-expanded="${this._feedOpen}"><i class="dot"></i>${this._esc(chipText)}</button>` : ""}
            <span class="scope">${this._esc(scope)}</span>
          </div>
          ${this._feedOpen ? this._feedHtml(info) : ""}
        </div>
        <div class="tabs" role="tablist">${tabs}</div>
        ${filters}
        ${plannedBar}
        ${this._mapOn ? `<div class="map-wrap"><div class="map" data-map></div></div>` : ""}
        <div class="pane" data-tab="${tab}">
          ${unavailable ? `<p class="empty err">${this._svg("alert")}${this._t("unavailable")}</p>` : ""}
          ${!unavailable && !rows ? `<p class="empty">${this._t(emptyKey, { km: this._km(nearKm) })}</p>` : ""}
          ${rows}
          ${more}
        </div>
      </ha-card>`;
    const card = this.shadowRoot.querySelector("ha-card");
    card.addEventListener("click", this._onClick);
    card.addEventListener("change", this._onChange);
    card.addEventListener("input", this._onInput);
    card.addEventListener("keydown", this._onKey);
    if (this._mapOn) this._drawMap();
    if (this._focusSearch != null) {
      const input = this.shadowRoot.querySelector("input[name='ndw-search']");
      if (input) {
        input.focus();
        input.setSelectionRange(this._focusSearch, this._focusSearch);
      }
      this._focusSearch = null;
    }
  }

  // -------------------------------------------------------------------- map
  _drawMap() {
    const host = this.shadowRoot && this.shadowRoot.querySelector("[data-map]");
    if (!host) return;
    const compact = this.config.mode === "compact";
    const W = Math.max(240, Math.round(host.clientWidth || this.getBoundingClientRect().width - 32 || 480));
    const H = compact ? 170 : 250;
    host.style.height = `${H}px`;
    if (!this._home) {
      host.innerHTML = `<p class="map-msg">${this._t("map_no_home")}</p>`;
      return;
    }
    const [lat0, lon0] = this._home;
    const withPos = (this._mapItems || []).filter((m) => Number.isFinite(m.lat) && Number.isFinite(m.lon) && m.lat && m.lon);
    let R = this._mapRadius;
    if (!(R > 0)) R = Math.max(2, ...withPos.map((m) => m.dist || 0)) * 1.1;
    const half = Math.min(W, H) / 2 - 12;
    const mppNeeded = (R * 1000) / half;
    const cosLat = Math.cos((lat0 * Math.PI) / 180);
    const zf = Math.max(5, Math.min(17.99, Math.log2((156543.03392 * cosLat) / mppNeeded)));
    const z = Math.floor(zf);
    const mpp = (156543.03392 * cosLat) / 2 ** zf;
    const ts = 256 * 2 ** (zf - z); // tile size on screen (fractional zoom = scaled tiles)
    const world = (lat, lon) => {
      const size = 256 * 2 ** zf;
      const sin = Math.sin((lat * Math.PI) / 180);
      return [((lon + 180) / 360) * size, (0.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI)) * size];
    };
    const [cx, cy] = world(lat0, lon0);
    const left = cx - W / 2;
    const top = cy - H / 2;
    const n = 2 ** z;
    const tiles = [];
    for (let ty = Math.floor(top / ts); ty <= Math.floor((top + H) / ts); ty += 1) {
      for (let tx = Math.floor(left / ts); tx <= Math.floor((left + W) / ts); tx += 1) {
        if (ty < 0 || ty >= n) continue;
        const wrapped = ((tx % n) + n) % n;
        tiles.push(
          `<img class="tile" alt="" draggable="false" referrerpolicy="origin" style="left:${(tx * ts - left).toFixed(1)}px;top:${(ty * ts - top).toFixed(1)}px;width:${ts.toFixed(2)}px;height:${ts.toFixed(2)}px" src="https://tile.openstreetmap.org/${z}/${wrapped}/${ty}.png" onerror="this.style.visibility='hidden'">`
        );
      }
    }
    const rpx = (km) => (km * 1000) / mpp;
    const markers = withPos
      .map((m) => {
        const [x, y] = world(m.lat, m.lon);
        const px = x - left;
        const py = y - top;
        if (px < -10 || py < -10 || px > W + 10 || py > H + 10) return "";
        const color = NDW_T_COLOR[m.cat] || NDW_T_COLOR.other;
        return `<g class="mk ${m.near ? "near" : ""} ${m.active ? "act" : "plan"} ${this._selected === m.id ? "sel" : ""}" data-mk="${this._esc(m.id)}" transform="translate(${px.toFixed(1)} ${py.toFixed(1)})" style="--c:${color}">
          <title>${this._esc(m.title)}</title>${m.near ? `<circle class="pulse" r="9"/>` : ""}<circle class="dot" r="${m.near ? 8 : 6}"/></g>`;
      })
      .join("");
    const nearR = rpx(this._nearKm);
    host.innerHTML = `${tiles.join("")}
      <svg class="over" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
        <circle class="ring" cx="${W / 2}" cy="${H / 2}" r="${rpx(R).toFixed(1)}"/>
        ${nearR > 6 && nearR < rpx(R) ? `<circle class="ring near" cx="${W / 2}" cy="${H / 2}" r="${nearR.toFixed(1)}"/>` : ""}
        ${markers}
        <g class="homemk" transform="translate(${W / 2 - 12} ${H / 2 - 12})"><title>${this._t("home")}</title><circle cx="12" cy="12" r="13"/><path d="${NDW_T_ICON.home}"/></g>
      </svg>
      <a class="attr" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">${this._t("map_attr")}</a>
      ${withPos.length ? "" : `<p class="map-msg low">${this._t("map_none")}</p>`}`;
  }

  // ------------------------------------------------------------------ style
  _css() {
    return `
      :host { display:block; }
      ha-card { display:block; overflow:hidden; --c0: var(--primary-color, #03a9f4);
        --txt: var(--primary-text-color, #212121); --txt2: var(--secondary-text-color, #727272);
        --line: var(--divider-color, rgba(127,127,127,.25));
        --ok: var(--success-color, #43a047); --warn: var(--warning-color, #f59e0b);
        --bad: var(--error-color, #db4437); --info: var(--info-color, #2196f3);
        --soft: color-mix(in srgb, var(--txt) 5%, transparent); color: var(--txt); }
      .ic { width:1.15em; height:1.15em; fill:currentColor; flex:none; vertical-align:-0.2em; }
      button { font:inherit; color:inherit; cursor:pointer; }
      .hd { padding:14px 16px 6px; }
      .hd-top { display:flex; align-items:center; justify-content:space-between; gap:8px; }
      h2 { margin:0; font-size:1.2rem; font-weight:500; line-height:1.3; }
      .btns { display:flex; gap:4px; }
      .ib { border:0; background:transparent; width:36px; height:36px; border-radius:50%; display:grid; place-items:center; color:var(--txt2); transition:background .2s,color .2s; }
      .ib .ic { width:22px; height:22px; }
      .ib:hover { background:var(--soft); }
      .ib.on { color:var(--c0); background:color-mix(in srgb, var(--c0) 14%, transparent); }
      .meta { display:flex; flex-wrap:wrap; align-items:center; gap:6px 10px; margin-top:4px; font-size:.82rem; color:var(--txt2); }
      .upd .ic { margin-right:4px; }
      .scope { margin-left:auto; }
      .chip { display:inline-flex; align-items:center; gap:6px; border:0; border-radius:999px; padding:2px 10px; font-size:.74rem; font-weight:500; line-height:1.6; white-space:nowrap;
        background:color-mix(in srgb, var(--k) 16%, transparent); color:var(--k); }
      .dot { width:7px; height:7px; border-radius:50%; background:var(--k); display:inline-block; flex:none; }
      .st-active { --k: var(--warn); } .st-planned { --k: var(--info); } .st-ending { --k: var(--ok); }
      .fs-fresh { --k: var(--ok); } .fs-unchanged { --k: var(--info); } .fs-partial { --k: var(--warn); } .fs-error { --k: var(--bad); } .fs-pending { --k: var(--txt2); }
      .st-active .dot { animation:ndwPulse 1.8s ease-in-out infinite; }
      .feeds { margin:8px 0 2px; padding:8px 10px; border-radius:10px; background:var(--soft); font-size:.8rem; display:grid; gap:4px; animation:ndwIn .25s ease both; }
      .feed { display:flex; align-items:center; gap:6px; color:var(--txt2); }
      .feed .dot { background:var(--k); }
      .feed b { color:var(--txt); font-weight:500; }
      .tabs { display:flex; gap:4px; padding:6px 12px 0; border-bottom:1px solid var(--line); }
      .tab { flex:1; border:0; background:transparent; padding:9px 4px 10px; display:flex; align-items:center; justify-content:center; gap:7px; font-size:.9rem; font-weight:500; color:var(--txt2); border-bottom:3px solid transparent; margin-bottom:-1px; transition:color .2s,border-color .2s; min-width:0; }
      .tab span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
      .tab .count { font-size:.75rem; font-weight:600; min-width:1.5em; text-align:center; padding:1px 7px; border-radius:999px; background:var(--soft); }
      .tab.on { color:var(--txt); border-bottom-color:var(--c0); }
      .tab.on .count { background:var(--c0); color:var(--text-primary-color,#fff); }
      .tab.t-near.on .count { background:var(--warn); }
      .filters, .pf { padding:10px 16px 0; }
      .chips { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }
      .pf { display:flex; margin-top:0; }
      .fchip { border:1px solid var(--line); background:transparent; border-radius:999px; padding:3px 10px; font-size:.78rem; display:inline-flex; align-items:center; gap:5px; }
      .fchip.on { border-color:var(--c0); color:var(--c0); background:color-mix(in srgb, var(--c0) 10%, transparent); }
      .fchip input, .fchip select { border:0; background:transparent; color:inherit; font:inherit; max-width:130px; }
      .search { width:100%; box-sizing:border-box; padding:8px 12px; border:1px solid var(--line); border-radius:10px; background:transparent; color:var(--txt); font:inherit; }
      .map-wrap { padding:10px 16px 0; }
      .map { position:relative; overflow:hidden; border-radius:12px; background:#e8e6df; border:1px solid var(--line); animation:ndwIn .3s ease both; }
      .dark .map { background:#191b2c; }
      .tile { position:absolute; max-width:none; user-select:none; filter:var(--map-filter, none); }
      .dark .tile { filter:var(--map-filter, invert(.9) hue-rotate(170deg) brightness(1.5) contrast(1.2) saturate(.3)); }
      .over { position:absolute; inset:0; }
      .ring { fill:color-mix(in srgb, var(--c0) 7%, transparent); stroke:var(--c0); stroke-width:1.5; stroke-dasharray:6 5; }
      .ring.near { fill:color-mix(in srgb, var(--warn) 10%, transparent); stroke:var(--warn); stroke-dasharray:3 4; }
      .homemk circle { fill:var(--c0); stroke:#fff; stroke-width:2; }
      .homemk path { fill:#fff; }
      .mk { cursor:pointer; }
      .mk .dot { fill:var(--c); stroke:#fff; stroke-width:2; }
      .mk.plan .dot { fill-opacity:.55; }
      .mk.sel .dot { stroke:var(--txt); stroke-width:3; }
      .mk .pulse { fill:none; stroke:var(--warn); stroke-width:2; transform-origin:center; animation:ndwRing 2s ease-out infinite; }
      .attr { position:absolute; right:0; bottom:0; padding:1px 6px; font-size:10px; background:rgba(255,255,255,.8); color:#333; text-decoration:none; border-top-left-radius:6px; }
      .map-msg { position:absolute; inset:auto 0 8px; text-align:center; margin:0; font-size:.8rem; color:#333; }
      .map-msg.low { bottom:24px; } .map > .map-msg:first-child { inset:0; display:grid; place-items:center; color:var(--txt2); }
      .pane { padding:8px 8px 10px; animation:ndwIn .25s ease both; }
      .empty { margin:18px 12px; text-align:center; color:var(--txt2); }
      .empty.err { color:var(--bad); }
      .row { position:relative; display:flex; gap:12px; padding:10px 10px 10px 12px; margin:4px 0; border-radius:12px; cursor:pointer; border-left:4px solid transparent;
        transition:background .2s, box-shadow .2s; outline:none; }
      .row:hover, .row:focus-visible { background:var(--soft); }
      .row:focus-visible { box-shadow:0 0 0 2px var(--c0) inset; }
      .row.near { border-left-color:var(--warn); background:color-mix(in srgb, var(--warn) 9%, transparent); }
      .row.near.st-active { animation:ndwGlow 3s ease-in-out infinite; }
      .row.sel { box-shadow:0 0 0 2px var(--c0) inset; }
      .ico { width:38px; height:38px; border-radius:12px; display:grid; place-items:center; flex:none; color:var(--c); background:color-mix(in srgb, var(--c) 17%, transparent); }
      .ico .ic { width:22px; height:22px; }
      .body { flex:1; min-width:0; }
      .l1 { display:flex; align-items:flex-start; justify-content:space-between; gap:8px; }
      h3 { margin:0; font-size:.98rem; font-weight:500; line-height:1.35; overflow-wrap:anywhere; }
      .l2 { display:flex; flex-wrap:wrap; align-items:center; gap:2px 10px; margin-top:2px; font-size:.82rem; color:var(--txt2); }
      .dist { display:inline-flex; align-items:center; gap:2px; font-weight:500; color:var(--txt); } .dist.is-near { color:var(--warn); }
      .tag { font-size:.68rem; text-transform:uppercase; letter-spacing:.04em; font-weight:700; color:var(--warn); }
      .cat { opacity:.85; }
      .times { display:flex; flex-wrap:wrap; gap:2px 14px; margin-top:6px; font-size:.82rem; }
      .t { display:inline-flex; align-items:baseline; gap:5px; } .t b { font-weight:500; color:var(--txt2); } .t .ic { color:var(--txt2); align-self:center; width:1em; height:1em; }
      .short { margin-top:4px; font-size:.82rem; color:var(--txt2); }
      .impact { margin:6px 0 0; font-size:.84rem; font-weight:500; }
      p { margin:6px 0 0; }
      .desc { font-size:.84rem; color:var(--txt2); display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
      .open .desc { display:none; }
      .fulltext { font-size:.86rem; white-space:pre-line; }
      .detour { display:flex; gap:8px; align-items:flex-start; padding:8px 10px; border-radius:10px; background:color-mix(in srgb, var(--info) 12%, transparent); font-size:.84rem; }
      .detour .ic { color:var(--info); margin-top:1px; }
      .kv { font-size:.8rem; color:var(--txt2); } .kv b { font-weight:500; margin-right:4px; }
      .more { display:grid; grid-template-rows:0fr; transition:grid-template-rows .25s ease; }
      .more-in { overflow:hidden; min-height:0; }
      .open .more { grid-template-rows:1fr; }
      .chev { width:22px; height:22px; color:var(--txt2); transition:transform .25s; margin-top:2px; }
      .open .chev { transform:rotate(180deg); }
      .setting { display:flex; align-items:center; gap:12px; width:100%; text-align:left; border:1px solid var(--line); border-radius:12px; background:var(--soft); padding:8px 12px; margin-bottom:8px; }
      .setting-txt { display:flex; flex-direction:column; gap:2px; flex:1; min-width:0; }
      .setting-txt b { font-weight:500; }
      .setting-txt small { color:var(--txt2); font-size:.78rem; }
      .switch { width:38px; height:22px; border-radius:999px; background:color-mix(in srgb, var(--txt2) 45%, transparent); position:relative; flex:none; transition:background .2s; }
      .switch i { position:absolute; top:3px; left:3px; width:16px; height:16px; border-radius:50%; background:#fff; box-shadow:0 1px 2px rgba(0,0,0,.3); transition:transform .2s; }
      .switch.on { background:var(--c0); }
      .switch.on i { transform:translateX(16px); }
      .fchip.sort select { max-width:220px; }
      .more-btn { display:block; margin:8px auto 2px; border:1px solid var(--line); background:transparent; border-radius:999px; padding:6px 18px; font-size:.85rem; }
      .more-btn:hover { background:var(--soft); }
      .m-compact .hd { padding:10px 12px 4px; } .m-compact h2 { font-size:1.05rem; }
      .m-compact .row { padding:6px 8px 6px 10px; margin:2px 0; gap:10px; align-items:center; }
      .m-compact .ico { width:30px; height:30px; border-radius:9px; } .m-compact .ico .ic { width:18px; height:18px; }
      .m-compact h3 { font-size:.9rem; } .m-compact .l2 { font-size:.76rem; } .m-compact .cat { display:none; }
      .m-compact .chip { font-size:.68rem; padding:0 8px; }
      .m-compact .tab { padding:6px 2px 7px; font-size:.84rem; }
      @keyframes ndwIn { from { opacity:0; transform:translateY(5px); } to { opacity:1; transform:none; } }
      @keyframes ndwPulse { 0%,100% { opacity:1; transform:scale(1); } 50% { opacity:.45; transform:scale(.7); } }
      @keyframes ndwRing { 0% { opacity:.9; transform:scale(.8); } 100% { opacity:0; transform:scale(2.2); } }
      @keyframes ndwGlow { 0%,100% { box-shadow:0 0 0 0 transparent; } 50% { box-shadow:0 0 0 3px color-mix(in srgb, var(--warn) 25%, transparent); } }
      @media (max-width:420px) { .times { flex-direction:column; } .tab span { font-size:.82rem; } }
      @media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }
    `;
  }
}

// ------------------------------------------------------------------ editor
class NdwVerkeerCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    else this._render();
  }

  _lang() {
    const lang = String((this._hass && this._hass.language) || "nl").slice(0, 2);
    return NDW_T_STR[lang] ? lang : "en";
  }

  _t(key) {
    return NDW_T_STR[this._lang()][key] || NDW_T_STR.en[key] || key;
  }

  _schema() {
    const t = (k) => this._t(k);
    return [
      { name: "entity", required: true, selector: { entity: { domain: "sensor", integration: "ndw_verkeer" } } },
      { name: "title", selector: { text: {} } },
      {
        name: "sections",
        selector: {
          select: {
            multiple: true,
            mode: "list",
            options: NDW_T_SECTIONS.map((s) => ({ value: s, label: t(s) })),
          },
        },
      },
      {
        name: "default_section",
        selector: {
          select: {
            mode: "dropdown",
            options: [{ value: "auto", label: t("e_auto") }, ...NDW_T_SECTIONS.map((s) => ({ value: s, label: t(s) }))],
          },
        },
      },
      {
        name: "mode",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "full", label: t("e_full") },
              { value: "compact", label: t("e_compact") },
            ],
          },
        },
      },
      { name: "max_items", selector: { number: { min: 1, max: 200, mode: "box" } } },
      { name: "radius_km", selector: { number: { min: 0, max: 100, step: 0.5, mode: "box", unit_of_measurement: "km" } } },
      {
        name: "planned_filter",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "upcoming", label: t("upcoming") },
              { value: "active", label: t("active_f") },
              { value: "all", label: t("all_f") },
            ],
          },
        },
      },
      { name: "ending_soon_hours", selector: { number: { min: 1, max: 720, mode: "box", unit_of_measurement: "h" } } },
      { name: "show_map", selector: { boolean: {} } },
      { name: "show_incidents", selector: { boolean: {} } },
      {
        name: "sort",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "", label: t("e_auto") },
              { value: "distance", label: t("sort_distance") },
              { value: "start_asc", label: `${t("sort_start")} ↑` },
              { value: "start_desc", label: `${t("sort_start")} ↓` },
              { value: "end_asc", label: `${t("sort_end")} ↑` },
            ],
          },
        },
      },
    ];
  }

  _render() {
    if (!this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const value = { ...ev.detail.value };
        for (const k of Object.keys(value)) {
          if (value[k] === "" || value[k] === undefined || (k === "default_section" && value[k] === "auto")) delete value[k];
        }
        this._config = value;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = this._schema();
    this._form.data = {
      default_section: "auto",
      mode: "full",
      max_items: 25,
      radius_km: 0,
      planned_filter: "upcoming",
      ending_soon_hours: 24,
      show_map: false,
      show_incidents: true,
      sort: "",
      ...this._config,
    };
    this._form.computeLabel = (schema) => this._t(`e_${schema.name}`);
  }
}

if (!customElements.get(NDW_T_TYPE)) customElements.define(NDW_T_TYPE, NdwVerkeerCard);
for (const alias of NDW_T_ALIASES) {
  // Same card under other names; each name needs its own class.
  if (!customElements.get(alias)) customElements.define(alias, class extends NdwVerkeerCard {});
}
if (!customElements.get("ndw-verkeer-card-editor")) customElements.define("ndw-verkeer-card-editor", NdwVerkeerCardEditor);
window.customCards = window.customCards || [];
window.customCards = window.customCards.filter((c) => c.type !== NDW_T_TYPE);
window.customCards.push({
  type: NDW_T_TYPE,
  name: "NDW Verkeer",
  description: "Live now, close to home and planned road works, closures and incidents from NDW, with feed status and an optional map.",
  preview: false,
  documentationURL: "https://github.com/DonTranQuiL/ha-ndw-verkeer",
});
console.info(`%c NDW-VERKEER-CARD %c ${NDW_T_VERSION} `, "background:#f59e0b;color:#000;font-weight:700", "background:#333;color:#fff");
})();
