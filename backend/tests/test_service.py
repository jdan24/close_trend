from fastapi.testclient import TestClient

from app.main import app
from app.mock import MockProvider
from app.models import AverageSpec, StudyRequest
from app.service import averaging_days, run_study

client = TestClient(app)


def _req(**overrides):
    base = dict(
        symbols=["TYU6", "FVU6"],
        benchmark_time="15:00",
        timezone="America/New_York",
        lookback_seconds=300,
        bucket_seconds=10,
        single_day="2026-06-08",
        average=AverageSpec(mode="last_n", n=10),
    )
    base.update(overrides)
    return StudyRequest(**base)


def test_averaging_days_last_n_are_weekdays():
    days = averaging_days(_req(single_day="2026-06-08", average=AverageSpec(n=5)))
    assert len(days) == 5
    assert all(d.weekday() < 5 for d in days)
    assert max(days).isoformat() == "2026-06-08"  # anchored, inclusive


def test_run_study_mock_shape_and_drift():
    data = run_study(MockProvider(), _req())
    assert data["mode"] == "mock"
    assert len(data["results"]) == 2
    r = data["results"][0]
    for key in (
        "single_day_series", "volume_buckets", "average_series",
        "average_volume", "stats", "weekday_stats", "day_breakdown",
    ):
        assert key in r
    assert r["stats"]["n_days"] > 0
    # Synthetic process has an upward drift baked in.
    assert r["stats"]["net_ticks"] > 0
    assert len(r["weekday_stats"]) == 5


def test_health_endpoint_mock(monkeypatch):
    monkeypatch.setenv("CLOSE_TREND_MOCK", "1")
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["mode"] == "mock"


def test_study_endpoint_mock(monkeypatch):
    monkeypatch.setenv("CLOSE_TREND_MOCK", "1")
    resp = client.post("/api/study", json=_req().model_dump())
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "mock"
    assert len(body["results"]) == 2


def test_contracts_endpoint():
    resp = client.get("/api/contracts")
    assert resp.status_code == 200
    assert len(resp.json()["default_symbols"]) == 6
