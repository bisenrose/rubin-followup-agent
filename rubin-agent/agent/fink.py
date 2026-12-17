"""Thin client for the public Fink/LSST REST API (no login needed).

Docs: https://doc.lsst.fink-broker.org/services/api/
Fink serves new Rubin data about 12 hours after each night.
"""
from __future__ import annotations

import io
import json
import time

import requests

API = "https://api.lsst.fink-portal.org/api/v1"
TIMEOUT = 60

# Fink tags used to build the nightly candidate list. Tags that use TNS or
# spectroscopic information (in_tns, snia_in_tns) are deliberately NOT used:
# they would leak the answer the agent is trying to predict.
CANDIDATE_TAGS = [
    "extragalactic_new_candidate",
    "extragalactic_lt20mag_candidate",
    "most_likely_sn",
    "early_snia_candidate",
    "sn_near_galaxy_candidate",
    "fast_transient_gvom",
    "hostless_candidate",
]

LC_COLUMNS = "r:diaObjectId,r:midpointMjdTai,r:psfFlux,r:psfFluxErr,r:band,r:ra,r:dec"


def _post(endpoint: str, payload: dict, retries: int = 3) -> list[dict]:
    """POST and return a list of row dicts. Retries on network errors."""
    last = None
    for attempt in range(retries):
        try:
            r = requests.post(f"{API}/{endpoint}", json=payload, timeout=TIMEOUT)
            if r.status_code == 200:
                data = json.loads(r.content.decode("utf-8") or "[]")
                if isinstance(data, dict):  # some endpoints return {col: {idx: val}}
                    cols = list(data)
                    idx = list(data[cols[0]]) if cols else []
                    data = [{c: data[c].get(i) for c in cols} for i in idx]
                return data
            last = f"HTTP {r.status_code}: {r.text[:200]}"
        except (requests.RequestException, ValueError) as e:
            last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Fink {endpoint} failed: {last}")


def tag_alerts(tag: str, startdate: str, stopdate: str, n: int = 2000) -> list[dict]:
    payload = {"tag": tag, "n": str(n), "startdate": startdate, "stopdate": stopdate,
               "columns": "r:diaObjectId,r:midpointMjdTai,r:ra,r:dec", "output-format": "json"}
    try:
        return _post("tags", payload)
    except RuntimeError:
        payload.pop("columns")  # fall back to the full row if column selection is refused
        return _post("tags", payload)


def light_curves(object_ids: list[str], batch: int = 20) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for i in range(0, len(object_ids), batch):
        ids = object_ids[i:i + batch]
        rows = _post("sources", {"diaObjectId": ",".join(ids), "columns": LC_COLUMNS,
                                 "output-format": "json"})
        for row in rows:
            oid = str(row.get("r:diaObjectId"))
            out.setdefault(oid, []).append(row)
    return out


def tns_for(object_id: str) -> dict | None:
    """Return the TNS entry (name, type, redshift) for a Rubin object, or None."""
    rows = _post("resolver", {"resolver": "tns", "reverse": True, "name_or_id": str(object_id)})
    if not rows:
        return None
    row = rows[0]
    get = lambda k: row.get(f"f:{k}", row.get(f"d:{k}", row.get(k)))
    return {"name": get("fullname"), "type": get("type"), "redshift": get("redshift")}
