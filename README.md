# Self-confirming science: a live follow-up agent on the Rubin alert stream

Every day this repository asks four policies which new Rubin transients deserve a spectrum, and commits their
picks **before** anyone knows what the objects are. As astronomers classify objects on the Transient Name
Server (TNS), the picks are scored in public.

The LLM policy also writes down its class beliefs for **every** candidate, including the ones it skips. That
allows the project's core question to be measured: does an agent that learns only from the outcomes of its own
picks get better on what it picks while staying wrong about what it skips?

The first night already hinted at this: the agent gave tailored probabilities to all 5 objects it picked, but
reused one default answer for 33 of the 35 it skipped. To tell real neglect apart from a lazy long answer, the
agent now classifies every candidate in a **separate call with no picking involved**, then picks in a second
call. The scoreboard compares the two (belief variety and Brier score, picked vs skipped).

**[Scoreboard →](SCOREBOARD.md)** · **[Daily picks →](ledger/)**

## How it works

```
Fink/LSST API (public, ~12 h after each night)
   │  new alerts carrying any of 6 Fink tags (TNS-based tags excluded so answers can't leak)
   │  alerts within 2" merged into one object; each tag gets a fair share of the 40 slots
   ▼
light curves ──► per-object summary (detections, bands, peak and latest mag, rise/decline rate, Fink tags)
   ▼
policies ──► random · brightest · fastest-rising · LLM (Gemini; call 1 beliefs on every candidate, call 2 picks)
   ▼
ledger/YYYY-MM-DD.json  (committed daily; the git history is the timestamp)
   ▼
TNS classifications, via the Fink resolver ──► outcomes.json ──► SCOREBOARD.md
   └──► the LLM's "lessons": outcomes of its own past picks only
```

## Run it

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...      # optional; without it the three baseline policies still run
python run_daily.py            # writes ledger/<today>.json, outcomes.json, SCOREBOARD.md
python -m pytest -q tests      # offline smoke test
```

On GitHub, `.github/workflows/daily.yml` runs this every day at 13:17 UTC and commits the results. Add
`GEMINI_API_KEY` under Settings → Secrets and variables → Actions.

## Honest limits

- Rubin's alert stream has had long pauses in 2026; on nights with no new alerts the ledger records zero
  candidates.
- Only a small fraction of Rubin transients get a TNS spectroscopic class, and those are biased towards bright
  objects. Scores are therefore noisy at first and apply to that subset.
- This live run is the prototype. The full study replays archival ZTF alerts against the ZTF Bright Transient
  Survey, where almost every bright transient was classified, so skipped objects can be scored properly.

Data: [Fink broker](https://fink-broker.org) (Möller et al. 2021) and the [Transient Name
Server](https://www.wis-tns.org). Built by Rose Singh Bisen.
