"""Nightly run: fetch candidates from Fink, let each policy pick, log everything, update the scoreboard.

Usage: python run_daily.py [--days 2] [--max-candidates 40]
Needs GEMINI_API_KEY in the environment for the LLM policy; other policies run without it.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent import fink, policies, score
from agent.features import summarise

ROOT = Path(__file__).resolve().parent


def mjd_now() -> float:
    return datetime.now(timezone.utc).timestamp() / 86400.0 + 40587.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2, help="look back this many days for new alerts")
    ap.add_argument("--max-candidates", type=int, default=40)
    args = ap.parse_args()

    now = datetime.now(timezone.utc)
    night = now.date().isoformat()
    start = (now - timedelta(days=args.days)).strftime("%Y-%m-%d")
    stop = now.strftime("%Y-%m-%d")

    tags_by_obj: dict[str, list[str]] = {}
    errors = []
    for tag in fink.CANDIDATE_TAGS:
        try:
            for row in fink.tag_alerts(tag, start, stop):
                oid = row.get("r:diaObjectId")
                if oid is not None:
                    tags_by_obj.setdefault(str(oid), []).append(tag)
        except RuntimeError as e:
            errors.append(f"{tag}: {e}")

    # Prefer objects that several Fink tags agree on, then cap the list the LLM sees.
    ids = sorted(tags_by_obj, key=lambda o: -len(set(tags_by_obj[o])))[: args.max_candidates]
    lcs = fink.light_curves(ids) if ids else {}
    cands = [summarise(o, lcs.get(o, []), mjd_now(), tags_by_obj[o]) for o in ids]
    cands = [c for c in cands if c.get("n_detections", 0) > 0]

    ledgers = score.load_ledgers()
    outcomes = json.loads(score.OUTCOMES.read_text()) if score.OUTCOMES.exists() else {}
    record = {
        "night": night,
        "generated_utc": now.isoformat(timespec="seconds"),
        "window": [start, stop],
        "n_candidates": len(cands),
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
