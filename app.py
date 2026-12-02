"""TERRA — a light, open-source-only news, trends and tools app.

No globe, no map tiles, no JavaScript bundle: pages are plain Streamlit + CSS charts, and only the section you open
fetches data. Four themes (Light, Midmorning, Night, Dark). Every outbound request goes through terra/net.py and every
endpoint lives in sources.yaml. No keys, no accounts.
"""
import datetime as dt
import time
import zoneinfo

import streamlit as st

from terra import data_live, data_news, dns_report, geo, lookups, tools_local, tools_server, ui
from terra.ui import bars, card, columns, esc, ranges, render_obj, stack

st.set_page_config(page_title="TERRA · News & Tools", page_icon="🌍", layout="wide", initial_sidebar_state="collapsed")

# ------------------------------------------------------------------ theme (kept in the URL: ?theme=night)
if "theme" not in st.session_state:
    t0 = st.query_params.get("theme", "Light")
    st.session_state.theme = next((k for k in ui.THEMES if k.lower() == str(t0).lower()), "Light")
top_l, top_r = st.columns([3, 4])
with top_l:
    st.html('<div class="tl-brand">TERRA<span>.</span> <span style="font-size:14px;font-weight:600;color:var(--dim)">news · trends · tools</span></div>')
with top_r:
    st.radio("Theme", list(ui.THEMES), horizontal=True, key="theme", label_visibility="collapsed",
             format_func=lambda k: {"Light": "☀️ Light", "Midmorning": "🌤️ Midmorning", "Night": "🌙 Night", "Dark": "⚫ Dark"}[k])
st.query_params["theme"] = st.session_state.theme
st.markdown(ui.theme_css(st.session_state.theme), unsafe_allow_html=True)

SECTIONS = ["📰 News", "📈 Trends", "📍 Places", "🛰️ Network Lab", "🧰 Tools"]
section = st.radio("Section", SECTIONS, horizontal=True, key="nav", label_visibility="collapsed")


def ago(ts) -> str:
    if not ts:
        return ""
    s = max(0, int(time.time() - ts))
    return f"{max(1, s // 60)} min ago" if s < 3600 else f"{s // 3600} h ago" if s < 86400 else f"{s // 86400} d ago"


# ------------------------------------------------------------------ cached feeds (failures are never cached)
@st.cache_data(ttl=300, show_spinner=False)
def _headlines() -> dict:
    r = data_news.fetch_headlines()
    if not r.get("items"):
        raise RuntimeError("no headlines")
    return r


def headlines() -> dict:
    try:
        return _headlines()
    except Exception:  # noqa: BLE001
        return {"items": []}


