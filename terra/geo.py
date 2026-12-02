"""Places (countries, states, provinces, counties, cities…), weather and country tagging of headlines.
Open data only: Open-Meteo geocoding (GeoNames), OpenStreetMap Nominatim, Open-Meteo forecast."""
from __future__ import annotations

import re

import streamlit as st

from . import data_live, net

KINDS = {
    "PCLI": "Country", "PCLD": "Dependency", "PCLS": "Semi-independent state", "PCLF": "Freely associated state", "PCL": "Political entity",
    "ADM1": "State / province / region", "ADM1H": "Former state / province", "RGN": "Region",
    "ADM2": "County / district", "ADM2H": "Former county", "ADM3": "Municipality / sub-district", "ADM4": "Commune / ward",
    "ADM5": "Sub-ward", "ADMD": "Administrative division", "PPLC": "Capital city", "PPLA": "Regional capital",
    "PPLA2": "County seat", "PPLA3": "Municipal seat", "PPLA4": "Local seat", "PPLG": "Seat of government",
    "PPL": "City / town / village", "PPLX": "Neighbourhood", "PPLL": "Locality", "PPLS": "Settlements", "PRSH": "Parish",
    "ISL": "Island", "ISLS": "Islands", "MT": "Mountain", "LK": "Lake", "AIRP": "Airport", "PRK": "Park",
}
GROUPS = {
    "Everything": None,
    "Countries": ("PCL",),
    "States, provinces & regions": ("ADM1", "RGN"),
    "Counties & districts": ("ADM2", "ADM3", "ADM4", "ADM5", "ADMD", "PRSH"),
    "Cities, towns & villages": ("PPL",),
}
_OSM_GROUP = {
    "Countries": {"country"}, "States, provinces & regions": {"state", "province", "region", "state_district"},
    "Counties & districts": {"county", "district", "municipality", "city_district", "borough", "parish"},
    "Cities, towns & villages": {"city", "town", "village", "hamlet", "suburb", "neighbourhood"},
}


def kind_ok(group: str, code: str | None, osm: str | None = None) -> bool:
    pref = GROUPS.get(group)
    if pref is None:
        return True
    if code:
        return code.startswith(pref)
    return (osm or "") in _OSM_GROUP.get(group, set())


def _search_places(q: str) -> list[dict]:
    data = net.get_json("geocode", query=dict(name=q, count=30, language="en", format="json"), cache_key="g:" + q.lower())
    out = []
    for r in (data or {}).get("results", []):
        code = r.get("feature_code") or ""
        chain = []
        for k in ("admin3", "admin2", "admin1", "country"):
            v = r.get(k)
            if v and v != r.get("name") and v not in chain:
                chain.append(v)
        out.append(dict(src="geonames", name=r.get("name"), code=code, kind=KINDS.get(code, code or "Place"), osm=None,
                        region=" · ".join(chain), cc=r.get("country_code"), lat=r.get("latitude"), lon=r.get("longitude"),
                        pop=r.get("population"), tz=r.get("timezone"), elev=r.get("elevation")))
    if not out:
        raise RuntimeError("no places")
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def _places_cached(q: str) -> list[dict]:
    return _search_places(q)


def search_places(q: str) -> list[dict]:
    try:
        return _places_cached(q)
    except Exception:  # noqa: BLE001 — empty results are never cached
        return []


def _search_osm(q: str) -> list[dict]:
    data = net.get_json("nominatim_search", query={"q": q, "format": "jsonv2", "addressdetails": 1, "limit": 10, "accept-language": "en"},
                        cache_key="o:" + q.lower())
    out = []
    for r in data or []:
        typ = r.get("addresstype") or r.get("type") or "place"
        parts = [x.strip() for x in str(r.get("display_name", "")).split(",")]
        out.append(dict(src="osm", name=r.get("name") or parts[0], code=None, osm=typ, kind=typ.replace("_", " ").title(),
                        region=" · ".join(parts[1:4]), cc=((r.get("address") or {}).get("country_code") or "").upper(),
                        lat=float(r["lat"]), lon=float(r["lon"]), pop=None, tz=None, elev=None))
    if not out:
        raise RuntimeError("no osm places")
    return out


@st.cache_data(ttl=86400, show_spinner=False)
def _osm_cached(q: str) -> list[dict]:
    return _search_osm(q)


def search_osm(q: str) -> list[dict]:
    try:
        return _osm_cached(q)
    except Exception:  # noqa: BLE001
        return []


def wmo(code, day=1):
    c = int(code or 0)
    if c == 0:
        return ("☀️" if day else "🌙"), "Clear"
    if c <= 2:
        return ("⛅" if day else "☁️"), "Partly cloudy"
    if c == 3:
        return "☁️", "Overcast"
    if c <= 48:
        return "🌫️", "Fog"
    if c <= 57:
        return "🌦️", "Drizzle"
    if c <= 67:
        return "🌧️", "Rain"
    if c <= 77:
        return "🌨️", "Snow"
    if c <= 82:
        return "🌧️", "Showers"
    if c <= 86:
        return "🌨️", "Snow showers"
    return "⛈️", "Thunderstorm"


