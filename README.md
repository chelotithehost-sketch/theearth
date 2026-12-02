# TERRA — light news, trends & tools (open sources only)

A small Streamlit app. No globe, no map tiles, no JavaScript bundle: pages are plain Streamlit + CSS charts, and only the
section you open fetches data.

**Sections**
- 📰 **News** — headlines from open RSS channels (BBC, Al Jazeera, DW, France 24, NPR, CNA, Africanews, teleSUR, Guardian, ABC AU,
  Euronews, The Hindu, SCMP) plus Wikipedia *In the news*. Filter by word or publisher; charts show headlines per publisher and
  which countries the news is about. Titles and links only.
- 📈 **Trends** — Wikipedia most-read, Hacker News front page, earthquakes (USGS) with magnitude and daily charts.
- 📍 **Places** — search countries, states, provinces, regions, principalities, counties, districts, cities (Open-Meteo geocoding /
  GeoNames; optional OpenStreetMap Nominatim). Shows local time, weather now, 7-day temperature and rain charts, and today's
  headlines that mention the place.
- 🛰️ **Network Lab** — intoDNS-style DNS report (with links to flush OpenDNS / Google / Cloudflare caches), DNS lookup (dig) through
  public resolvers, WHOIS/RDAP, TLS certificate, HTTP headers, reverse DNS, email DNS health, subdomains from CT logs.
- 🧰 **Tools** — currency converter, world clock with working-hours strip, subnet calculator, Base64/URL/hash, timestamps,
  passwords & UUID, JSON formatter.

**Themes:** Light, Midmorning, Night, Dark (top right; remembered in the URL, e.g. `?theme=night`). Charts are CSS, so they follow the theme.

**Run:** `pip install -r requirements.txt` then `streamlit run app.py`. The DNS tools need outbound port 53 (UDP + TCP).

**Rules:** every outbound request goes through `terra/net.py`; every endpoint lives in `sources.yaml`; no keys, no accounts, no tracking.
`bash scripts/check_chokepoints.sh` and `python scripts/validate_data.py` check these. (`TERRA_MASTER_SPEC.md` describes the old globe version.)
