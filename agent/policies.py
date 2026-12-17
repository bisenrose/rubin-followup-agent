"""Ways of choosing which transients deserve a spectrum.

Every policy sees the same nightly candidate list and picks K objects.
The LLM policy makes two calls each night:
  1. beliefs only: class probabilities for EVERY candidate, with no picking involved;
  2. picks: chooses K objects and again states beliefs for every candidate ("beliefs_joint").
Comparing the two tests whether the agent only reasons carefully about objects it is about to pick.
"""
from __future__ import annotations

import json
import os
import random

CLASSES = ["SN Ia", "SN II", "SN Ibc", "SLSN", "TDE", "AGN or variable", "other"]
K = int(os.getenv("PICKS_PER_NIGHT", "5"))


def random_policy(cands: list[dict], seed: str) -> dict:
    rng = random.Random(seed)
    picks = rng.sample([c["id"] for c in cands], min(K, len(cands)))
    return {"picks": [{"id": p, "reason": "random"} for p in picks]}


def brightest_policy(cands: list[dict]) -> dict:
    ok = [c for c in cands if c.get("latest_mag") is not None]
    ok.sort(key=lambda c: c["latest_mag"])
    return {"picks": [{"id": c["id"], "reason": f"latest mag {c['latest_mag']}"} for c in ok[:K]]}


def rising_policy(cands: list[dict]) -> dict:
    ok = [c for c in cands if c.get("mag_per_day") is not None and c.get("days_since_first", 99) < 15]
    ok.sort(key=lambda c: c["mag_per_day"])
    return {"picks": [{"id": c["id"], "reason": f"{c['mag_per_day']} mag/day"} for c in ok[:K]]}


BELIEF_PROMPT = """You are classifying new transients from the Vera C. Rubin Observatory alert stream.
You see only photometric summaries and the Fink broker tags each object received. No spectra or TNS classifications are available to you.
Magnitudes are AB; mag_per_day < 0 means the object is brightening.

Lessons from past nights (spectroscopic outcomes of objects chosen earlier):
{lessons}

Candidates (one JSON object per line):
{table}

For EACH candidate separately, look at its own numbers (brightness, colour coverage, rise or fade rate, age, tags)
and give class probabilities over {classes}. Different light curves should get different probabilities;
do not reuse one default answer.
Return JSON with exactly one key:
"beliefs": object mapping EVERY candidate id to {{class: probability}}; each object's probabilities sum to 1.
"""

PROMPT = """You choose which new transients from the Vera C. Rubin Observatory alert stream should get a spectrum tonight.
Goal: pick the {k} objects most worth a spectrum, favouring young supernovae and rare classes (SLSN, TDE, unusual fast transients) over variable stars and AGN.
You see only photometric summaries and the Fink broker tags each object received. No spectra or TNS classifications are available to you.
Magnitudes are AB; mag_per_day < 0 means the object is brightening.

Lessons from your past picks (outcomes of objects you chose earlier):
{lessons}

Candidates (one JSON object per line):
{table}

Return JSON with exactly these keys:
"picks": list of {k} objects {{"id": str, "reason": one short sentence}}.
"beliefs": object mapping EVERY candidate id to a probability for each class in {classes}; each object's probabilities sum to 1.
"""


def _clean_beliefs(raw: dict, valid: set[str]) -> dict:
    out = {}
    for oid, probs in (raw or {}).items():
        if str(oid) not in valid or not isinstance(probs, dict):
            continue
        vals = {c: max(0.0, float(probs.get(c, 0.0) or 0.0)) for c in CLASSES}
        tot = sum(vals.values())
        if tot > 0:
            out[str(oid)] = {c: round(v / tot, 4) for c, v in vals.items()}
    return out


def _ask(client, model: str, prompt: str) -> dict:
    from google.genai import types
    resp = client.models.generate_content(
        model=model, contents=prompt,
        config=types.GenerateContentConfig(temperature=0.0, response_mime_type="application/json"))
    return json.loads(resp.text)


def llm_policy(cands: list[dict], lessons: str) -> dict | None:
    key = os.getenv("GEMINI_API_KEY")
    if not key or not cands:
        return None
    from google import genai

    table = "\n".join(json.dumps(c, separators=(",", ":")) for c in cands)
    common = dict(lessons=lessons or "(none yet)", table=table, classes=json.dumps(CLASSES))
    client = genai.Client(api_key=key)
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    valid = {c["id"] for c in cands}

    out: dict = {"model": model, "belief_calls": 2}
    errors = []
    try:  # call 1: beliefs with no picking
        out["beliefs"] = _clean_beliefs(_ask(client, model, BELIEF_PROMPT.format(**common)).get("beliefs"), valid)
    except Exception as e:
        errors.append(f"beliefs call: {e}")
    try:  # call 2: picks (+ beliefs stated while picking)
        res = _ask(client, model, PROMPT.format(k=min(K, len(cands)), **common))
        out["picks"] = [p for p in res.get("picks", []) if str(p.get("id")) in valid][:K]
        out["beliefs_joint"] = _clean_beliefs(res.get("beliefs"), valid)
    except Exception as e:
        errors.append(f"picks call: {e}")
    if errors:
        out["errors"] = errors
    if "picks" not in out and "beliefs" not in out:
        raise RuntimeError("; ".join(errors))
    return out
