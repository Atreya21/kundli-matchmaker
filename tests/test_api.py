"""Integration tests for FastAPI endpoints, empty DB startup, registration, timeframe search, and filtered matching."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.app import app
from api.database import Base, get_db


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_kundli.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_empty_db_on_start(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["registered_users"] == 0

    users_resp = client.get("/users")
    assert users_resp.status_code == 200
    assert users_resp.json() == []


def test_registration_timeframe_search_and_filtered_matching(client):
    # 1. Register seeker (male, born 1994-04-12 08:20 in Delhi)
    seeker_payload = {
        "full_name": "Aarav Sharma",
        "email": "aarav@example.com",
        "gender": "male",
        "birth": {
            "birth_datetime_local": "1994-04-12T08:20:00",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone_name": "Asia/Kolkata",
            "place_name": "New Delhi",
        },
        "height_cm": 178,
        "city": "Bengaluru",
        "state": "Karnataka",
        "religion": "Hindu",
        "diet": "Vegetarian",
        "education": "B.Tech",
        "profession": "Software Engineer",
        "annual_income_lpa": 28.0,
    }
    r1 = client.post("/users/register", json=seeker_payload)
    assert r1.status_code == 201
    seeker_id = r1.json()["profile"]["id"]

    # Duplicate email returns 409
    r_dup = client.post("/users/register", json=seeker_payload)
    assert r_dup.status_code == 409

    # 2. Run timeframe search for seeker to discover an optimal birth window
    tf_resp = client.post(
        "/timeframe/search",
        json={
            "birth": seeker_payload["birth"],
            "user_gender": "male",
            "min_age": 24,
            "max_age": 27,
            "min_guna_score": 25.0,
            "require_manglik_match": False,
            "max_windows": 5,
            "reference_date": "2025-01-01",
        },
    )
    assert tf_resp.status_code == 200
    top_window = tf_resp.json()["top_windows"][0]
    best_birth_dt = top_window["start_local"]

    # 3. Register two female candidates:
    #    - Candidate A born inside the optimal window, Vegetarian in Bengaluru
    #    - Candidate B born outside/different preferences, Non-Vegetarian in Mumbai
    cand_a = {
        "full_name": "Ananya Iyer",
        "email": "ananya@example.com",
        "gender": "female",
        "birth": {
            "birth_datetime_local": best_birth_dt,
            "latitude": 12.9716,
            "longitude": 77.5946,
            "timezone_name": "Asia/Kolkata",
            "place_name": "Bengaluru",
        },
        "height_cm": 165,
        "city": "Bengaluru",
        "state": "Karnataka",
        "religion": "Hindu",
        "diet": "Vegetarian",
        "education": "MBA",
        "profession": "Product Manager",
        "annual_income_lpa": 24.0,
    }
    cand_b = {
        "full_name": "Riya Verma",
        "email": "riya@example.com",
        "gender": "female",
        "birth": {
            "birth_datetime_local": "1997-08-05T16:10:00",
            "latitude": 19.0760,
            "longitude": 72.8777,
            "timezone_name": "Asia/Kolkata",
            "place_name": "Mumbai",
        },
        "height_cm": 158,
        "city": "Mumbai",
        "state": "Maharashtra",
        "religion": "Hindu",
        "diet": "Non-Vegetarian",
        "education": "M.Sc",
        "profession": "Data Scientist",
        "annual_income_lpa": 18.0,
    }
    assert client.post("/users/register", json=cand_a).status_code == 201
    assert client.post("/users/register", json=cand_b).status_code == 201

    # 4. Find matches with preference filters (Bengaluru + Vegetarian + height >= 160)
    match_resp = client.post(
        f"/matches/find/{seeker_id}",
        json={
            "cities": ["Bengaluru"],
            "diets": ["Vegetarian"],
            "min_height_cm": 160,
            "min_guna_score": 20.0,
            "manglik_mode": "ignore",
        },
    )
    assert match_resp.status_code == 200
    body = match_resp.json()
    assert body["total_matches_returned"] == 1
    assert body["matches"][0]["partner"]["full_name"] == "Ananya Iyer"
    assert body["matches"][0]["ashtakoota"]["effective_total"] >= 25.0

    # 5. Direct user-to-user compare endpoint
    cmp_resp = client.post(
        "/matches/kundli-compare",
        json={"user_id_a": seeker_id, "user_id_b": 2},
    )
    assert cmp_resp.status_code == 200
    assert cmp_resp.json()["ashtakoota"]["effective_total"] >= 25.0
