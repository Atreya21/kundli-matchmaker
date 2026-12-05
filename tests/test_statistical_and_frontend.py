from datetime import datetime

from fastapi.testclient import TestClient

from api.app import app
from kundli_engine.ephemeris import generate_kundli
from kundli_engine.models import BirthDetails


def test_drik_panchang_reference_chart_1999_05_15():
    """Verify sidereal Lahiri chart against Drik Panchang (15 May 1999, 10:30 IST, New Delhi)."""
    birth = BirthDetails(
        birth_datetime_local=datetime(1999, 5, 15, 10, 30),
        timezone_name="Asia/Kolkata",
        latitude=28.6139,
        longitude=77.2090,
        place_name="New Delhi",
    )
    chart = generate_kundli(birth)
    assert chart.moon_rashi_name.startswith("Mesha")
    assert chart.moon_nakshatra_name == "Bharani"
    assert chart.moon_pada == 4
    assert chart.planets["Sun"].rashi_name.startswith("Vrishabha")
    assert chart.panchang.tithi_name == "Amavasya"
    assert chart.panchang.paksha == "Krishna"


def test_frontend_and_statistical_study_endpoints():
    with TestClient(app) as client:
        res_ui = client.get("/")
        assert res_ui.status_code == 200
        assert "Kundli Matchmaker" in res_ui.text

        res_stats = client.get("/stats/ashtakoot-distribution")
        assert res_stats.status_code == 200
        payload = res_stats.json()
        assert payload["exact_108x108_with_cancellations"]["n_pairs"] == 11664
        assert payload["swisseph_cohort_with_cancellations"]["n_pairs"] == 3000
