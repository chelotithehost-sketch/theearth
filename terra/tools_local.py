"""Small offline utilities (stdlib only; nothing leaves the server)."""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import ipaddress
import json
import secrets
import string
import urllib.parse
import uuid


def ts_to_date(s: str) -> dict:
    v = float(s.strip())
    secs = v / 1000 if abs(v) > 1e11 else v
    d = dt.datetime.fromtimestamp(secs, dt.timezone.utc)
    return {"UTC": d.strftime("%Y-%m-%d %H:%M:%S"), "ISO 8601": d.isoformat(), "Unix seconds": int(secs),
            "Unix milliseconds": int(secs * 1000)}


def date_to_ts(s: str) -> dict:
    d = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00").replace(" ", "T"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return {"Unix seconds": int(d.timestamp()), "Unix milliseconds": int(d.timestamp() * 1000), "UTC": d.astimezone(dt.timezone.utc).isoformat()}


def b64(s: str, decode: bool) -> str:
    return base64.b64decode(s.strip() + "=" * (-len(s.strip()) % 4)).decode("utf-8", "replace") if decode else base64.b64encode(s.encode()).decode()


def urlcodec(s: str, decode: bool) -> str:
    return urllib.parse.unquote(s) if decode else urllib.parse.quote(s, safe="")


def hashes(s: str) -> dict:
    b = s.encode()
    return {n: getattr(hashlib, n)(b).hexdigest() for n in ("md5", "sha1", "sha256", "sha512")}


def subnet(text: str) -> dict:
    n = ipaddress.ip_network(text.strip(), strict=False)
    hosts = n.num_addresses - (2 if n.version == 4 and n.prefixlen < 31 else 0)
    first, last = (n[1], n[-2]) if n.version == 4 and n.prefixlen < 31 else (n[0], n[-1])
    out = {"Network": str(n), "Version": f"IPv{n.version}", "Netmask": str(n.netmask), "Prefix length": n.prefixlen,
           "Addresses": f"{n.num_addresses:,}", "Usable hosts": f"{max(hosts, 0):,}", "First host": str(first), "Last host": str(last),
           "Private range": "yes" if n.is_private else "no"}
    if n.version == 4:
        out["Wildcard mask"] = str(n.hostmask)
        out["Broadcast"] = str(n.broadcast_address)
    return out


def password(length: int = 20, symbols: bool = True) -> str:
    pool = string.ascii_letters + string.digits + ("!@#$%^&*()-_=+[]{}" if symbols else "")
    while True:
        p = "".join(secrets.choice(pool) for _ in range(length))
        if any(c.islower() for c in p) and any(c.isupper() for c in p) and any(c.isdigit() for c in p):
            return p


def new_uuid() -> str:
    return str(uuid.uuid4())


def pretty_json(s: str) -> str:
    return json.dumps(json.loads(s), indent=2, ensure_ascii=False, sort_keys=False)
