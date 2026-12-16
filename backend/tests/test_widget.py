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
    assert d["litter"]["today"] >= 0 and d["litter"]["last"].endswith("Z")
    assert 11 < d["weight_lbs"] < 12
    assert {"food", "water", "alerts", "photo"} <= d.keys()
    assert c.get("/api/widget/Nobody").status_code == 404
    assert c.get("/api/widget/Guava/photo").status_code in (200, 404)   # open, not 401
    # Only GETs under /api/widget are open; the rest still needs the passcode.
    assert c.get("/api/pets").status_code == 401
    assert c.post("/api/widget/Guava").status_code == 401
    main._failures.clear()
