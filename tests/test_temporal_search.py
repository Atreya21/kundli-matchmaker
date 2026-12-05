"""Tests for Reverse Timeframe Compatibility Engine."""

from datetime import date, datetime, timedelta

from kundli_engine.ephemeris import generate_kundli
from kundli_engine.matcher import match_kundlis
from kundli_engine.models import BirthDetails
from kundli_engine.temporal_search import search_compatible_timeframes


def test_timeframe_search_matches_direct_kundli_computation():
    user_birth = BirthDetails(
        birth_datetime_local=datetime(1994, 4, 12, 8, 20),
        latitude=28.6139,
        longitude=77.2090,
        timezone_name="Asia/Kolkata",
        place_name="New Delhi",
    )
    resp = search_compatible_timeframes(
        user_birth=user_birth,
        user_gender="male",
        min_age=25,
        max_age=27,
        min_guna_score=28.0,
        require_manglik_match=False,
        include_intraday_lagna_windows=True,
        max_windows=10,
        reference_date=date(2025, 1, 1),
    )

    assert resp.timeframe_start == date(1998, 1, 1)
    assert resp.timeframe_end == date(2000, 1, 1)
    assert len(resp.ideal_moon_profiles) > 0
    assert len(resp.top_windows) > 0
    assert len(resp.monthly_heatmap) > 0

    user_chart = generate_kundli(user_birth)

    # Verify that the midpoint of the top window reproduces the exact Moon-based Ashtakoota score
    top = resp.top_windows[0]
    assert top.ashtakoota.effective_total >= 28.0
    assert top.duration_hours > 0.0

    mid_local = top.start_local + timedelta(seconds=(top.end_local - top.start_local).total_seconds() / 2.0)
    partner_birth = BirthDetails(
        birth_datetime_local=mid_local,
        latitude=user_birth.latitude,
        longitude=user_birth.longitude,
        timezone_name=user_birth.timezone_name,
    )
    partner_chart = generate_kundli(partner_birth)
    direct = match_kundlis(user_chart, partner_chart, gender_a="male", gender_b="female")

    assert direct.effective_total == top.ashtakoota.effective_total
    assert partner_chart.moon_nakshatra_name == top.partner_moon_nakshatra
    assert partner_chart.moon_rashi_name == top.partner_moon_rashi
