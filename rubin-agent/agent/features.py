"""Turn raw Rubin light curves into a short, model-readable summary per object."""
from __future__ import annotations

import math

import numpy as np

ZP_NJY = 31.4  # AB zero point for fluxes in nanojansky


def mag(flux_njy: float | None) -> float | None:
    if flux_njy is None or not np.isfinite(flux_njy) or flux_njy <= 0:
        return None
    return ZP_NJY - 2.5 * math.log10(flux_njy)


def summarise(object_id: str, rows: list[dict], now_mjd: float, tags: list[str]) -> dict:
    pts = []
    for r in rows:
        t, f = r.get("r:midpointMjdTai"), r.get("r:psfFlux")
        if t is None or f is None:
            continue
        m = mag(float(f))
        pts.append((float(t), r.get("r:band") or "?", m, float(f)))
    pts.sort()
    det = [p for p in pts if p[2] is not None]
    out = {
        "id": str(object_id),
        "fink_tags": sorted(set(tags)),
        "n_points": len(pts),
        "n_detections": len(det),
        "bands": "".join(sorted({p[1] for p in det})),
        "ra": rows[0].get("r:ra") if rows else None,
        "dec": rows[0].get("r:dec") if rows else None,
    }
    if not det:
        return out
    first, last = det[0][0], det[-1][0]
    out.update({
        "days_since_first": round(now_mjd - first, 1),
        "days_since_last": round(now_mjd - last, 1),
        "peak_mag": round(min(p[2] for p in det), 2),
        "latest_mag": round(det[-1][2], 2),
        "latest_band": det[-1][1],
    })
    # Brightening (negative) or fading (positive) rate in mag/day, from the band with most points.
    by_band: dict[str, list] = {}
    for p in det:
        by_band.setdefault(p[1], []).append(p)
    band, bpts = max(by_band.items(), key=lambda kv: len(kv[1]))
    if len(bpts) >= 2 and bpts[-1][0] - bpts[0][0] > 0.5:
        t = np.array([p[0] for p in bpts]); m = np.array([p[2] for p in bpts])
        out["mag_per_day"] = round(float(np.polyfit(t, m, 1)[0]), 3)
        out["rate_band"] = band
    return out