def _forecast(lat: float, lon: float) -> dict:
    d = net.get_json("openmeteo", query=dict(
        latitude=round(lat, 3), longitude=round(lon, 3), timezone="auto", forecast_days=7,
        current="temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day,precipitation",
        daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"), cache_key=f"f:{lat:.2f},{lon:.2f}")
    if not d or "current" not in d:
        raise RuntimeError("no forecast")
    return d


@st.cache_data(ttl=900, show_spinner=False)
def _forecast_cached(lat: float, lon: float) -> dict:
    return _forecast(lat, lon)


def forecast(lat: float, lon: float) -> dict:
    try:
        return _forecast_cached(lat, lon)
    except Exception:  # noqa: BLE001
        return {}


# ---------------------------------------------------------------- tagging headlines with countries
ALIAS = {
    "USA": ["U.S.", "US", "United States", "America", "American", "Americans", "White House", "Pentagon"],
    "GBR": ["UK", "U.K.", "Britain", "British", "England", "Scotland", "Wales", "London", "Downing Street"],
    "RUS": ["Russian", "Russians", "Kremlin", "Moscow"], "UKR": ["Ukrainian", "Ukrainians", "Kyiv", "Kiev"],
    "CHN": ["Chinese", "Beijing", "Hong Kong"], "ISR": ["Israeli", "Israelis", "Tel Aviv", "Jerusalem"],
    "PSE": ["Gaza", "Palestinian", "Palestinians", "West Bank", "Hamas"], "IRN": ["Iranian", "Iranians", "Tehran"],
    "FRA": ["French", "Paris", "Macron"], "DEU": ["German", "Germans", "Berlin"], "ITA": ["Italian", "Italians"],
    "ESP": ["Spanish", "Madrid"], "JPN": ["Japanese", "Tokyo"], "IND": ["Indian", "Indians", "Delhi", "New Delhi", "Mumbai"],
    "PAK": ["Pakistani", "Islamabad"], "AUS": ["Australian", "Australians", "Sydney", "Melbourne"],
    "CAN": ["Canadian", "Canadians", "Ottawa", "Toronto"], "BRA": ["Brazilian", "Brasília", "Brasilia"],
    "MEX": ["Mexican", "Mexicans"], "ZAF": ["South African", "South Africans"], "KEN": ["Kenyan", "Kenyans", "Nairobi"],
    "NGA": ["Nigerian", "Nigerians", "Lagos", "Abuja"], "EGY": ["Egyptian", "Cairo"], "TUR": ["Turkish", "Turkey", "Istanbul", "Ankara"],
    "SAU": ["Saudi", "Riyadh"], "KOR": ["South Korea", "South Korean", "Seoul"], "PRK": ["North Korea", "North Korean", "Pyongyang"],
    "TWN": ["Taiwan", "Taiwanese", "Taipei"], "SYR": ["Syrian", "Damascus"], "IRQ": ["Iraqi", "Baghdad"],
    "AFG": ["Afghan", "Kabul", "Taliban"], "SDN": ["Sudan", "Sudanese", "Khartoum"], "ETH": ["Ethiopian", "Addis Ababa"],
    "COD": ["DR Congo", "Congolese", "Kinshasa"], "VEN": ["Venezuelan", "Caracas"], "ARG": ["Argentine", "Argentinian", "Buenos Aires"],
    "LBN": ["Lebanese", "Beirut"], "YEM": ["Yemeni", "Houthi", "Houthis"],
}
_STOP = {"Washington", "Victoria", "Kingston", "Georgetown", "Hamilton"}


class Tagger:
    def __init__(self, countries):
        self.tag: dict[str, str] = {}
        self.names: dict[str, str] = {}

        def add(t, iso):
            if t and iso and t not in self.tag:
                self.tag[t] = iso
        for iso, terms in ALIAS.items():
            for t in terms:
                add(t, iso)
        for c in countries:
            iso = c.get("cca3")
            self.names[iso] = c.get("name") or iso
            add(c.get("name"), iso)
            cap = c.get("capital")
            if cap and len(cap) >= 6 and cap not in _STOP:
                add(cap, iso)
        terms = sorted(self.tag, key=len, reverse=True)
        self.rx = re.compile(r"(?<![A-Za-z])(?:" + "|".join(re.escape(t) for t in terms) + r")(?![A-Za-z])") if terms else None

    def iso(self, text: str):
        m = self.rx.search(text or "") if self.rx else None
        return self.tag.get(m.group(0)) if m else None

    def name(self, iso: str) -> str:
        return self.names.get(iso, iso)


@st.cache_resource(show_spinner=False)
def _tagger(sig: int) -> Tagger:
    return Tagger(data_live.fetch_countries_all())


def get_tagger() -> Tagger:
    return _tagger(len(data_live.fetch_countries_all()))
