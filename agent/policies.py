"""Ways of choosing which transients deserve a spectrum.

Every policy sees the same nightly candidate list and picks K objects.
The LLM policy also states class probabilities for EVERY candidate, picked or not,
so its beliefs about skipped objects can be scored later.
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


PROMPT = """You choose which new transients from the Vera C. Rubin Observatory alert stream should get a spectrum tonight.
Goal: pick the {k} objects most worth a spectrum, favouring young supernovae and rare classes (SLSN, TDE, unusual fast transients) over variable stars and AGN.
You see only photometric summaries and the Fink broker tags each object received. No spectra or TNS classifications are available to you.

Lessons from your past picks (outcomes of objects you chose earlier):
{lessons}

Candidates (one JSON object per line):
{table}

Return JSON with exactly these keys:
"picks": list of {k} objects {{"id": str, "reason": one short sentence}}.
"beliefs": object mapping EVERY candidate id to a probability for each class in {classes}; each object's probabilities sum to 1.
"""


def llm_policy(cands: list[dict], lessons: str) -> dict | None:
    key = os.getenv("GEMINI_API_KEY")
    if not key or not cands:
        return None
    from google import genai
    from google.genai import types

    table = "\n".join(json.dumps(c, separators=(",", ":")) for c in cands)
    prompt = PROMPT.format(k=min(K, len(cands)), lessons=lessons or "(none yet)", table=table,
                           classes=json.dumps(CLASSES))
    client = genai.Client(api_key=key)
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    resp = client.models.generate_content(
        model=model, contents=prompt,
        config=types.GenerateContentConfig(temperature=0.0, response_mime_type="application/json"))
    out = json.loads(resp.text)
    valid = {c["id"] for c in cands}
    out["picks"] = [p for p in out.get("picks", []) if str(p.get("id")) in valid][:K]
    out["beliefs"] = {k: v for k, v in out.get("beliefs", {}).items() if k in valid}
    out["model"] = model
    return out
