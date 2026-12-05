"""Exact combinatorial & ephemeris-weighted statistical analysis of Ashtakoota compatibility."""

from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timedelta
from typing import Dict, List

import swisseph as swe

from .matcher import score_moon_compatibility

NAKSHATRA_SPAN_DEG = 360.0 / 27.0
PADA_SPAN_DEG = 360.0 / 108.0


def compute_exact_pada_distribution(allow_dosha_cancellations: bool = True) -> Dict[str, object]:
    """Enumerate all 108 x 108 = 11,664 Nakshatra-Pada pairs across the zodiac."""
    # Midpoint of each of the 108 Padas (3 deg 20 min each)
    pada_longitudes = [(idx + 0.5) * PADA_SPAN_DEG for idx in range(108)]

    raw_scores: List[float] = []
    eff_scores: List[float] = []
    nadi_count = 0
    nadi_cancelled_count = 0
    bhakoot_count = 0
    bhakoot_cancelled_count = 0

    for lon1 in pada_longitudes:
        for lon2 in pada_longitudes:
            res = score_moon_compatibility(lon1, lon2)
            raw_scores.append(res.raw_total)
            eff = res.effective_total if allow_dosha_cancellations else res.raw_total
            eff_scores.append(eff)
            if res.nadi_dosha:
                nadi_count += 1
                if res.nadi_dosha_cancelled:
                    nadi_cancelled_count += 1
            if res.bhakoot_dosha:
                bhakoot_count += 1
                if res.bhakoot_dosha_cancelled:
                    bhakoot_cancelled_count += 1

    total_pairs = len(eff_scores)
    mean_eff = sum(eff_scores) / total_pairs
    var_eff = sum((s - mean_eff) ** 2 for s in eff_scores) / total_pairs
    std_eff = math.sqrt(var_eff)

    mean_raw = sum(raw_scores) / total_pairs
    sorted_eff = sorted(eff_scores)
    median_eff = sorted_eff[total_pairs // 2]

    # Bin histogram in 2-point intervals [0,2), [2,4), ..., [34,36]
    bins = [f"{b}-{b+2}" for b in range(0, 36, 2)]
    hist_counts = Counter()
    for s in eff_scores:
        b_idx = min(17, int(s // 2))
        hist_counts[bins[b_idx]] += 1

    histogram = [
        {
            "range": b,
            "count": hist_counts[b],
            "probability": round(hist_counts[b] / total_pairs, 5),
        }
        for b in bins
    ]

    return {
        "total_pada_pairs": total_pairs,
        "mean_effective_score": round(mean_eff, 4),
        "std_effective_score": round(std_eff, 4),
        "median_effective_score": round(median_eff, 2),
        "mean_raw_score": round(mean_raw, 4),
        "p_ge_18": round(sum(1 for s in eff_scores if s >= 18.0) / total_pairs, 5),
        "p_ge_24": round(sum(1 for s in eff_scores if s >= 24.0) / total_pairs, 5),
        "p_ge_28": round(sum(1 for s in eff_scores if s >= 28.0) / total_pairs, 5),
        "p_ge_32": round(sum(1 for s in eff_scores if s >= 32.0) / total_pairs, 5),
        "p_raw_ge_18": round(sum(1 for s in raw_scores if s >= 18.0) / total_pairs, 5),
        "nadi_dosha_rate": round(nadi_count / total_pairs, 5),
        "nadi_cancellation_rate_given_dosha": round(nadi_cancelled_count / max(1, nadi_count), 5),
        "bhakoot_dosha_rate": round(bhakoot_count / total_pairs, 5),
        "bhakoot_cancellation_rate_given_dosha": round(bhakoot_cancelled_count / max(1, bhakoot_count), 5),
        "histogram": histogram,
    }


def compute_ephemeris_cohort_check(
    start_date: str = "1995-01-01",
    years: int = 5,
    reference_moon_lon: float = 8.3333,
) -> Dict[str, object]:
    """Sample daily Swiss Ephemeris sidereal Moon longitudes across `years` years."""
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    start_dt = datetime.fromisoformat(start_date)
    total_days = int(round(years * 365.25))
    scores: List[float] = []
    nakshatra_counts = Counter()

    for offset in range(total_days):
        dt = start_dt + timedelta(days=offset)
        jd = swe.julday(dt.year, dt.month, dt.day, 12.0)
        moon_pos, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
        lon = moon_pos[0] % 360.0
        nak_idx = int(lon // NAKSHATRA_SPAN_DEG) % 27
        nakshatra_counts[nak_idx] += 1
        scores.append(score_moon_compatibility(reference_moon_lon, lon).effective_total)

    mean_score = sum(scores) / len(scores)
    p_ge_18 = sum(1 for s in scores if s >= 18.0) / len(scores)
    p_ge_24 = sum(1 for s in scores if s >= 24.0) / len(scores)

    # Chi-square test of empirical Nakshatra uniformity (27 categories)
    expected = total_days / 27.0
    chi2_unif = sum(((nakshatra_counts[i] - expected) ** 2) / expected for i in range(27))

    return {
        "cohort_days": total_days,
        "start_date": start_date,
        "years": years,
        "reference_moon_lon_deg": reference_moon_lon,
        "empirical_mean_score": round(mean_score, 4),
        "empirical_p_ge_18": round(p_ge_18, 5),
        "empirical_p_ge_24": round(p_ge_24, 5),
        "nakshatra_uniformity_chi2_df26": round(chi2_unif, 4),
    }
