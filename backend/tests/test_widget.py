from fastapi.testclient import TestClient
import main
from tests.test_api import seed


def test_widget_summary(monkeypatch):
    seed()
    main._widget_cache.clear()
    monkeypatch.setenv("DASHBOARD_PASSCODE", "lychee123")
    c = TestClient(main.app)
    r = c.get("/api/widget/lychee")
    assert r.status_code == 200, r.text            # open without the passcode
    d = r.json()
    assert d["cat"] == "Lychee"
    assert d["status"] in ("ok", "warning", "critical")
    assert set(d["checks"]) == {"litter", "eating", "water", "weight"}
    for k, chk in d["checks"].items():
        assert chk["level"] in ("ok", "warning", "critical", "unknown"), (k, chk)
        assert chk["word"] and chk["detail"]
    assert 11 < d["checks"]["weight"]["lbs"] < 12
    assert d["headline"]
    assert c.get("/api/widget/Nobody").status_code == 404
    assert c.get("/api/widget/Guava/photo").status_code in (200, 404)   # open, not 401
    # Only GETs under /api/widget are open; the rest still needs the passcode.
    assert c.get("/api/pets").status_code == 401
    assert c.post("/api/widget/Guava").status_code == 401
    main._failures.clear()


def test_widget_checks_mapping():
    ins = {"cats": [{"cat": "Guava", "vitals": {
        "urine": {"value": 6.5}, "stool": {"value": 0.4},
        "water": {"value": 160, "baseline": 100}, "eating": {"value": 12, "baseline": 13},
        "weight": {"value": 9.0, "baseline": 9.4, "change_pct": -4.3}},
        "findings": [
            {"id": "urine", "level": "watch", "title": "Guava is peeing more often than usual"},
            {"id": "eating", "level": "good", "title": "Guava is eating normally"},
            {"id": "water", "level": "watch", "title": "Guava is drinking more than usual"},
            {"id": "weight", "level": "watch", "title": "Guava's weight is drifting down"}]}]}
    ch = main._widget_checks(ins, "Guava")
    assert ch["litter"]["level"] == "warning" and ch["litter"]["word"] == "Unusual"
    assert ch["eating"]["level"] == "ok" and ch["eating"]["word"] == "Normal"
    assert ch["water"]["word"] == "High" and "up 60%" in ch["water"]["detail"]
    assert ch["litter"]["detail"] == "Pee changed"
    assert ch["weight"]["word"] == "Down 4%" and ch["weight"]["lbs"] == 9.0


def test_widget_devices_and_mislabel():
    seed()
    main._widget_cache.clear()
    d = TestClient(main.app).get("/api/widget/Guava").json()
    dev = d["devices"]
    assert dev is not None and isinstance(dev["ok"], bool) and dev["label"]
    assert dev["ok"] == (dev["label"] == "Devices OK")
    ins = {"cats": [{"cat": "Guava", "vitals": {"urine": {"value": 4.5}, "stool": {"value": 0.3}},
        "findings": [
            {"id": "urine", "level": "good", "title": "Guava's pee frequency is normal"},
            {"id": "stool", "level": "watch", "title": "The robot is logging very little poop for Guava", "mislabel": True}]}]}
    ch = main._widget_checks(ins, "Guava")
    assert ch["litter"]["level"] == "ok" and ch["litter"]["word"] == "Normal"
    main._failures.clear()