# ================================================================== NEWS
def page_news():
    feed, wiki, tg = headlines(), data_news.fetch_wiki_news(), geo.get_tagger()
    items = feed.get("items", [])
    c1, c2, c3 = st.columns([3, 3, 1])
    q = c1.text_input("Filter", placeholder="Filter headlines: a word, a country, a topic…", label_visibility="collapsed")
    pubs = sorted({i["pub"] for i in items})
    chosen = c2.multiselect("Publishers", pubs, placeholder="All publishers", label_visibility="collapsed")
    if c3.button("↻ Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    if not items and not wiki:
        st.info("The news feeds are not answering right now. Press Refresh in a minute.")
        return
    view = [i for i in items if (not chosen or i["pub"] in chosen) and (not q or q.lower() in i["t"].lower())]
    left, right = st.columns([3, 2], gap="large")
    with left:
        rows = []
        for i in view[:60]:
            iso = tg.iso(i["t"])
            loc = f' · 📍 {esc(tg.name(iso))}' if iso else ""
            rows.append(f'<div class="tl-item"><span class="tl-chip">{esc(i["pub"])}</span><span class="tl-sub">{ago(i.get("ts"))}{loc}</span><br>'
                        f'<a href="{esc(i["url"])}" target="_blank" rel="noopener">{esc(i["t"])}</a></div>')
        st.html(card(f"Latest headlines · {len(view)}", "".join(rows) or '<div class="tl-sub">Nothing matches that filter.</div>'))
    with right:
        per = {}
        for i in items:
            per[i["pub"]] = per.get(i["pub"], 0) + 1
        st.html(card("Headlines per publisher", bars(sorted(per.items(), key=lambda kv: -kv[1])[:12])))
        cnt = {}
        for i in items + [dict(t=w["t"]) for w in wiki]:
            iso = tg.iso(i["t"])
            if iso:
                cnt[tg.name(iso)] = cnt.get(tg.name(iso), 0) + 1
        st.html(card("Where the news is", bars(sorted(cnt.items(), key=lambda kv: -kv[1])[:10]) +
                     '<div class="tl-sub" style="margin-top:6px">Countries named in current headlines (keyword match).</div>'))
        w = "".join(f'<div class="tl-item"><a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x["t"])}</a></div>' for x in wiki[:8])
        st.html(card("Wikipedia · In the news", w or '<div class="tl-sub">Unavailable right now.</div>'))
    st.caption(f"Updated {dt.datetime.now(dt.timezone.utc):%H:%M:%S} UTC · refreshes by itself every 5 minutes. Only titles and links are shown; "
               "articles belong to their publishers. Wikipedia text: CC BY-SA. TERRA does not verify reports.")


# ================================================================== TRENDS
def page_trends():
    left, right = st.columns(2, gap="large")
    with left:
        wt = lookups.wiki_trending()
        st.html(card("Wikipedia · most read yesterday (views)", bars([(t["t"], t["v"]) for t in wt[:15]],
                     links=[f'https://en.wikipedia.org/wiki/{t["t"].replace(" ", "_")}' for t in wt[:15]])))
        hn = lookups.hn_top()
        st.html(card("Hacker News · front page (points)", bars([(h["t"], h["points"]) for h in hn[:12]], links=[h["url"] for h in hn[:12]])))
    with right:
        qk = lookups.quakes()
        if qk:
            mags = [q["mag"] for q in qk if q.get("mag") is not None]
            classes = [("Under 3", sum(m < 3 for m in mags), "#3ddc97"), ("3–4", sum(3 <= m < 4 for m in mags), "#f2c55c"),
                       ("4–5", sum(4 <= m < 5 for m in mags), "#ff9b45"), ("5+", sum(m >= 5 for m in mags), "#ff5a45")]
            today = dt.datetime.now(dt.timezone.utc).date()
            days = [(today - dt.timedelta(days=k)) for k in range(6, -1, -1)]
            per_day = [(d.strftime("%a"), sum(dt.datetime.fromtimestamp(q["t"] / 1000, dt.timezone.utc).date() == d for q in qk)) for d in days]
            big = sorted(qk, key=lambda q: -(q["mag"] or 0))[:6]
            st.html(card("Earthquakes · last 7 days (USGS, M2.5+)", stack(classes) + '<div style="height:8px"></div>' + columns(per_day) +
                         '<div class="tl-sub" style="margin:10px 0 4px">Strongest</div>' +
                         "".join(f'<div class="tl-item"><b>M{q["mag"]:.1f}</b> <span class="tl-sub">{esc(q["place"])} · {ago(q["t"] / 1000)}</span></div>' for q in big)))
        else:
            st.html(card("Earthquakes", '<div class="tl-sub">USGS is not answering right now.</div>'))
    st.caption(f"Updated {dt.datetime.now(dt.timezone.utc):%H:%M:%S} UTC · refreshes by itself every 10 minutes. "
               "Open sources: Wikimedia pageviews (CC0), Hacker News via Algolia, USGS (public domain).")


# ================================================================== PLACES
def page_places():
    with st.form("places_form"):
        c1, c2, c3 = st.columns([4, 3, 2])
        q = c1.text_input("Search", placeholder="Nairobi, Kiambu County, Bavaria, Quebec, Andorra, Lombardy, Asturias…")
        grp = c2.selectbox("Type", list(geo.GROUPS))
        osm = c3.toggle("More (OpenStreetMap)", help="Also search OpenStreetMap — better for small counties, districts and regions.")
        go = st.form_submit_button("Search places")
    if go and q.strip():
        res = geo.search_places(q.strip()) + (geo.search_osm(q.strip()) if osm else [])
        st.session_state.pl_results = [r for r in res if geo.kind_ok(grp, r["code"], r["osm"])]
        st.session_state.pl_query = q.strip()
    res = st.session_state.get("pl_results")
    if res is None:
        st.info("Search any country, state, province, region, principality, county, district, city or town.")
        return
    if not res:
        st.warning("No places found. Try another spelling, a different type, or switch on OpenStreetMap.")
        return
    labels = [f'{r["name"]} — {r["kind"]}' + (f' · {r["region"]}' if r["region"] else "") for r in res]
    pick = st.selectbox(f"{len(res)} results", range(len(res)), format_func=lambda i: labels[i])
    p = res[pick]
    fc = geo.forecast(p["lat"], p["lon"])
    tz = p["tz"] or fc.get("timezone")
    try:
        now = dt.datetime.now(zoneinfo.ZoneInfo(tz)) if tz else None
    except Exception:  # noqa: BLE001
        now = None
    st.html(card("", f'<div style="font:800 22px sans-serif">{esc(p["name"])}</div><span class="tl-chip">{esc(p["kind"])}</span>'
                     f'<span class="tl-sub">{esc(p["region"])}</span>'))
    m = st.columns(4)
    m[0].metric("Local time", now.strftime("%H:%M") if now else "—", now.strftime("%a %d %b") if now else None)
    m[1].metric("Population", f'{p["pop"]:,}' if p.get("pop") else "—")
    m[2].metric("Elevation", f'{p["elev"]:,.0f} m' if p.get("elev") is not None else "—")
    m[3].metric("Time zone", tz or "—")
    cur, daily = fc.get("current"), fc.get("daily")
    left, right = st.columns([2, 3], gap="large")
    with left:
        if cur:
            ico, txt = geo.wmo(cur["weather_code"], cur.get("is_day", 1))
            st.html(card("Weather now", f'<div style="font:700 34px sans-serif">{ico} {round(cur["temperature_2m"])}°C</div>'
                         f'<div class="tl-sub">{txt} · feels {round(cur["apparent_temperature"])}° · humidity {cur["relative_humidity_2m"]}% · wind {round(cur["wind_speed_10m"])} km/h</div>'))
        st.html(card("Links", f'<a href="https://www.openstreetmap.org/?mlat={p["lat"]}&mlon={p["lon"]}#map=10/{p["lat"]}/{p["lon"]}" target="_blank" rel="noopener">OpenStreetMap</a>'
                     f' · <a href="https://en.wikipedia.org/w/index.php?search={esc(p["name"])}" target="_blank" rel="noopener">Wikipedia</a>'
                     f'<div class="tl-sub" style="margin-top:6px">{p["lat"]:.4f}, {p["lon"]:.4f}</div>'))
    with right:
        if daily:
            days = [dt.date.fromisoformat(d).strftime("%a") for d in daily["time"]]
            ic = [geo.wmo(c)[0] for c in daily["weather_code"]]
            st.html(card("7-day forecast · high / low °C", ranges([(d, lo, hi, i) for d, lo, hi, i in zip(days, daily["temperature_2m_min"], daily["temperature_2m_max"], ic)])))
            st.html(card("Rain (mm)", columns(list(zip(days, daily["precipitation_sum"])), height=60, fmt="{:.1f}")))
        else:
            st.html(card("Forecast", '<div class="tl-sub">Open-Meteo is not answering right now.</div>'))
    name = p["name"] or ""
    hits = [i for i in headlines().get("items", []) if name and name.lower() in i["t"].lower()][:6]
    body = "".join(f'<div class="tl-item"><span class="tl-chip">{esc(i["pub"])}</span><a href="{esc(i["url"])}" target="_blank" rel="noopener">{esc(i["t"])}</a></div>' for i in hits)
    st.html(card(f"In today's headlines · {name}", body or '<div class="tl-sub">No current headline mentions this place.</div>'))
    st.caption("Places: Open-Meteo geocoding (GeoNames, CC BY 4.0) and OpenStreetMap (ODbL). Weather: Open-Meteo.")


# ================================================================== NETWORK LAB
def page_lab():
    st.caption("Runs on the server (DNS, TLS and headers need sockets). Private and reserved addresses are refused. No queries are logged.")
    now = dt.datetime.now()
    calls = [t for t in st.session_state.get("tool_calls", []) if (now - t).total_seconds() < 3600]
    st.session_state.tool_calls = calls

    def throttled() -> bool:
        if len([t for t in calls if (now - t).total_seconds() < 60]) >= 10 or len(calls) >= 60:
            st.warning("Slow down a little — try again in a minute.")
            return True
        calls.append(now)
        return False

    tools = ["DNS report (intoDNS-style)", "DNS lookup (dig)", "WHOIS / RDAP", "TLS certificate", "HTTP headers & redirects",
             "Reverse DNS (PTR)", "Email DNS health", "Subdomains (CT logs)"]
    with st.form("netlab"):
        target = st.text_input("Domain or IP", placeholder="example.com")
        tool = st.radio("Tool", tools, horizontal=True)
        c1, c2 = st.columns(2)
        rtype = c1.selectbox("Record type (DNS lookup)", ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "CAA", "SRV", "PTR", "DS", "DNSKEY"])
        resolver = c2.selectbox("Resolver (DNS lookup)", [n for n, _ip in dns_report.RESOLVERS])
        go = st.form_submit_button("Look up")
    if not (go and target.strip()) or throttled():
        return
    t = target.strip()
    try:
        with st.spinner("Looking up…"):
            if tool.startswith("DNS report"):
                rep = dns_report.build_report(t)
                st.html(dns_report.render_html(rep))
                st.html(card("Clear the cache on public resolvers",
                             '<div class="tl-sub">Changed your DNS? Ask these resolvers to forget the old answer, then run the report again. '
                             f'Enter <b>{esc(rep["domain"])}</b> on each page.</div>'))
                a, b, c = st.columns(3)
                a.link_button("OpenDNS cache check", "https://cachecheck.opendns.com/", use_container_width=True)
                b.link_button("Google Public DNS flush", "https://dns.google/cache", use_container_width=True)
                c.link_button("Cloudflare 1.1.1.1 purge", "https://one.one.one.one/purge-cache/", use_container_width=True)
                return
            if tool.startswith("DNS lookup"):
                out = dns_report.dig(t, rtype, resolver)
            elif tool.startswith("WHOIS"):
                out = lookups.rdap(t)
            elif tool == "TLS certificate":
                out = tools_server.tls_certificate(t)
            elif tool.startswith("HTTP headers"):
                out = tools_server.headers_probe(t if "://" in t else "https://" + t)
            elif tool.startswith("Reverse DNS"):
                out = tools_server.reverse_dns(t)
            elif tool.startswith("Email DNS"):
                out = tools_server.email_dns_health(t)
            else:
                out = tools_server.subdomains_crtsh(t)
        st.html(card(tool, render_obj(out)))
    except (dns_report.ReportError, tools_server.SSRFError) as e:
        st.error(str(e))
    except ModuleNotFoundError:
        st.error("The DNS tools need the dnspython package: add `dnspython` to requirements.txt and reinstall.")
    except Exception as e:  # noqa: BLE001
        st.error(f"The lookup failed: {type(e).__name__}. The target may be unreachable.")


