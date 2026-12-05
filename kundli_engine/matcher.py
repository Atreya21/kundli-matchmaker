"""Ashtakoota (36-point) Guna Milan and Dosha compatibility engine."""

from __future__ import annotations

from typing import List, Optional, Tuple

from .constants import (
    GANA_MATRIX,
    NAKSHATRA_GANA,
    NAKSHATRA_NADI,
    NAKSHATRA_YONI_IDX,
    PLANET_ENEMIES,
    PLANET_FRIENDS,
    RASHI_LORDS,
    RASHI_VARNA,
    VASHYA_MATRIX,
    YONI_MATRIX,
)
from .ephemeris import NAKSHATRA_SPAN, compute_vashya_for_longitude
from .models import AshtakootaResult, KootaScore, KundliChart, ManglikAnalysis

# AstroTalk / odd-count Tara parity treats 3, 5, 7, and 9 as unfavorable directions (1.5 pts each)
_BAD_TARAS = frozenset({3, 5, 7, 9})


def _graha_relation(lord_a: str, lord_b: str) -> str:
    if lord_b in PLANET_FRIENDS[lord_a]:
        return "friend"
    if lord_b in PLANET_ENEMIES[lord_a]:
        return "enemy"
    return "neutral"


def _graha_maitri_score(lord_bride: str, lord_groom: str) -> float:
    if lord_bride == lord_groom:
        return 5.0
    r1 = _graha_relation(lord_bride, lord_groom)
    r2 = _graha_relation(lord_groom, lord_bride)
    pair = frozenset({r1, r2})
    if r1 == "friend" and r2 == "friend":
        return 5.0
    if pair == frozenset({"friend", "neutral"}):
        return 4.0
    if r1 == "neutral" and r2 == "neutral":
        return 3.0
    if pair == frozenset({"friend", "enemy"}):
        return 1.0
    if pair == frozenset({"neutral", "enemy"}):
        return 0.5
    return 0.0


