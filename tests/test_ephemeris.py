"""Tests for sidereal Kundli, Panchang, and Manglik analysis."""

from datetime import datetime

from kundli_engine.ephemeris import generate_kundli, generate_panchang
from kundli_engine.models import BirthDetails


def test_generate_kundli_delhi_chart_invariants():
    birth = BirthDetails(
        birth_datetime_local=datetime(1995, 5, 15, 10, 30),
        latitude=28.6139,
        longitude=77.2090,
        timezone_name="Asia/Kolkata",
        place_name="New Delhi",
    )
    chart = generate_kundli(birth)

    # Lahiri ayanamsha around 1995 should be ~23.79 degrees
    assert 23.7 < chart.ayanamsha_deg < 23.9
    assert set(chart.planets.keys()) == {
        "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"
    }
    # Ketu must be exactly 180 deg opposite Rahu
    rahu_lon = chart.planets["Rahu"].longitude
    ketu_lon = chart.planets["Ketu"].longitude
    diff = abs(((ketu_lon - rahu_lon) % 360.0) - 180.0)
    assert diff < 1e-4

    # Moon invariants
    assert 0 <= chart.moon_rashi_idx <= 11
    assert 0 <= chart.moon_nakshatra_idx <= 26
    assert 1 <= chart.moon_pada <= 4
    assert 0.0 < chart.dasha_balance_years <= 20.0
    assert chart.panchang.vara == "Monday"


def test_panchang_tithi_and_nakshatra():
    # 2024-01-01 00:00 UTC
    dt_utc = datetime(2024, 1, 1, 0, 0)
    p = generate_panchang(dt_utc)
    assert 1 <= p.tithi_idx <= 30
    assert 0 <= p.nakshatra_idx <= 26
    assert 1 <= p.pada <= 4
    assert 1 <= p.yoga_idx <= 27
    assert p.paksha in ("Shukla", "Krishna")
