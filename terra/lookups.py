"""Trends and registry lookups (all open endpoints from sources.yaml)."""
from __future__ import annotations

import ipaddress

import streamlit as st

from . import data_live, net
from .dns_report import ReportError, clean_domain


# ---------------------------------------------------------------- trends
def _hn() -> list[dict]:
    d = net.get_json("hn_algolia", query=dict(tags="front_page", hitsPerPage=25), cache_key="hn")
    out = [dict(t=h["title"], url=h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}",
                points=h.get("points") or 0, comments=h.get("num_comments") or 0, id=h["objectID"])
           for h in (d or {}).get("hits", []) if h.get("title")]
    if not out:
        raise RuntimeError("no hn")
    return out


@st.cache_data(ttl=600, show_spinner=False)
def _hn_cached() -> list[dict]:
    return _hn()


def hn_top() -> list[dict]:
    try:
        return _hn_cached()
    except Exception:  # noqa: BLE001
        return []


@st.cache_data(ttl=900, show_spinner=False)
def _wiki_cached() -> list[dict]:
    r = data_live.fetch_trending()
    if not r:
        raise RuntimeError("no trending")
    return r


def wiki_trending() -> list[dict]:
    try:
        return _wiki_cached()
    except Exception:  # noqa: BLE001
        return []


@st.cache_data(ttl=300, show_spinner=False)
def _quakes_cached() -> list[dict]:
    r = data_live.fetch_quakes()
    if not r:
        raise RuntimeError("no quakes")
    return r


def quakes() -> list[dict]:
    try:
        return _quakes_cached()
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------- RDAP (WHOIS replacement)
def _vcard_name(ent: dict) -> str | None:
    for it in ((ent.get("vcardArray") or [None, []])[1] or []):
        if it and it[0] == "fn":
            return it[3]
    return None


def rdap(query: str) -> dict:
    q = query.strip().lower()
    try:
        ipaddress.ip_address(q)
        data = net.get_json("rdap_ip", path={"ip": q}, cache_key=q)
        if not data:
            return {"Error": "No RDAP record found for that IP."}
        cidrs = [f"{c.get('v4prefix') or c.get('v6prefix')}/{c.get('length')}" for c in data.get("cidr0_cidrs", [])]
        return {"Network name": data.get("name"), "Handle": data.get("handle"), "Range": f"{data.get('startAddress')} – {data.get('endAddress')}",
                "CIDR": cidrs, "Country": data.get("country"), "Type": data.get("type"),
                "Organisations": [n for n in (_vcard_name(e) for e in data.get("entities", [])) if n]}
    except ValueError:
        pass
    d = clean_domain(q)
    data = net.get_json("rdap_domain", path={"domain": d}, cache_key=d)
    if not data:
        return {"Error": "No RDAP record found (the TLD may not support RDAP, or the domain is unregistered)."}
    ev = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
    reg = next((_vcard_name(e) for e in data.get("entities", []) if "registrar" in (e.get("roles") or [])), None)
    return {"Domain": data.get("ldhName"), "Status": data.get("status"), "Registrar": reg, "Registered": ev.get("registration"),
            "Expires": ev.get("expiration"), "Last changed": ev.get("last changed"),
            "Nameservers": [n.get("ldhName") for n in data.get("nameservers", [])],
            "DNSSEC": "signed" if (data.get("secureDNS") or {}).get("delegationSigned") else "not signed"}