def score_moon_compatibility(
    bride_moon_lon: float,
    groom_moon_lon: float,
    bride_manglik: Optional[ManglikAnalysis] = None,
    groom_manglik: Optional[ManglikAnalysis] = None,
    allow_dosha_cancellations: bool = True,
) -> AshtakootaResult:
    """Compute Ashtakoota (36 Gunas) from two sidereal Moon longitudes and optional Manglik info.

    Shared core routine used by both full Kundli matching and fast temporal sweeps.
    """
    b_lon = bride_moon_lon % 360.0
    g_lon = groom_moon_lon % 360.0

    b_rashi = int(b_lon // 30.0) % 12
    g_rashi = int(g_lon // 30.0) % 12
    b_nak = int(b_lon // NAKSHATRA_SPAN) % 27
    g_nak = int(g_lon // NAKSHATRA_SPAN) % 27

    # 1. Varna (1 pt)
    b_varna_name, b_varna_rank = RASHI_VARNA[b_rashi]
    g_varna_name, g_varna_rank = RASHI_VARNA[g_rashi]
    varna_pts = 1.0 if g_varna_rank >= b_varna_rank else 0.0

    # 2. Vashya (2 pts)
    b_vashya = compute_vashya_for_longitude(b_lon)
    g_vashya = compute_vashya_for_longitude(g_lon)
    vashya_pts = VASHYA_MATRIX[(b_vashya, g_vashya)]

    # 3. Tara (3 pts)
    t_bg = (((g_nak - b_nak) % 27) + 1) % 9 or 9
    t_gb = (((b_nak - g_nak) % 27) + 1) % 9 or 9
    bad_count = int(t_bg in _BAD_TARAS) + int(t_gb in _BAD_TARAS)
    tara_pts = 3.0 if bad_count == 0 else (1.5 if bad_count == 1 else 0.0)

    # 4. Yoni (4 pts)
    b_yoni = NAKSHATRA_YONI_IDX[b_nak]
    g_yoni = NAKSHATRA_YONI_IDX[g_nak]
    yoni_pts = float(YONI_MATRIX[b_yoni][g_yoni])

    # 5. Graha Maitri (5 pts)
    b_lord = RASHI_LORDS[b_rashi]
    g_lord = RASHI_LORDS[g_rashi]
    maitri_pts = _graha_maitri_score(b_lord, g_lord)

    # 6. Gana (6 pts)
    b_gana = NAKSHATRA_GANA[b_nak]
    g_gana = NAKSHATRA_GANA[g_nak]
    gana_pts = GANA_MATRIX[(b_gana, g_gana)]

    # 7. Bhakoot (7 pts)
    rel_rashi = ((g_rashi - b_rashi) % 12) + 1
    bhakoot_dosha = rel_rashi in (2, 5, 6, 8, 9, 12)
    bhakoot_raw = 0.0 if bhakoot_dosha else 7.0
    bhakoot_cancelled = bhakoot_dosha and (maitri_pts >= 4.0)
    bhakoot_eff = 7.0 if (not bhakoot_dosha or (allow_dosha_cancellations and bhakoot_cancelled)) else 0.0

    # 8. Nadi (8 pts)
    b_nadi = NAKSHATRA_NADI[b_nak]
    g_nadi = NAKSHATRA_NADI[g_nak]
    nadi_dosha = b_nadi == g_nadi
    nadi_raw = 0.0 if nadi_dosha else 8.0
    # Standard cancellation: same Rashi & different Nakshatra, OR same Nakshatra & different Rashi
    nadi_cancelled = nadi_dosha and (
        (b_rashi == g_rashi and b_nak != g_nak) or (b_nak == g_nak and b_rashi != g_rashi)
    )
    nadi_eff = 8.0 if (not nadi_dosha or (allow_dosha_cancellations and nadi_cancelled)) else 0.0

    kootas: List[KootaScore] = [
        KootaScore(
            name="Varna",
            max_points=1.0,
            raw_points=varna_pts,
            effective_points=varna_pts,
            note=f"Bride: {b_varna_name}, Groom: {g_varna_name}",
        ),
        KootaScore(
            name="Vashya",
            max_points=2.0,
            raw_points=vashya_pts,
            effective_points=vashya_pts,
            note=f"Bride: {b_vashya}, Groom: {g_vashya}",
        ),
        KootaScore(
            name="Tara",
            max_points=3.0,
            raw_points=tara_pts,
            effective_points=tara_pts,
            note=f"Tara counts: {t_bg} / {t_gb}",
        ),
        KootaScore(
            name="Yoni",
            max_points=4.0,
            raw_points=yoni_pts,
            effective_points=yoni_pts,
        ),
        KootaScore(
            name="Graha Maitri",
            max_points=5.0,
            raw_points=maitri_pts,
            effective_points=maitri_pts,
            note=f"Moon lords: {b_lord} & {g_lord}",
        ),
        KootaScore(
            name="Gana",
            max_points=6.0,
            raw_points=gana_pts,
            effective_points=gana_pts,
            note=f"Bride: {b_gana}, Groom: {g_gana}",
        ),
        KootaScore(
            name="Bhakoot",
            max_points=7.0,
            raw_points=bhakoot_raw,
            effective_points=bhakoot_eff,
            dosha_present=bhakoot_dosha,
            dosha_cancelled=bhakoot_cancelled,
            note="Cancelled via friendly Moon lords" if bhakoot_cancelled else (
                f"Bhakoot relation {rel_rashi}" if bhakoot_dosha else "Favorable Rashi distance"
            ),
        ),
        KootaScore(
            name="Nadi",
            max_points=8.0,
            raw_points=nadi_raw,
            effective_points=nadi_eff,
            dosha_present=nadi_dosha,
            dosha_cancelled=nadi_cancelled,
            note="Cancelled (same Rashi diff Nakshatra or vice versa)" if nadi_cancelled else (
                f"Same Nadi ({b_nadi})" if nadi_dosha else f"{b_nadi} vs {g_nadi}"
            ),
        ),
    ]

    raw_total = round(sum(k.raw_points for k in kootas), 2)
    eff_total = round(sum(k.effective_points for k in kootas), 2)

    # Manglik compatibility
    manglik_ok = True
    manglik_note = "Manglik check skipped (Moon-only sweep)"
    if bride_manglik is not None and groom_manglik is not None:
        bm = bride_manglik.effective_manglik
        gm = groom_manglik.effective_manglik
        if bm and gm:
            manglik_ok = True
            manglik_note = "Both partners are Manglik (Mutual Manglik cancellation)"
        elif not bm and not gm:
            manglik_ok = True
            manglik_note = "Neither partner has uncancelled Manglik Dosha"
        else:
            manglik_ok = False
            who = "Bride" if bm else "Groom"
            manglik_note = f"Manglik mismatch: {who} has uncancelled Manglik Dosha"

    # Verdict
    unmitigated_nadi = nadi_dosha and not (allow_dosha_cancellations and nadi_cancelled)
    if not manglik_ok:
        verdict = "Caution (Manglik Dosha mismatch)"
    elif unmitigated_nadi:
        verdict = "Caution (Uncancelled Nadi Dosha)"
    elif eff_total >= 32.0:
        verdict = "Uttam (Excellent Match)"
    elif eff_total >= 24.0:
        verdict = "Shreshtha (Very Good Match)"
    elif eff_total >= 18.0:
        verdict = "Madhyam (Acceptable Match)"
    else:
        verdict = "Not Recommended (< 18 Gunas)"

    return AshtakootaResult(
        kootas=kootas,
        raw_total=raw_total,
        effective_total=eff_total,
        nadi_dosha=nadi_dosha,
        nadi_dosha_cancelled=nadi_cancelled,
        bhakoot_dosha=bhakoot_dosha,
        bhakoot_dosha_cancelled=bhakoot_cancelled,
        manglik_compatible=manglik_ok,
        manglik_note=manglik_note,
        overall_verdict=verdict,
        compatibility_percentage=round((eff_total / 36.0) * 100.0, 2),
    )


def orient_bride_groom(
    chart_a: KundliChart,
    gender_a: Optional[str],
    chart_b: KundliChart,
    gender_b: Optional[str],
) -> Tuple[KundliChart, KundliChart]:
    """Return (bride_chart, groom_chart) using gender hints when available."""
    ga = (gender_a or "").strip().lower()
    gb = (gender_b or "").strip().lower()
    if ga == "male" and gb == "female":
        return chart_b, chart_a
    # Default: chart_a as bride if female or unspecified, chart_b as groom
    if gb == "female" and ga != "female":
        return chart_b, chart_a
    return chart_a, chart_b


def match_kundlis(
    chart_a: KundliChart,
    chart_b: KundliChart,
    gender_a: Optional[str] = None,
    gender_b: Optional[str] = None,
    allow_dosha_cancellations: bool = True,
) -> AshtakootaResult:
    """Perform full Kundli matching between two charts."""
    bride, groom = orient_bride_groom(chart_a, gender_a, chart_b, gender_b)
    return score_moon_compatibility(
        bride_moon_lon=bride.planets["Moon"].longitude,
        groom_moon_lon=groom.planets["Moon"].longitude,
        bride_manglik=bride.manglik,
        groom_manglik=groom.manglik,
        allow_dosha_cancellations=allow_dosha_cancellations,
    )
