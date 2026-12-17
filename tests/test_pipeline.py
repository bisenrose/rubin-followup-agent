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
