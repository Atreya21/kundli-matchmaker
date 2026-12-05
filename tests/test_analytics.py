from fastapi.testclient import TestClient

from api.app import app
from kundli_engine.analytics import compute_exact_pada_distribution


def test_exact_pada_distribution_invariants():
    d = compute_exact_pada_distribution(allow_dosha_cancellations=True)
    assert d["total_pada_pairs"] == 11664
    assert 20.0 <= d["mean_effective_score"] <= 26.0
    assert abs(d["nadi_dosha_rate"] - 1.0 / 3.0) < 1e-4
    assert abs(sum(h["probability"] for h in d["histogram"]) - 1.0) < 1e-3


def test_frontend_and_analytics_endpoints():
    with TestClient(app) as client:
        home = client.get("/")
        assert home.status_code == 200
        assert "Kundli Matchmaker" in home.text

        stats = client.get("/analytics/ashtakoota-distribution")
        assert stats.status_code == 200
        payload = stats.json()
        assert payload["total_pada_pairs"] == 11664
