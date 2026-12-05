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

        # Verify exact frontend payloads for all 3 interactive endpoints
        birth_a = {
            "birth_datetime_local": "1999-05-15T10:30:00",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone_name": "Asia/Kolkata",
        }
        res_gen = client.post("/kundli/generate", json={"birth": birth_a})
        assert res_gen.status_code == 200
        assert res_gen.json()["kundli"]["moon_nakshatra_name"] == "Bharani"

        res_cmp = client.post(
            "/matches/kundli-compare",
            json={
                "birth_a": birth_a,
                "gender_a": "female",
                "birth_b": {
                    "birth_datetime_local": "1997-08-20T14:15:00",
                    "latitude": 22.5726,
                    "longitude": 88.3639,
                    "timezone_name": "Asia/Kolkata",
                },
                "gender_b": "male",
                "allow_dosha_cancellations": True,
            },
        )
        assert res_cmp.status_code == 200
        assert res_cmp.json()["ashtakoota"]["effective_total"] >= 0

        res_tf = client.post(
            "/timeframe/search",
            json={
                "birth": birth_a,
                "user_gender": "male",
                "custom_start_date": "1999-01-01",
                "custom_end_date": "1999-02-15",
                "min_guna_score": 24.0,
                "max_windows": 10,
                "include_intraday_lagna_windows": True,
            },
        )
        assert res_tf.status_code == 200
        tf_data = res_tf.json()
        assert tf_data["total_days_scanned"] >= 45
        assert len(tf_data["top_windows"]) > 0
