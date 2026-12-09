/**
 * NDW Verkeer Lovelace card.
 * Custom element: ndw_verkeer-card
 * Point `entity` at the main NDW Verkeer sensor (attributes.items / incidents).
 *
 * Config (all optional except entity):
 *   title: card title
 *   sort: distance | start_asc | start_desc | end_asc | end_desc
 *   default_date: YYYY-MM-DD (pre-select a day; empty = all dates)
 *   date_mode: active | starting (active = start<=day<=end; starting = starts that day)
 *   show_incidents: true | false (live incidents block, default true)
 *   max_items: number of rows to show (default 80)
 * The card follows the Home Assistant language (Dutch or English).
 */
const NDW_STRINGS = {
  nl: {
    title: "Verkeershinder in de buurt",
    entity_missing: "Entiteit niet gevonden",
    reports: "meldingen",
    total: "totaal",
    active: "nu actief",
    near: "dichtbij",
    shown: "getoond",
    incidents: "Live incidenten",
    no_incidents: "Geen live incidenten in de buurt.",
    all: "Alles",
    works: "Werkzaamheden",
    detour: "Omleiding",
    closure: "Afsluiting",
    event: "Evenement",
    accident: "Ongeval",
    obstruction: "Obstakel",
    congestion: "File",
    speed: "Snelheid",
    other: "Overig",
    all_dates: "Alle data",
    today: "Vandaag",
    week: "7 dagen",
    date: "Datum",
    search: "Zoek in beschrijving, weg of plaats...",
    empty: "Geen meldingen voor dit filter.",
    unknown_location: "Onbekende locatie",
    now: "Nu",
    sort_distance: "Afstand",
    sort_start: "Start",
    sort_end: "Einde",
    from_home: "van huis",
    nationwide: "landelijk (zoektermen)",
    radius: "straal",
  },
  en: {
    title: "Traffic disruption nearby",
    entity_missing: "Entity not found",
    reports: "situations",
    total: "total",
    active: "active now",
    near: "nearby",
    shown: "shown",
    incidents: "Live incidents",
    no_incidents: "No live incidents nearby.",
    all: "All",
    works: "Works",
    detour: "Detour",
    closure: "Closure",
    event: "Event",
    accident: "Accident",
    obstruction: "Obstruction",
    congestion: "Congestion",
    speed: "Speed",
    other: "Other",
    all_dates: "All dates",
    today: "Today",
    week: "7 days",
    date: "Date",
    search: "Search description, road or place...",
    empty: "No situations for this filter.",
    unknown_location: "Unknown location",
    now: "Now",
    sort_distance: "Distance",
    sort_start: "Start",
    sort_end: "End",
    from_home: "from home",
    nationwide: "nationwide (search terms)",
    radius: "radius",
  },
};

const NDW_ICONS = {
  works: "🚧",
  detour: "🔄",
  closure: "⛔",
  event: "🎉",
  accident: "💥",
  obstruction: "🚗",
  congestion: "🐌",
  speed: "🐢",
  other: "⚠️",
};

/** Category for 1.0.x items that have no `category` field yet. */
function ndwCategoryFromType(type) {
  const key = String(type || "").toLowerCase();
  if (key.includes("maintenance") || key.includes("construction")) return "works";
  if (key.includes("rerout")) return "detour";
  if (key.includes("roadorcarriageway") || key.includes("lane") || key.includes("closure"))
    return "closure";
  if (key.includes("event")) return "event";
  if (key.includes("accident")) return "accident";
  if (key.includes("obstruction")) return "obstruction";
  if (key.includes("abnormaltraffic")) return "congestion";
  if (key.includes("speed")) return "speed";
  return "other";
}

class NdwVerkeerCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._expanded = new Set();
    this._filter = "all";
    this._sort = "";
    this._date = "";
    this._dateMode = "active";
    this._datePreset = "all";
    this._search = "";
    this._fingerprint = "";
    this._onClick = this._onClick.bind(this);
    this._onChange = this._onChange.bind(this);
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Please define an entity (NDW Verkeer main sensor).");
    }
    this.config = config;
    if (config.sort) this._sort = String(config.sort);
    if (config.default_date) {
      this._date = String(config.default_date);
      this._datePreset = "pick";
    }
    if (config.date_mode) this._dateMode = String(config.date_mode);
  }

  static getStubConfig(hass) {
    const entity = Object.keys((hass && hass.states) || {}).find(
      (id) => id.startsWith("sensor.ndw_verkeer") && hass.states[id].attributes.items
    );
    return { entity: entity || "sensor.ndw_verkeer" };
  }

  set hass(hass) {
    this._hass = hass;
    const stateObj = hass.states[this.config.entity];
    if (!stateObj) {
      this.shadowRoot.innerHTML = `<ha-card style="padding:16px;color:var(--error-color);">${this._t(
        "entity_missing"
      )}: ${this._esc(this.config.entity)}</ha-card>`;
      this._fingerprint = "";
      return;
    }
    const fingerprint = JSON.stringify([
      stateObj.last_updated,
      this._filter,
      this._sort,
      this._date,
      this._dateMode,
      this._datePreset,
      this._search,
      [...this._expanded],
      hass.language,
      new Date().getMinutes(),
    ]);
    if (fingerprint === this._fingerprint) return;
    this._fingerprint = fingerprint;
    this._render(stateObj, stateObj.attributes || {});
  }

  getCardSize() {
    return 6;
  }

  _lang() {
    const lang = String((this._hass && this._hass.language) || "nl").slice(0, 2);
    return NDW_STRINGS[lang] ? lang : "en";
  }

  _t(key) {
    return NDW_STRINGS[this._lang()][key] || NDW_STRINGS.en[key] || key;
  }

  _esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /** Prefer the ISO fields (1.1+); fall back to "DD-MM-YYYY HH:MM". */
  _date_of(item, field) {
    const iso = item[`${field}_iso`];
    if (iso) {
      const d = new Date(iso);
      if (!Number.isNaN(d.getTime())) return d;
    }
    const s = String(item[field] || "").trim();
    const m = s.match(/^(\d{2})-(\d{2})-(\d{4})(?:\s+(\d{2}):(\d{2}))?/);
    if (m) return new Date(+m[3], +m[2] - 1, +m[1], +(m[4] || 0), +(m[5] || 0));
    const d = s ? new Date(s) : null;
    return d && !Number.isNaN(d.getTime()) ? d : null;
  }

  _fmt(date) {
    if (!date) return "";
    const locale = this._lang() === "nl" ? "nl-NL" : "en-GB";
    const opts = { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" };
    if (date.getFullYear() !== new Date().getFullYear()) opts.year = "numeric";
    return date.toLocaleString(locale, opts);
  }

  _dayKey(d) {
    return d
      ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
          d.getDate()
        ).padStart(2, "0")}`
      : "";
  }

  _overlaps(item, from, to) {
    const s = this._date_of(item, "start") || from;
    const e = this._date_of(item, "end") || to;
    return s <= to && e >= from;
  }

  _category(item) {
    return item.category || ndwCategoryFromType(item.type);
  }

  _isActive(item, now) {
    if (typeof item.active === "boolean") return item.active;
    const s = this._date_of(item, "start");
    const e = this._date_of(item, "end");
    return (!s || s <= now) && (!e || e >= now);
  }

  _filtered(items) {
    let out = items;
    if (this._filter !== "all") {
      out = out.filter((item) => this._category(item) === this._filter);
    }
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    if (this._datePreset === "today") {
      const end = new Date(today);
      end.setHours(23, 59, 59);
      out = out.filter((item) => this._overlaps(item, today, end));
    } else if (this._datePreset === "7d") {
      const end = new Date(today);
      end.setDate(end.getDate() + 6);
      end.setHours(23, 59, 59);
      out = out.filter((item) => this._overlaps(item, today, end));
    } else if (this._datePreset === "pick" && this._date) {
      const day = new Date(`${this._date}T00:00:00`);
      const end = new Date(day);
      end.setHours(23, 59, 59);
      out = out.filter((item) =>
        this._dateMode === "starting"
          ? this._dayKey(this._date_of(item, "start")) === this._date
          : this._overlaps(item, day, end)
      );
    }
    const q = this._search.trim().toLowerCase();
    if (q) {
      out = out.filter((item) =>
        [item.description, item.location, item.road, item.municipality, item.impact]
          .filter(Boolean)
          .join(" ")
          .toLowerCase()
          .includes(q)
      );
    }
    const sort = this._sort || (items.some((i) => i.distance_km != null) ? "distance" : "start_asc");
    if (sort === "distance") {
      return [...out].sort(
        (a, b) => (a.distance_km ?? 1e9) - (b.distance_km ?? 1e9)
      );
    }
    const field = sort.startsWith("end") ? "end" : "start";
    const dir = sort.endsWith("_desc") ? -1 : 1;
    return [...out].sort((a, b) => {
      const ta = (this._date_of(a, field) || new Date(0)).getTime();
      const tb = (this._date_of(b, field) || new Date(0)).getTime();
      return (ta - tb) * dir;
    });
  }

  _rerender() {
    this._fingerprint = "";
    if (this._hass) this.hass = this._hass;
  }

  _onClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target) return;
    const action = target.getAttribute("data-action");
    if (action === "filter") {
      this._filter = target.getAttribute("data-filter") || "all";
    } else if (action === "date-preset") {
      this._datePreset = target.getAttribute("data-preset") || "all";
      if (this._datePreset !== "pick") this._date = "";
    } else if (action === "toggle") {
      const id = target.getAttribute("data-id") || "";
      if (this._expanded.has(id)) this._expanded.delete(id);
      else this._expanded.add(id);
    } else {
      return;
    }
    this._rerender();
  }

  _onChange(event) {
    const target = event.target;
    if (!target || !target.name) return;
    if (target.name === "ndw-date") {
      this._date = target.value || "";
      this._datePreset = this._date ? "pick" : "all";
    } else if (target.name === "ndw-search") {
      this._search = target.value || "";
    } else if (target.name === "ndw-sort") {
      this._sort = target.value || "";
    } else {
      return;
    }
    this._rerender();
  }

  _distance(item) {
    if (item.distance_km == null) return "";
    const km = Number(item.distance_km);
    const text = km < 1 ? `${Math.round(km * 1000)} m` : `${km.toFixed(1).replace(".", this._lang() === "nl" ? "," : ".")} km`;
    return `<span class="dist ${item.near ? "near" : ""}">📍 ${this._esc(text)}</span>`;
  }

  _row(item, index, now) {
    const id = String(item.id || index);
    const open = this._expanded.has(id);
    const desc = String(item.description || "");
    const shortDesc = !open && desc.length > 180 ? `${desc.slice(0, 179)}…` : desc;
    const cat = this._category(item);
    const active = this._isActive(item, now);
    const start = this._date_of(item, "start");
    const end = this._date_of(item, "end");
    const when = [this._fmt(start), this._fmt(end)].filter(Boolean).join(" → ");
    const title =
      (item.location || "").trim() ||
      (item.municipality || "").trim() ||
      this._t("unknown_location");
    const sub = [item.road && !title.includes(item.road) ? item.road : "", item.municipality && !title.includes(item.municipality) ? item.municipality : ""]
      .filter(Boolean)
      .join(" · ");
    const next =
      open && item.next_start
        ? `<p class="muted">${this._t("sort_start")}: ${this._esc(this._fmt(new Date(item.next_start)))}</p>`
        : "";
    return `<article class="row ${open ? "open" : ""} ${item.near ? "is-near" : ""}" data-action="toggle" data-id="${this._esc(id)}">
      <div class="row-top">
        <span class="pills">
          <span class="pill cat-${cat}">${NDW_ICONS[cat] || "⚠️"} ${this._esc(this._t(cat))}</span>
          ${active ? `<span class="pill live">${this._t("now")}</span>` : ""}
          ${this._distance(item)}
        </span>
        <span class="when">${this._esc(when)}</span>
      </div>
      <h3 class="loc">${this._esc(title)}</h3>
      ${sub ? `<span class="sub">${this._esc(sub)}</span>` : ""}
      ${item.impact ? `<p class="impact">${this._esc(item.impact)}</p>` : ""}
      ${shortDesc ? `<p>${this._esc(shortDesc)}</p>` : ""}
      ${open && item.authority ? `<p class="muted">${this._esc(item.authority)}</p>` : ""}
      ${next}
    </article>`;
  }

  _render(stateObj, attrs) {
    const now = new Date();
    const all = Array.isArray(attrs.items) ? attrs.items : Array.isArray(attrs.history) ? attrs.history : [];
    const items = this._filtered(all);
    const max = Number(this.config.max_items) || 80;
    const incidents = Array.isArray(attrs.incidents) ? attrs.incidents : [];
    const showIncidents = this.config.show_incidents !== false && "incidents" in attrs;
    const activeCount = all.filter((i) => this._isActive(i, now)).length;
    const nearCount = all.filter((i) => i.near).length;
    const radius = Number(attrs.radius_km || 0);
    const scope = radius
      ? `${radius} km ${this._t("radius")}`
      : this._t("nationwide");

    const cats = ["all", ...new Set(all.map((i) => this._category(i)))];
    const filterHtml = cats
      .map(
        (c) =>
          `<button type="button" class="chip ${this._filter === c ? "active" : ""}" data-action="filter" data-filter="${c}">${
            c === "all" ? "" : `${NDW_ICONS[c] || ""} `
          }${this._esc(this._t(c))}</button>`
      )
      .join("");
    const presets = [
      ["all", this._t("all_dates")],
      ["today", this._t("today")],
      ["7d", this._t("week")],
    ]
      .map(
        ([v, label]) =>
          `<button type="button" class="chip ${this._datePreset === v ? "active" : ""}" data-action="date-preset" data-preset="${v}">${label}</button>`
      )
      .join("");
    const sortValue = this._sort || (all.some((i) => i.distance_km != null) ? "distance" : "start_asc");
    const sortHtml = [
      ["distance", this._t("sort_distance")],
      ["start_asc", `${this._t("sort_start")} ↑`],
      ["start_desc", `${this._t("sort_start")} ↓`],
      ["end_asc", `${this._t("sort_end")} ↑`],
    ]
      .map(([v, label]) => `<option value="${v}" ${sortValue === v ? "selected" : ""}>${label}</option>`)
      .join("");

    const incidentHtml = showIncidents
      ? `<section class="incidents">
          <h4>🚨 ${this._t("incidents")} <span class="muted">(${incidents.length})</span></h4>
          ${
            incidents.length
              ? incidents
                  .slice(0, 10)
                  .map(
                    (i) => `<div class="incident">
                      <span class="pill cat-${this._category(i)}">${NDW_ICONS[this._category(i)] || "⚠️"} ${this._esc(this._t(this._category(i)))}</span>
                      <b>${this._esc(i.location || this._t("unknown_location"))}</b>
                      ${this._distance(i)}
                      ${i.impact ? `<span class="muted">${this._esc(i.impact)}</span>` : ""}
                    </div>`
                  )
                  .join("")
              : `<p class="muted">${this._t("no_incidents")}</p>`
          }
        </section>`
      : "";

    this.shadowRoot.innerHTML = `
      <ha-card>
        <style>
          :host { display: block; }
          ha-card { padding: 12px 14px 14px; color: var(--primary-text-color); }
          .header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 10px; }
          .header h2 { margin: 0; font-size: 1.05rem; font-weight: 600; }
          .muted { color: var(--secondary-text-color); font-size: .8rem; }
          .stats { display: flex; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
          .stat { background: color-mix(in srgb, var(--accent-color, #03a9f4) 12%, transparent); border: 1px solid var(--divider-color); border-radius: 10px; padding: 6px 10px; min-width: 64px; }
          .stat b { display: block; font-size: 1.1rem; }
          .stat span { color: var(--secondary-text-color); font-size: .72rem; }
          .stat.warn { background: color-mix(in srgb, var(--error-color, #db4437) 14%, transparent); }
          .incidents { border: 1px solid var(--divider-color); border-radius: 12px; padding: 8px 10px; margin-bottom: 10px; }
          .incidents h4 { margin: 0 0 6px; font-size: .9rem; }
          .incident { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: .85rem; padding: 3px 0; }
          .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; align-items: center; }
          .chip { border: 1px solid var(--divider-color); background: transparent; color: var(--primary-text-color); border-radius: 999px; padding: 4px 10px; font: inherit; font-size: .8rem; cursor: pointer; }
          .chip.active { background: var(--accent-color, #03a9f4); border-color: transparent; color: var(--text-primary-color, #fff); }
          .chip input, select { font: inherit; font-size: .8rem; border: none; background: transparent; color: inherit; }
          .search { width: 100%; box-sizing: border-box; margin: 0 0 10px; font: inherit; font-size: .85rem; padding: 8px 10px; border-radius: 10px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
          .list { display: flex; flex-direction: column; gap: 8px; }
          .row { border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px 12px; cursor: pointer; }
          .row.is-near { border-left: 4px solid var(--error-color, #db4437); }
          .row-top { display: flex; justify-content: space-between; gap: 8px; align-items: center; margin-bottom: 4px; flex-wrap: wrap; }
          .pills { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
          .pill { font-size: .72rem; padding: 2px 8px; border-radius: 999px; background: color-mix(in srgb, var(--warning-color, #f5a623) 22%, transparent); }
          .pill.live { background: color-mix(in srgb, var(--error-color, #db4437) 22%, transparent); font-weight: 600; }
          .pill.cat-accident, .pill.cat-obstruction { background: color-mix(in srgb, var(--error-color, #db4437) 22%, transparent); }
          .dist { font-size: .75rem; color: var(--secondary-text-color); }
          .dist.near { color: var(--error-color, #db4437); font-weight: 600; }
          .when { color: var(--secondary-text-color); font-size: .78rem; }
          .loc { margin: 2px 0; font-size: 1rem; font-weight: 600; line-height: 1.25; }
          .sub { display: block; color: var(--secondary-text-color); font-size: .78rem; margin-bottom: 4px; }
          .impact { font-weight: 500; }
          .row p { margin: 2px 0 0; font-size: .88rem; line-height: 1.35; }
          .empty { color: var(--secondary-text-color); padding: 8px 0; }
        </style>
        <div class="header">
          <h2>${this._esc(this.config.title || this._t("title"))}</h2>
          <span class="muted">${this._esc(scope)}</span>
        </div>
        <div class="stats">
          <div class="stat"><b>${all.length}</b><span>${this._t("total")}</span></div>
          <div class="stat"><b>${activeCount}</b><span>${this._t("active")}</span></div>
          <div class="stat ${nearCount ? "warn" : ""}"><b>${nearCount}</b><span>${this._t("near")}</span></div>
          <div class="stat"><b>${Math.min(items.length, max)}</b><span>${this._t("shown")}</span></div>
        </div>
        ${incidentHtml}
        <div class="chips">${filterHtml}</div>
        <div class="chips">${presets}
          <label class="chip ${this._datePreset === "pick" ? "active" : ""}">${this._t("date")}
            <input type="date" name="ndw-date" value="${this._esc(this._date)}" />
          </label>
          <label class="chip">⇅ <select name="ndw-sort">${sortHtml}</select></label>
        </div>
        <input class="search" type="search" name="ndw-search" placeholder="${this._esc(this._t("search"))}" value="${this._esc(this._search)}" />
        <div class="list">
          ${items.slice(0, max).map((item, i) => this._row(item, i, now)).join("") || `<p class="empty">${this._t("empty")}</p>`}
        </div>
      </ha-card>`;
    const card = this.shadowRoot.querySelector("ha-card");
    card.addEventListener("click", this._onClick);
    card.addEventListener("change", this._onChange);
  }
}

if (!customElements.get("ndw_verkeer-card")) {
  customElements.define("ndw_verkeer-card", NdwVerkeerCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "ndw_verkeer-card")) {
  window.customCards.push({
    type: "ndw_verkeer-card",
    name: "NDW Verkeer Card",
    description: "Road works, closures and live incidents around your home from NDW Verkeer.",
    preview: false,
  });
}
