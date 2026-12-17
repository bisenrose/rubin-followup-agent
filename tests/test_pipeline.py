"""Offline smoke test. The rows below are toy inputs for testing the code path only; they are not data."""
import json

import run_daily
from agent import fink, score


def test_pipeline_runs_offline(tmp_path, monkeypatch):
    monkeypatch.setattr(score, "LEDGER", tmp_path / "ledger"); (tmp_path / "ledger").mkdir()
    monkeypatch.setattr(score, "OUTCOMES", tmp_path / "outcomes.json")
    monkeypatch.setattr(run_daily, "ROOT", tmp_path)
    monkeypatch.setattr(fink, "tag_alerts", lambda tag, a, b, n=2000: [{"r:diaObjectId": 1}, {"r:diaObjectId": 2}])
    t0 = run_daily.mjd_now() - 5
    monkeypatch.setattr(fink, "light_curves", lambda ids: {
        "1": [{"r:midpointMjdTai": t0, "r:psfFlux": 2000.0, "r:band": "r", "r:ra": 1, "r:dec": 2},
              {"r:midpointMjdTai": t0 + 3, "r:psfFlux": 4000.0, "r:band": "r", "r:ra": 1, "r:dec": 2}],
        "2": [{"r:midpointMjdTai": t0, "r:psfFlux": 1000.0, "r:band": "g", "r:ra": 3, "r:dec": 4}]})
    monkeypatch.setattr(fink, "tns_for", lambda oid: {"name": "SN x", "type": "SN Ia", "redshift": 0.05} if oid == "1" else None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["run_daily.py"])
    run_daily.main()
    led = json.loads(next((tmp_path / "ledger").glob("*.json")).read_text())
    assert led["n_candidates"] == 2 and set(led["policies"]) == {"random", "brightest", "rising"}
    assert led["candidates"][0]["mag_per_day"] < 0  # object 1 brightens
    assert json.loads((tmp_path / "outcomes.json").read_text())["1"]["class"] == "SN Ia"
    assert "Scoreboard" in (tmp_path / "SCOREBOARD.md").read_text()


def test_tns_class_mapping():
    assert score.tns_class("SN Ia-91T-like") == "SN Ia"
    assert score.tns_class("SN Ic-BL") == "SN Ibc"
    assert score.tns_class("SN IIn") == "SN II"
    assert score.tns_class("TDE-H") == "TDE"
    assert score.tns_class(None) is None


def test_merge_duplicates_folds_close_pairs():
    tags = {"a": {"t1", "t2"}, "b": {"t1"}, "c": {"t1"}}
    pos = {"a": (149.28992, 1.01179), "b": (149.28968, 1.01210), "c": (150.0, 2.0)}  # a-b ~1.4 arcsec apart
    kept, aliases = run_daily.merge_duplicates(tags, pos)
    assert set(kept) == {"a", "c"} and aliases == {"a": ["b"]}


def test_quotas_give_every_tag_room():
    tags = {f"x{i}": {"busy"} for i in range(50)} | {"q1": {"quiet"}, "q2": {"quiet"}}
    chosen = run_daily.select_with_quotas(tags, ["busy", "quiet"], 10)
    assert len(chosen) == 10 and {"q1", "q2"} <= set(chosen)


def test_variety_detects_copied_default():
    same = {"SN Ia": 0.4, "SN II": 0.6}
    bel = {"1": same, "2": dict(same), "3": dict(same), "4": {"SN Ia": 0.9, "SN II": 0.1}}
    assert score._variety(bel, {"1", "2", "3", "4"}) == 0.5


def test_llm_policy_two_calls(monkeypatch):
    import sys, types
    from agent import policies
    fake = types.ModuleType("google.genai"); fake.Client = lambda api_key: None
    monkeypatch.setitem(sys.modules, "google", types.ModuleType("google"))
    monkeypatch.setitem(sys.modules, "google.genai", fake)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    calls = []
    def ask(client, model, prompt):
        calls.append(prompt)
        b = {"1": {"SN Ia": 2, "SN II": 2}, "9": {"SN Ia": 1}}  # unnormalised + unknown id
        return {"beliefs": b} if len(calls) == 1 else {"beliefs": b, "picks": [{"id": "1", "reason": "r"}, {"id": "9"}]}
    monkeypatch.setattr(policies, "_ask", ask)
    out = policies.llm_policy([{"id": "1"}, {"id": "2"}], "")
    assert len(calls) == 2 and "picks" not in calls[0].split("Return JSON")[1]
    assert out["beliefs"]["1"]["SN Ia"] == 0.5 and "9" not in out["beliefs"]
    assert [p["id"] for p in out["picks"]] == ["1"] and "beliefs_joint" in out
