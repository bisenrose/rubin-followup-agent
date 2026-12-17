"""Nightly run: fetch candidates from Fink, let each policy pick, log everything, update the scoreboard.

Usage: python run_daily.py [--days 2] [--max-candidates 40]
Needs GEMINI_API_KEY in the environment for the LLM policy; other policies run without it.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent import fink, policies, score
from agent.features import summarise

ROOT = Path(__file__).resolve().parent


def mjd_now() -> float:
    return datetime.now(timezone.utc).timestamp() / 86400.0 + 40587.0


MERGE_ARCSEC = 2.0  # alerts closer than this on the sky are treated as one transient


def _sep_arcsec(a: tuple[float, float], b: tuple[float, float]) -> float:
    ra1, d1, ra2, d2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((d2 - d1) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((ra2 - ra1) / 2) ** 2
    return math.degrees(2 * math.asin(min(1.0, math.sqrt(h)))) * 3600


def merge_duplicates(tags_by_obj: dict[str, set], pos: dict[str, tuple]) -> tuple[dict[str, set], dict[str, list]]:
    """Fold objects within MERGE_ARCSEC of each other into one (the one with more tags is kept)."""
    kept: dict[str, set] = {}
    aliases: dict[str, list] = {}
    for oid in sorted(tags_by_obj, key=lambda o: (-len(tags_by_obj[o]), o)):
        p = pos.get(oid)
        twin = None
        if p is not None:
            twin = next((k for k in kept if pos.get(k) is not None and _sep_arcsec(p, pos[k]) < MERGE_ARCSEC), None)
        if twin is None:
            kept[oid] = set(tags_by_obj[oid])
        else:
            kept[twin] |= tags_by_obj[oid]
            aliases.setdefault(twin, []).append(oid)
    return kept, aliases


def select_with_quotas(tags_by_obj: dict[str, set], tags: list[str], n: int) -> list[str]:
    """Give every Fink tag a fair share of the n slots so one busy tag cannot fill the list."""
    order = sorted(tags_by_obj, key=lambda o: (-len(tags_by_obj[o]), o))
    quota = max(1, n // max(1, len(tags)))
    chosen: list[str] = []
    for tag in tags:
        for oid in [o for o in order if tag in tags_by_obj[o] and o not in chosen][:quota]:
            if len(chosen) < n:
                chosen.append(oid)
    for oid in order:  # fill any slots left by quiet tags
        if len(chosen) >= n:
            break
        if oid not in chosen:
            chosen.append(oid)
    return chosen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2, help="look back this many days for new alerts")
    ap.add_argument("--max-candidates", type=int, default=40)
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    night = now.date().isoformat()
    start = (now - timedelta(days=args.days)).strftime("%Y-%m-%d")
    stop = now.strftime("%Y-%m-%d")

    tags_by_obj: dict[str, set] = {}
    pos: dict[str, tuple] = {}
    errors = []
    for tag in fink.CANDIDATE_TAGS:
        try:
            for row in fink.tag_alerts(tag, start, stop):
                oid = row.get("r:diaObjectId")
                if oid is None:
                    continue
                oid = str(oid)
                tags_by_obj.setdefault(oid, set()).add(tag)
                ra, dec = row.get("r:ra"), row.get("r:dec")
                if oid not in pos and ra is not None and dec is not None:
                    pos[oid] = (float(ra), float(dec))
        except RuntimeError as e:
            errors.append(f"{tag}: {e}")

    tags_by_obj, aliases = merge_duplicates(tags_by_obj, pos)
    ids = select_with_quotas(tags_by_obj, fink.CANDIDATE_TAGS, args.max_candidates)
    lcs = fink.light_curves(ids) if ids else {}
    cands = [summarise(o, lcs.get(o, []), mjd_now(), sorted(tags_by_obj[o])) for o in ids]
    for c in cands:
        if c["id"] in aliases:
            c["merged_ids"] = aliases[c["id"]]
    cands = [c for c in cands if c.get("n_detections", 0) > 0]

    ledgers = score.load_ledgers()
    outcomes = json.loads(score.OUTCOMES.read_text()) if score.OUTCOMES.exists() else {}
    record = {
        "night": night,
        "generated_utc": now.isoformat(timespec="seconds"),
        "window": [start, stop],
        "n_candidates": len(cands),
        "n_brighter_than_20": sum(1 for c in cands if (c.get("peak_mag") or 99) < 20),
        "tag_counts": {t: sum(1 for c in cands if t in c.get("fink_tags", [])) for t in fink.CANDIDATE_TAGS},
        "errors": errors,
        "candidates": cands,
        "policies": {},
    }
    if cands:
        record["policies"]["random"] = policies.random_policy(cands, seed=night)
        record["policies"]["brightest"] = policies.brightest_policy(cands)
        record["policies"]["rising"] = policies.rising_policy(cands)
        try:
            llm = policies.llm_policy(cands, score.lessons(ledgers, outcomes))
            if llm:
                record["policies"]["llm"] = llm
        except Exception as e:  # keep the nightly log even if the LLM call fails
            record["errors"].append(f"llm: {e}")

    (ROOT / "ledger").mkdir(exist_ok=True)
    (ROOT / "ledger" / f"{night}.json").write_text(json.dumps(record, indent=1))
    ledgers = score.load_ledgers()
    outcomes = score.update_outcomes(ledgers)
    (ROOT / "SCOREBOARD.md").write_text(score.scoreboard(ledgers, outcomes))
    print(f"{night}: {len(cands)} candidates, policies: {list(record['policies'])}, errors: {len(errors)}")


if __name__ == "__main__":
    main()
