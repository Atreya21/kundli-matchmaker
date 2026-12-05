"""Tests for Ashtakoota 36-point Guna Milan, Dosha cancellations, and Manglik checks."""

from datetime import datetime

from kundli_engine.ephemeris import generate_kundli
from kundli_engine.matcher import match_kundlis, score_moon_compatibility
from kundli_engine.models import BirthDetails, ManglikAnalysis


def test_same_moon_longitude_nadi_dosha():
    # Ashwini (0 deg..13.33 deg) in Mesha
    res = score_moon_compatibility(bride_moon_lon=5.0, groom_moon_lon=6.0)
    assert res.nadi_dosha is True
    assert res.nadi_dosha_cancelled is False
    assert res.bhakoot_dosha is False
    # Varna(1)+Vashya(2)+Tara(3)+Yoni(4)+Maitri(5)+Gana(6)+Bhakoot(7)+Nadi(0) = 28
    assert res.raw_total == 28.0
    assert res.effective_total == 28.0


def test_nadi_dosha_cancellation_same_rashi_different_nakshatra():
    # Mesha has Ashwini (Adi Nadi, 5 deg) and Bharani (Madhya Nadi, 20 deg) -> different Nadi
    # Take Krittika pada 1 (Mesha, 28 deg -> Antya Nadi) vs Ashwini (Mesha, 5 deg -> Adi Nadi) -> different Nadi
    # Take Rohini (Vrishabha 12 deg -> Antya Nadi) vs Krittika pada 2 (Vrishabha 28 deg? Krittika ends at 40 deg = Vrishabha 10)
    # Wait: Rohini (40..53.33) = Antya, Mrigashira (53.33..60) = Madhya.
    # Let's test same Nakshatra, different Rashi: Krittika pada 1 (Mesha 28 deg) vs Krittika pada 2 (Vrishabha 32 deg)
    res = score_moon_compatibility(bride_moon_lon=28.0, groom_moon_lon=32.0)
    assert res.nadi_dosha is True
    assert res.nadi_dosha_cancelled is True
    assert res.effective_total > res.raw_total


def test_bhakoot_dosha_cancellation_by_graha_maitri():
    # Mesha (0, lord Mars) and Vrishchika (7, lord Mars) -> 6/8 Bhakoot Dosha, same lord Mars -> Maitri 5 -> cancelled!
    # Mesha Ashwini (5 deg, Adi Nadi) vs Vrishchika Anuradha (218 deg -> 218/13.333=16.35 -> Anuradha, Madhya Nadi)
    res = score_moon_compatibility(bride_moon_lon=5.0, groom_moon_lon=218.0, allow_dosha_cancellations=True)
    assert res.bhakoot_dosha is True
    assert res.bhakoot_dosha_cancelled is True
    bhakoot = next(k for k in res.kootas if k.name == "Bhakoot")
    assert bhakoot.raw_points == 0.0
    assert bhakoot.effective_points == 7.0


def test_manglik_mutual_cancellation():
    m1 = ManglikAnalysis(
        is_manglik_lagna=True, is_manglik_moon=False, is_manglik_venus=False,
        mars_house_from_lagna=7, mars_house_from_moon=3, mars_house_from_venus=5,
        mars_rashi_idx=2, severity="moderate", self_cancellation_reasons=[], effective_manglik=True,
    )
    m2 = ManglikAnalysis(
        is_manglik_lagna=True, is_manglik_moon=False, is_manglik_venus=False,
        mars_house_from_lagna=4, mars_house_from_moon=6, mars_house_from_venus=10,
        mars_rashi_idx=5, severity="moderate", self_cancellation_reasons=[], effective_manglik=True,
    )
    res = score_moon_compatibility(5.0, 100.0, bride_manglik=m1, groom_manglik=m2)
    assert res.manglik_compatible is True
    assert "Mutual Manglik" in res.manglik_note


def test_full_kundli_match_runs():
    a = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(1994, 8, 20, 9, 15),
        latitude=19.0760, longitude=72.8777, timezone_name="Asia/Kolkata",
    ))
    b = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(1996, 11, 10, 14, 45),
        latitude=12.9716, longitude=77.5946, timezone_name="Asia/Kolkata",
    ))
    res = match_kundlis(a, b, gender_a="male", gender_b="female")
    assert 0.0 <= res.effective_total <= 36.0
    assert len(res.kootas) == 8


def test_astrotalk_benchmark_24_5():
    girl = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(2005, 1, 14, 12, 0),
        latitude=23.9102, longitude=87.5269, timezone_name="Asia/Kolkata",
    ))
    boy = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(2005, 4, 24, 13, 44),
        latitude=28.6139, longitude=77.2090, timezone_name="Asia/Kolkata",
    ))
    res = match_kundlis(girl, boy, gender_a="female", gender_b="male")
    by_name = {k.name: k.raw_points for k in res.kootas}
    assert by_name == {
        "Varna": 1.0,
        "Vashya": 2.0,
        "Tara": 1.5,
        "Yoni": 1.0,
        "Graha Maitri": 5.0,
        "Gana": 6.0,
        "Bhakoot": 0.0,
        "Nadi": 8.0,
    }
    assert res.raw_total == 24.5


def test_astrotalk_benchmark_19_0_rakshasa_deva():
    girl = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(2005, 1, 14, 2, 0),
        latitude=23.9102, longitude=87.5269, timezone_name="Asia/Kolkata",
    ))
    boy = generate_kundli(BirthDetails(
        birth_datetime_local=datetime(2005, 4, 24, 13, 43),
        latitude=22.5726, longitude=88.3639, timezone_name="Asia/Kolkata",
    ))
    res = match_kundlis(girl, boy, gender_a="female", gender_b="male")
    by_name = {k.name: k.raw_points for k in res.kootas}
    assert by_name == {
        "Varna": 1.0,
        "Vashya": 2.0,
        "Tara": 3.0,
        "Yoni": 0.0,
        "Graha Maitri": 5.0,
        "Gana": 0.0,
        "Bhakoot": 0.0,
        "Nadi": 8.0,
    }
    assert res.raw_total == 19.0


