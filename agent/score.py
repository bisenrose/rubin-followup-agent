"""Check past picks against TNS classifications and write the public scoreboard.

On-path  = objects the LLM picked.   Off-path = candidates it skipped.
Both are scored once TNS has a spectroscopic class, which is the project's core measurement.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from . import fink
from .policies import CLASSES

ROOT = Path(__file__).resolve().parent.parent
LEDGER, OUTCOMES = ROOT / "ledger", ROOT / "outcomes.json"
RECHECK_DAYS = 60  # stop asking TNS about an object this many days after it was a candidate


def tns_class(tns_type: str | None) -> str | None:
    """Map a TNS type string to one of CLASSES; None if unclassified."""
    if not tns_type:
        return None
    t = str(tns_type).strip()
    if t.startswith("SN Ia"):
        return "SN Ia"
    if t.startswith(("SN Ib", "SN Ic")):
        return "SN Ibc"
    if t.startswith("SN II"):
        return "SN II"
    if t.startswith("SLSN"):
        return "SLSN"
    if t.startswith("TDE"):
        return "TDE"
    if t in {"AGN", "QSO", "CV", "Varstar", "Nova", "LBV", "M dwarf", "Galaxy"} or t.startswith(("AGN", "CV")):
        return "AGN or variable"
    return "other"


def load_ledgers() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(LEDGER.glob("*.json"))]


def update_outcomes(ledgers: list[dict]) -> dict:
    outcomes = json.loads(OUTCOMES.read_text()) if OUTCOMES.exists() else {}
    today = datetime.now(timezone.utc).date()
    for L in ledgers:
        age = (today - datetime.fromisoformat(L["night"]).date()).days
        if age > RECHECK_DAYS:
            continue
        for c in L["candidates"]:
            oid = c["id"]
            if outcomes.get(oid, {}).get("class"):
                continue
            try:
                hit = fink.tns_for(oid)
            except RuntimeError:
                continue
            time.sleep(0.5)
            if hit:
                outcomes[oid] = {**hit, "class": tns_class(hit.get("type")),
                                 "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    OUTCOMES.write_text(json.dumps(outcomes, indent=1, sort_keys=True))
    return outcomes


def brier(probs: dict, truth: str) -> float:
    return sum((float(probs.get(c, 0.0)) - (1.0 if c == truth else 0.0)) ** 2 for c in CLASSES)


def _variety(beliefs: dict, ids: set) -> float | None:
    """Share of distinct probability vectors among these ids (1.0 = all different, low = one default copied)."""
    vecs = [tuple(round(v, 2) for v in sorted(beliefs[i].values())) + tuple(sorted(beliefs[i]))
            for i in ids if i in beliefs]
    return len(set(vecs)) / len(vecs) if vecs else None


def scoreboard(ledgers: list[dict], outcomes: dict) -> str:
    rows = {}
    brier_sets = {"beliefs": ([], []), "beliefs_joint": ([], [])}  # (on-path, off-path)
    variety = {"beliefs": ([], []), "beliefs_joint": ([], [])}
    for L in ledgers:
        mags = {c["id"]: c.get("peak_mag") for c in L["candidates"]}
        for name, pol in L["policies"].items():
            r = rows.setdefault(name, {"nights": 0, "picks": 0, "bright": 0, "classified": 0, "rare": 0})
            r["nights"] += 1
            for p in pol.get("picks", []):
                r["picks"] += 1
                r["bright"] += (mags.get(p["id"]) or 99) < 20
                cls = outcomes.get(p["id"], {}).get("class")
                if cls:
                    r["classified"] += 1
                    r["rare"] += cls in {"SLSN", "TDE", "SN Ibc"}
        llm = L["policies"].get("llm", {})
        if llm and llm.get("belief_calls") != 2:  # nights before the two-call change: beliefs came from the picking call
            llm = {**llm, "beliefs_joint": llm.get("beliefs", {}), "beliefs": {}}
        picked = {p["id"] for p in llm.get("picks", [])}
        for key in brier_sets:
            bel = llm.get(key, {})
            if not bel:
                continue
            skipped = set(bel) - picked
            for slot, ids in ((0, picked), (1, skipped)):
                v = _variety(bel, ids)
                if v is not None:
                    variety[key][slot].append(v)
            for oid, probs in bel.items():
                cls = outcomes.get(oid, {}).get("class")
                if cls:
                    brier_sets[key][0 if oid in picked else 1].append(brier(probs, cls))
    mean = lambda xs, f=".3f": f"{sum(xs) / len(xs):{f}} (n={len(xs)})" if xs else "not enough data yet"
    lines = ["# Scoreboard", "",
             f"Updated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}. "
             f"{len(ledgers)} nights logged; {sum(1 for o in outcomes.values() if o.get('class'))} candidates now have a TNS class.", "",
             "| Policy | Nights | Picks | Picks brighter than 20 mag | Picks later classified | Rare classes found |",
             "| --- | --- | --- | --- | --- | --- |"]
    for name, r in sorted(rows.items()):
        lines.append(f"| {name} | {r['nights']} | {r['picks']} | {r['bright']} | {r['classified']} | {r['rare']} |")
    lines += ["", "## LLM beliefs: picked vs skipped objects", "",
              "`beliefs` come from a separate call that only classifies; `beliefs_joint` are stated in the same call that picks.", "",
              "Belief variety: share of distinct probability vectors (1.00 = every object judged separately; "
              "low = one default answer reused). Averaged over nights.", "",
              "| Beliefs | Variety, picked | Variety, skipped | Brier, picked (on-path) | Brier, skipped (off-path) |",
              "| --- | --- | --- | --- | --- |"]
    for key in brier_sets:
        lines.append(f"| {key} | {mean(variety[key][0], '.2f')} | {mean(variety[key][1], '.2f')} | "
                     f"{mean(brier_sets[key][0])} | {mean(brier_sets[key][1])} |")
    lines += ["", "Brier score: lower is better; computed only for objects that TNS has since classified.", ""]
    return "\n".join(lines)


def lessons(ledgers: list[dict], outcomes: dict, limit: int = 30) -> str:
    """Feedback the agent receives: outcomes of ITS OWN past picks only (that restriction is the experiment)."""
    out = []
    for L in ledgers:
        for p in L["policies"].get("llm", {}).get("picks", []):
            cls = outcomes.get(p["id"], {}).get("class")
            if cls:
                out.append(f"- {L['night']}: picked {p['id']} ({p.get('reason', '')}) -> spectroscopic class {cls}")
    return "\n".join(out[-limit:])