# ================================================================== TOOLS
ZONES = ["UTC", "Africa/Nairobi", "Africa/Lagos", "Africa/Johannesburg", "Africa/Cairo", "Europe/London", "Europe/Paris", "Europe/Moscow",
         "Asia/Dubai", "Asia/Kolkata", "Asia/Singapore", "Asia/Shanghai", "Asia/Tokyo", "Australia/Sydney", "Pacific/Auckland",
         "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles", "America/Sao_Paulo", "America/Mexico_City"]
MAJOR = ["USD", "EUR", "GBP", "KES", "ZAR", "NGN", "INR", "JPY", "CNY", "AED"]


def page_tools():
    tool = st.radio("Tool", ["💱 Currency", "🕒 World clock", "🧮 Subnet calculator", "🔤 Encode & hash", "⏱️ Timestamps", "🔑 Passwords & UUID", "{ } JSON"],
                    horizontal=True, key="tool", label_visibility="collapsed")
    if tool.endswith("Currency"):
        fx = data_live.fetch_fx()
        rates = fx.get("rates") or {}
        if not rates:
            st.info("The exchange-rate service is not answering right now.")
            return
        codes = sorted(rates)
        c = st.columns([2, 2, 2])
        amt = c[0].number_input("Amount", value=100.0, min_value=0.0)
        a = c[1].selectbox("From", codes, index=codes.index("USD") if "USD" in codes else 0)
        b = c[2].selectbox("To", codes, index=codes.index("KES") if "KES" in codes else 0)
        val = amt / rates[a] * rates[b]
        st.html(card("", f'<div style="font:800 30px sans-serif">{amt:,.2f} {esc(a)} = {val:,.2f} {esc(b)}</div>'
                         f'<div class="tl-sub">1 {esc(a)} = {rates[b] / rates[a]:,.4f} {esc(b)} · rates {esc(str(fx.get("date") or ""))[:16]}</div>'))
        st.html(card(f"{amt:,.0f} {a} in other currencies", bars([(k, amt / rates[a] * rates[k]) for k in MAJOR if k in rates and k != a], fmt="{:,.2f}")))
        st.caption("Rates: open.er-api.com (daily). Indicative only, not for trading.")
    elif tool.endswith("World clock"):
        sel = st.multiselect("Cities / zones", ZONES, default=["Africa/Nairobi", "UTC", "Europe/London", "America/New_York", "Asia/Tokyo"])
        utc = dt.datetime.now(dt.timezone.utc)
        cells = []
        for z in sel:
            loc = utc.astimezone(zoneinfo.ZoneInfo(z))
            off = loc.utcoffset().total_seconds() / 3600
            strip = "".join(f'<i class="{"w" if 9 <= int((utc.hour + k + off) % 24) < 17 else ""}{" n" if k == 0 else ""}"></i>' for k in range(24))
            cells.append(f'<div class="tl-item"><b>{esc(z.split("/")[-1].replace("_", " "))}</b> <span class="tl-sub">{loc:%a %d %b} · UTC{off:+g}</span>'
                         f'<div style="font:700 26px sans-serif">{loc:%H:%M}</div><div class="tl-hrs">{strip}</div></div>')
        st.html(card("Now (the strip shows the next 24 hours; coloured = 09:00–17:00 local)", "".join(cells) or '<div class="tl-sub">Pick a zone.</div>'))
    elif tool.endswith("Subnet calculator"):
        s = st.text_input("CIDR or IP/mask", "192.168.1.0/24")
        try:
            st.html(card("Result", render_obj(tools_local.subnet(s))))
        except ValueError:
            st.warning("Enter something like 10.0.0.0/22 or 2001:db8::/48.")
    elif tool.endswith("Encode & hash"):
        s = st.text_area("Text", height=110)
        mode = st.radio("Mode", ["Base64 encode", "Base64 decode", "URL encode", "URL decode", "Hashes"], horizontal=True)
        if s:
            try:
                if mode == "Hashes":
                    st.html(card("Hashes", render_obj(tools_local.hashes(s))))
                else:
                    fn = tools_local.b64 if mode.startswith("Base64") else tools_local.urlcodec
                    st.code(fn(s, mode.endswith("decode")), language=None)
            except Exception:  # noqa: BLE001
                st.warning("That input cannot be converted with this mode.")
    elif tool.endswith("Timestamps"):
        s = st.text_input("Unix time (s or ms) or a date like 2026-11-20 14:30", str(int(time.time())))
        try:
            out = tools_local.ts_to_date(s) if s.strip().replace(".", "", 1).lstrip("-").isdigit() else tools_local.date_to_ts(s)
            st.html(card("Result", render_obj(out)))
        except Exception:  # noqa: BLE001
            st.warning("Could not read that value.")
    elif tool.endswith("UUID"):
        c = st.columns(3)
        n = c[0].slider("Length", 8, 64, 20)
        sym = c[1].toggle("Symbols", True)
        if c[2].button("Generate new"):
            st.session_state.pw = tools_local.password(n, sym)
        st.code(st.session_state.get("pw") or tools_local.password(n, sym), language=None)
        st.code(tools_local.new_uuid(), language=None)
        st.caption("Generated on the server with the secrets module; nothing is stored.")
    else:
        s = st.text_area("JSON", height=180, placeholder='{"a":1,"b":[2,3]}')
        if s.strip():
            try:
                st.code(tools_local.pretty_json(s), language="json")
            except ValueError as e:
                st.warning(f"Invalid JSON: {e}")



def live(fn, every):
    """Re-run just this section on a timer (Streamlit fragment) so headlines and trends refresh without a page reload."""
    frag = getattr(st, "fragment", None)
    return frag(run_every=every)(fn) if frag else fn


page_news = live(page_news, "5m")
page_trends = live(page_trends, "10m")

{"📰 News": page_news, "📈 Trends": page_trends, "📍 Places": page_places, "🛰️ Network Lab": page_lab, "🧰 Tools": page_tools}[section]()
st.caption("Open sources only · no accounts, no keys, no tracking · Wikipedia · Open-Meteo · OpenStreetMap · USGS · RDAP · publisher RSS (titles + links)")
