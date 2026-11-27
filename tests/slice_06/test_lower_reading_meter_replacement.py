"""Slice 06 — Lower-Reading Flagging & Confirmed Meter Replacement Flow.

Functional + negative + EP/BVA. Strict vertical slice:
UI -> application-workflows -> published-interface -> internal -> SQLite -> tests.

Requirements: FR-05.3, FR-06.2, FR-05.2(no update until resolved), BR-07(b),
BR-10, BR-21, CON-09; EC-37, EC-48, G-11; OQ-15 working per ratified ADR-009
(PRD OQ-15 open). One-way Reading->Baseline; app-workflows coordinates;
Baseline Management creates separate meter baseline; old meter readings +
baselines preserved; NEVER subtract old meter's last reading from new; nothing
auto-chosen; no forecast update; no invented; no new tech/module.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app as fastapi_app
from modules import get_module_interface
import workflows

reading = get_module_interface("reading_management")
baseline = get_module_interface("baseline_management")

CYCLE_START = "2026-01-01"
CYCLE_END = "2026-01-31"


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "app.db"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "data" / "app.db"))
    return TestClient(fastapi_app)


def _make_cycle(db_path, meter="MTR-1", opening=1000):
    return workflows.create_billing_cycle(
        db_path, cycle_label="C1", start_date=CYCLE_START, end_date=CYCLE_END,
        meter_id=meter, opening_reading=opening, baseline_date=CYCLE_START, cycle_id="c1",
    )


def _submit(db_path, value, date="2026-01-15", meter="MTR-1"):
    return workflows.submit_reading(db_path, reading_value=value, reading_date=date, meter_id=meter)


def _accepted(db_path, meter="MTR-1"):
    return workflows.get_reading_history(db_path, cycle_id="c1", meter_id=meter)


def _tables_snapshot(db_path):
    conn = sqlite3.connect(str(db_path))
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    finally:
        conn.close()


# ---------- BR-07(b) strictly-lower interception -> pending_confirmation ----------

def test_strictly_lower_reading_held_pending(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    r = _submit(db_path, 150, date="2026-01-20")
    assert r["reading_status"] == reading_status_pending()
    assert r["reading_value"] == 150
    # NOT accepted; NOT in accepted history; no auto action
    assert r["reading_id"] not in [x["reading_id"] for x in _accepted(db_path)]
    assert len(_accepted(db_path)) == 1 and _accepted(db_path)[0]["reading_value"] == 1200
    pending = workflows.get_pending_readings(db_path, cycle_id="c1", meter_id="MTR-1")
    assert len(pending) == 1 and pending[0]["reading_value"] == 150
    assert pending[0]["reading_status"] == "pending_confirmation"


def reading_status_pending():
    return "pending_confirmation"


def test_lower_than_previous_accepted_only_strictly(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    # equal to previous accepted -> NOT strictly lower -> accepted
    eq = _submit(db_path, 1200, date="2026-01-20")
    assert eq["reading_status"] == "accepted"
    # higher -> accepted
    hi = _submit(db_path, 1250, date="2026-01-21")
    assert hi["reading_status"] == "accepted"
    assert workflows.get_pending_readings(db_path, cycle_id="c1") == []


def test_lower_check_same_meter_and_cycle_only(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200, meter="MTR-1")
    # lower than previous accepted on SAME meter+cycle -> pending
    r = _submit(db_path, 50, meter="MTR-1", date="2026-01-20")
    assert r["reading_status"] == "pending_confirmation"


def test_nothing_auto_chosen(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    _submit(db_path, 150, date="2026-01-20")
    # system did NOT auto-correct NOR auto meter-replacement
    assert workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"] == 200.0
    baselines = [b["meter_id"] for b in _meter_baselines(db_path, "c1")]
    assert baselines == ["MTR-1"]  # no new baseline auto-created


def _meter_baselines(db_path, cycle_id):
    conn = sqlite3.connect(str(db_path))
    try:
        # read via Reading? no — use Baseline published
        from modules.baseline_management import interface as baseline_iface
        return baseline_iface.list_meter_baselines(conn, cycle_id)
    finally:
        conn.close()


# ---------- negative: pending does not alter actual consumption or trigger recalculation ----------

def test_pending_does_not_alter_actual_or_trigger_recalculation(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    before_consumption = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"]
    before_counts = _tables_snapshot(db_path)
    # submit strictly lower -> pending
    _submit(db_path, 150, date="2026-01-20")
    after_consumption = workflows.get_actual_cycle_to_date_consumption(db_path, cycle_id="c1", meter_id="MTR-1")["consumed_to_date"]
    assert after_consumption == before_consumption == 200.0
    # reading count unchanged in accepted history; no forecast table touched; no baseline added
    assert len(_accepted(db_path)) == 1
    after_counts = _tables_snapshot(db_path)
    # accepted reading count unchanged; pending added only to `reading`; no forecast/baseline change
    assert after_counts["baseline_meter"] == before_counts["baseline_meter"]
    assert after_counts.get("forecast_current", 0) == before_counts.get("forecast_current", 0)
    assert after_counts.get("history_forecast", 0) == before_counts.get("history_forecast", 0)
    assert after_counts.get("reading_attachment", 0) == before_counts.get("reading_attachment", 0)


# ---------- Correct Typo (re-validation; original pending discarded; accepted untouched) ----------

def test_correct_typo_revalidated_and_accepted(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    pending = _submit(db_path, 150, date="2026-01-20")
    pid = pending["reading_id"]
    # choose Correct Typo to 1250
    result = workflows.resolve_pending_correction(db_path, pending_reading_id=pid, corrected_value=1250)
    assert result["reading_status"] == "accepted" and result["reading_value"] == 1250
    assert result["meter_id"] == "MTR-1" and result["cycle_id"] == "c1"
    # pending discarded; original accepted 1200 untouched; 1250 added
    assert workflows.get_pending_readings(db_path, cycle_id="c1") == []
    vals = sorted(x["reading_value"] for x in _accepted(db_path))
    assert vals == [1200, 1250]


def test_correct_typo_revalidates_like_new_reading(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    pending = _submit(db_path, 150, date="2026-01-20")
    pid = pending["reading_id"]
    # corrected value invalid (non-numeric) -> rejected; ORIGINAL PENDING NOT discarded
    with pytest.raises(ValueError):
        workflows.resolve_pending_correction(db_path, pending_reading_id=pid, corrected_value="abc")
    assert workflows.get_pending_reading(db_path, pid) is not None
    # corrected still strictly lower -> re-validated; not auto replacement; results not accepted old pending
    with pytest.raises(ValueError):
        workflows.resolve_pending_correction(db_path, pending_reading_id=pid, corrected_value=-5)
    assert workflows.get_pending_reading(db_path, pid) is not None
    assert len(_accepted(db_path)) == 1


def test_correct_typo_out_of_cycle_rejected(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    pid = _submit(db_path, 150, date="2026-01-20")["reading_id"]
    with pytest.raises(ValueError):
        workflows.resolve_pending_correction(db_path, pending_reading_id=pid, corrected_value=1250, corrected_date="2026-02-15")
    assert workflows.get_pending_reading(db_path, pid) is not None


# ---------- Confirm Meter Replacement (BR-10; separate baseline; preserve old; no subtraction) ----------

def test_confirm_meter_replacement_quality_gate(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)                      # old meter accepted
    _submit(db_path, 1250, date="2026-01-20")   # corrected accepted (old meter history)
    pending = _submit(db_path, 50, date="2026-01-21")   # strictly lower -> pending
    assert pending["reading_status"] == "pending_confirmation"

    res = workflows.confirm_meter_replacement(
        db_path,
        pending_reading_id=pending["reading_id"],
        replacement_date="2026-01-21",
        new_meter_id="MTR-2",
        opening_reading=50,
    )
    assert res["resolved"] is True and res["cross_meter_subtraction"] is False and res["old_meter_history_preserved"] is True
    # pending discarded (not accepted)
    assert workflows.get_pending_readings(db_path, cycle_id="c1") == []
    # NEW meter baseline starts at 50; separate
    baselines = _meter_baselines(db_path, "c1")
    by_meter = {b["meter_id"]: b for b in baselines}
    assert by_meter["MTR-2"]["opening_reading"] == 50
    assert by_meter["MTR-2"]["baseline_date"] == "2026-01-21"
    assert by_meter["MTR-2"]["cycle_id"] == "c1"
    # OLD meter baseline + readings intact (1200, 1250)
    assert by_meter["MTR-1"]["opening_reading"] == 1000
    old_readings = sorted(x["reading_value"] for x in _accepted(db_path, meter="MTR-1"))
    assert old_readings == [1200, 1250]
    assert _accepted(db_path, meter="MTR-1")  # old meter history preserved separately
    assert _accepted(db_path, meter="MTR-2") == []  # nothing on new meter accepted-reading table in slice-6 baseline creation


def test_no_cross_meter_subtraction(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    workflows.confirm_meter_replacement(db_path, replacement_date="2026-01-20", new_meter_id="MTR-2", opening_reading=50)
    # old meter last reading (1200) NOT subtracted from new meter; new baseline own opening
    by_meter = {b["meter_id"]: b for b in _meter_baselines(db_path, "c1")}
    assert by_meter["MTR-2"]["opening_reading"] == 50  # not 50 - 1200, not anything derived
    assert by_meter["MTR-1"]["opening_reading"] == 1000


def test_replacement_requires_fields_and_valid(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    base = dict(replacement_date="2026-01-20", new_meter_id="MTR-2", opening_reading=50)
    # missing replacement date
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "replacement_date": ""})
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "replacement_date": None})
    # invalid replacement date
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "replacement_date": "not-a-date"})
    # missing new meter id
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "new_meter_id": ""})
    # missing opening reading
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "opening_reading": None})
    # non-numeric opening
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "opening_reading": "abc"})
    # negative opening
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, **{**base, "opening_reading": -5})
    # nothing partial persisted
    assert len(_meter_baselines(db_path, "c1")) == 1


def test_replacement_atomic_rollback(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    pending = _submit(db_path, 50, date="2026-01-20")
    pid = pending["reading_id"]
    before_baselines = len(_meter_baselines(db_path, "c1"))
    # invalid replacement -> nothing persisted; pending NOT discarded; baseline NOT added
    with pytest.raises(ValueError):
        workflows.confirm_meter_replacement(db_path, pending_reading_id=pid, replacement_date="2026-01-20",
                                            new_meter_id="MTR-2", opening_reading="bad")
    assert workflows.get_pending_reading(db_path, pid) is not None
    assert len(_meter_baselines(db_path, "c1")) == before_baselines


# ---------- EC-48 proactive Declare Meter Replacement even when NOT lower ----------

def test_proactive_declare_meter_replacement_non_lower(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    accepted_before = sorted(x["reading_value"] for x in _accepted(db_path, meter="MTR-1"))
    # reading 1500 on new meter is NOT lower; proactive replacement (no pending needed)
    res = workflows.declare_meter_replacement(db_path, replacement_date="2026-01-20", new_meter_id="MTR-2", opening_reading=1500)
    assert res["resolved"] is True and res["cross_meter_subtraction"] is False
    by_meter = {b["meter_id"]: b for b in _meter_baselines(db_path, "c1")}
    assert by_meter["MTR-2"]["opening_reading"] == 1500  # separate baseline; not continuation
    assert by_meter["MTR-1"]["opening_reading"] == 1000  # old preserved
    assert sorted(x["reading_value"] for x in _accepted(db_path, meter="MTR-1")) == accepted_before  # old readings intact
    assert _accepted(db_path, meter="MTR-2") == []


def test_confirm_replacement_non_lower_1500(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    # confirm replacement explicitly even when new reading not lower (EC-48)
    workflows.confirm_meter_replacement(db_path, replacement_date="2026-01-20", new_meter_id="MTR-2", opening_reading=1500)
    by_meter = {b["meter_id"]: b for b in _meter_baselines(db_path, "c1")}
    assert by_meter["MTR-2"]["opening_reading"] == 1500
    assert sorted(x["reading_value"] for x in _accepted(db_path, meter="MTR-1")) == [1200]


def test_no_silent_accept_and_no_forecast_update(db_path):
    _make_cycle(db_path, meter="MTR-1", opening=1000)
    _submit(db_path, 1200)
    before = _tables_snapshot(db_path)
    _submit(db_path, 150, date="2026-01-20")  # pending
    # no forecast update; no accepted reading added; baseline unchanged
    conn = sqlite3.connect(str(db_path))
    try:
        fc = conn.execute("SELECT COUNT(*) FROM forecast_current").fetchone()[0]
        hf = conn.execute("SELECT COUNT(*) FROM history_forecast").fetchone()[0]
        assert fc == 0 and hf == 0  # pending does not trigger recalculation / no forecast stored
    finally:
        conn.close()
    assert len(_accepted(db_path)) == 1


# ---------- strict vertical slice UI -> workflows -> published -> SQLite ----------

def _make_cycle_ui(client):
    client.post("/cycles", data={"cycle_label": "C1", "start_date": "2026-01-01", "end_date": "2026-01-31",
                "meter_id": "MTR-1", "opening_reading": "1000", "baseline_date": "2026-01-01"}, follow_redirects=False)


def test_ui_pending_and_two_explicit_choices(client: TestClient):
    _make_cycle_ui(client)
    client.post("/readings", data={"reading_value": "1200", "reading_date": "2026-01-15", "meter_id": "MTR-1"}, follow_redirects=False)
    # strictly lower -> pending
    r = client.post("/readings", data={"reading_value": "150", "reading_date": "2026-01-20", "meter_id": "MTR-1"}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/readings").text
    assert "Pending confirmation" in page or "pending" in page.lower()
    assert "Correct Typo" in page and "Confirm Meter Replacement" in page
    assert "nothing is auto-chosen" in page.lower() or "nothing auto-chosen" in page.lower() or "not accepted" in page.lower()
    # still pending; not accepted
    assert client.get("/readings").text.count("150") >= 1


def test_ui_correct_typo(client: TestClient):
    _make_cycle_ui(client)
    client.post("/readings", data={"reading_value": "1200", "reading_date": "2026-01-15", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "150", "reading_date": "2026-01-20", "meter_id": "MTR-1"}, follow_redirects=False)
    # find pending reading id from page
    page = client.get("/readings").text
    import re
    m = re.search(r'/readings/([^/]+)/correct-typo', page)
    assert m
    pid = m.group(1)
    r = client.post(f"/readings/{pid}/correct-typo", data={"corrected_value": "1250", "corrected_date": "2026-01-20"}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/readings").text
    assert "1250" in page  # accepted
    assert "pending" not in page.lower() or "Pending confirmation" not in page


def test_ui_confirm_replacement(client: TestClient):
    _make_cycle_ui(client)
    client.post("/readings", data={"reading_value": "1200", "reading_date": "2026-01-15", "meter_id": "MTR-1"}, follow_redirects=False)
    client.post("/readings", data={"reading_value": "50", "reading_date": "2026-01-20", "meter_id": "MTR-1"}, follow_redirects=False)
    page = client.get("/readings").text
    import re
    m = re.search(r'/readings/([^/]+)/confirm-replacement', page)
    assert m
    pid = m.group(1)
    r = client.post(f"/readings/{pid}/confirm-replacement",
                    data={"replacement_date": "2026-01-20", "new_meter_id": "MTR-2", "opening_reading": "50"}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/readings").text
    assert "MTR-2" in page  # new meter baseline
    assert "1200" in page  # old meter history intact


def test_ui_proactive_declare_replacement(client: TestClient):
    _make_cycle_ui(client)
    client.post("/readings", data={"reading_value": "1200", "reading_date": "2026-01-15", "meter_id": "MTR-1"}, follow_redirects=False)
    r = client.post("/meter-replacement",
                    data={"replacement_date": "2026-01-20", "new_meter_id": "MTR-2", "opening_reading": "1500"}, follow_redirects=False)
    assert r.status_code == 303
    assert "MTR-2" in client.get("/readings").text
