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


def test_private_personal_matches_and_chat(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from api.database import Base, get_db

    db_path = tmp_path / "chat_test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            r1 = client.post("/users/register", json={
                "full_name": "Riya Sen",
                "email": "riya@example.com",
                "pin": "1111",
                "photos": ["data:image/jpeg;base64,demo1"],
                "gender": "female",
                "birth": {"birth_datetime_local": "1999-05-15T10:30:00", "latitude": 22.5726, "longitude": 88.3639, "timezone_name": "Asia/Kolkata"},
            })
            assert r1.status_code == 201
            riya_id = r1.json()["profile"]["id"]

            r2 = client.post("/users/register", json={
                "full_name": "Aarav Roy",
                "email": "aarav@example.com",
                "pin": "2222",
                "gender": "male",
                "birth": {"birth_datetime_local": "1997-08-20T14:15:00", "latitude": 28.6139, "longitude": 77.2090, "timezone_name": "Asia/Kolkata"},
            })
            assert r2.status_code == 201
            aarav_id = r2.json()["profile"]["id"]

            # Wrong PIN rejected
            bad = client.post("/matches/find/me", json={"email": "aarav@example.com", "pin": "9999", "min_guna_score": 0})
            assert bad.status_code == 401

            # Right PIN returns only Aarav's matches with Riya's email masked & photo included
            ok = client.post("/matches/find/me", json={"email": "aarav@example.com", "pin": "2222", "min_guna_score": 0, "manglik_mode": "ignore"})
            assert ok.status_code == 200
            matches = ok.json()["matches"]
            assert len(matches) == 1
            assert matches[0]["partner"]["full_name"] == "Riya Sen"
            assert matches[0]["partner"]["email"] == "private"
            assert matches[0]["photos"] == ["data:image/jpeg;base64,demo1"]
            assert matches[0]["is_mutual"] is False

            # Chat blocked until BOTH express interest
            blocked = client.post("/chat/send", json={"email": "aarav@example.com", "pin": "2222", "receiver_id": riya_id, "body": "Hi!"})
            assert blocked.status_code == 403

            i1 = client.post("/matches/interest", json={"email": "aarav@example.com", "pin": "2222", "target_user_id": riya_id})
            assert i1.status_code == 200 and i1.json()["mutual"] is False

            # Still blocked after only one side likes
            blocked2 = client.post("/chat/send", json={"email": "aarav@example.com", "pin": "2222", "receiver_id": riya_id, "body": "Hi!"})
            assert blocked2.status_code == 403

            # Riya accepts -> mutual unlocked!
            i2 = client.post("/matches/interest", json={"email": "riya@example.com", "pin": "1111", "target_user_id": aarav_id})
            assert i2.status_code == 200 and i2.json()["mutual"] is True

            msg = client.post("/chat/send", json={"email": "aarav@example.com", "pin": "2222", "receiver_id": riya_id, "body": "Hi Riya, our Ashtakoota score looks great!"})
            assert msg.status_code == 201
            thread = client.get(f"/chat/thread/{riya_id}", params={"email": "aarav@example.com", "pin": "2222"})
            assert thread.status_code == 200
            assert len(thread.json()) == 1
            assert thread.json()[0]["sender_name"] == "Aarav Roy"

            # Demographic filters
            r1_miss = client.post("/matches/find/me", json={
                "email": "aarav@example.com", "pin": "2222", "min_guna_score": 0, "manglik_mode": "ignore",
                "cities": ["Mumbai"]
            })
            assert r1_miss.status_code == 200 and len(r1_miss.json()["matches"]) == 0

            # OTP PIN reset
            otp_resp = client.post("/auth/request-reset", json={"email": "aarav@example.com"})
            assert otp_resp.status_code == 200
            otp = otp_resp.json()["dev_otp"]
            rst = client.post("/auth/reset-pin", json={"email": "aarav@example.com", "otp": otp, "new_pin": "3333"})
            assert rst.status_code == 200
            assert client.post("/matches/find/me", json={"email": "aarav@example.com", "pin": "3333", "min_guna_score": 0, "manglik_mode": "ignore"}).status_code == 200

            # Block removes match and locks chat
            blk = client.post("/matches/block", json={"email": "aarav@example.com", "pin": "3333", "target_user_id": riya_id})
            assert blk.status_code == 200
            assert len(client.post("/matches/find/me", json={"email": "aarav@example.com", "pin": "3333", "min_guna_score": 0, "manglik_mode": "ignore"}).json()["matches"]) == 0
            assert client.post("/chat/send", json={"email": "aarav@example.com", "pin": "3333", "receiver_id": riya_id, "body": "Blocked?"}).status_code == 403

            # Delete account
            d = client.post("/users/delete/me", json={"email": "aarav@example.com", "pin": "3333"})
            assert d.status_code == 200
            assert client.post("/matches/find/me", json={"email": "aarav@example.com", "pin": "3333"}).status_code == 401
    finally:
        app.dependency_overrides.clear()
