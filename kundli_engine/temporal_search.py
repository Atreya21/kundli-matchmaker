"""Reverse Timeframe Compatibility Engine: sweeps an age-range birth window to find optimal Kundli match periods."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import swisseph as swe
from pydantic import BaseModel, Field

from .constants import (
    MANGLIK_HOUSES,
    MARS_OWN_OR_EXALTED_RASHIS,
    NAKSHATRAS,
    RASHI_SHORT,
    RASHIS,
)
from .ephemeris import (
    NAKSHATRA_SPAN,
    _calc_sidereal_body,
    _configure_swisseph,
    compute_lagna_longitude,
    datetime_to_jd_ut,
    generate_kundli,
    jd_ut_to_datetime,
)
from .matcher import score_moon_compatibility
from .models import AshtakootaResult, BirthDetails, KundliChart


class LagnaWindow(BaseModel):
    """Intra-day time slot where Ascendant (Lagna) matches Manglik requirement."""

    start_local: datetime
    end_local: datetime
    lagna_rashi: str
    is_lagna_manglik: bool


class TimeframeMatchWindow(BaseModel):
    """A continuous birth datetime window yielding high Ashtakoota compatibility."""

    start_local: datetime
    end_local: datetime
    duration_hours: float
    partner_moon_rashi: str
    partner_moon_nakshatra: str
    partner_mars_rashi: str
    partner_chandra_manglik: bool
    manglik_compatible_at_midpoint: bool
    ashtakoota: AshtakootaResult
    compatible_lagna_windows: List[LagnaWindow] = Field(default_factory=list)


class IdealMoonProfile(BaseModel):
    """A Moon Rashi + Nakshatra combination that scores well with the user."""

    rashi_idx: int
    rashi_name: str
    nakshatra_idx: int
    nakshatra_name: str
    effective_total: float
    raw_total: float
    nadi_dosha: bool
    nadi_dosha_cancelled: bool
    bhakoot_dosha: bool
    bhakoot_dosha_cancelled: bool
    overall_verdict: str


class MonthlyHeatmapEntry(BaseModel):
    """Aggregated monthly summary of compatible birth periods."""

    month: str
    best_score: float
    matching_hours: float
    window_count: int


class ScoreGroup(BaseModel):
    """All compatible birth windows sharing a specific effective Guna score."""

    score: float
    count: int
    windows: List[TimeframeMatchWindow]


class TimeframeSearchResponse(BaseModel):
    """Full response from the Reverse Timeframe Compatibility Engine."""

    user_kundli: KundliChart
    timeframe_start: date
    timeframe_end: date
    total_days_scanned: int
    total_matching_windows: int
    partner_gender_assumed: str
    ideal_moon_profiles: List[IdealMoonProfile]
    monthly_heatmap: List[MonthlyHeatmapEntry]
    top_windows: List[TimeframeMatchWindow]
    score_groups: List[ScoreGroup] = Field(default_factory=list)


def _subtract_years(ref: date, years: int) -> date:
    try:
        return ref.replace(year=ref.year - years)
    except ValueError:
        # Handle Feb 29 -> Feb 28
        return ref.replace(year=ref.year - years, day=28)


def _segment_key(moon_lon: float) -> Tuple[int, int, int]:
    """Identify the discrete Ashtakoota segment for a Moon longitude."""
    lon = moon_lon % 360.0
    rashi = int(lon // 30.0) % 12
    nak = int(lon // NAKSHATRA_SPAN) % 27
    # Dhanu (8) and Makara (9) split at 15 degrees for Vashya
    half = int((lon % 30.0) // 15.0) if rashi in (8, 9) else 0
    return (rashi, nak, half)


def _score_for_moon(
    user_moon_lon: float,
    partner_moon_lon: float,
    user_gender: str,
    partner_gender: str,
    allow_dosha_cancellations: bool,
) -> AshtakootaResult:
    ug = user_gender.strip().lower()
    pg = partner_gender.strip().lower()
    if ug == "male" or (pg == "female" and ug != "female"):
        return score_moon_compatibility(
            bride_moon_lon=partner_moon_lon,
            groom_moon_lon=user_moon_lon,
            allow_dosha_cancellations=allow_dosha_cancellations,
        )
    return score_moon_compatibility(
        bride_moon_lon=user_moon_lon,
        groom_moon_lon=partner_moon_lon,
        allow_dosha_cancellations=allow_dosha_cancellations,
    )


def _bisect_segment_edge(
    jd_left: float,
    jd_right: float,
    target_key: Tuple[int, int, int],
    keep_left: bool,
    iterations: int = 12,
) -> float:
    """Binary search exact Moon segment transition down to ~15 seconds."""
    for _ in range(iterations):
        mid = 0.5 * (jd_left + jd_right)
        lon, _ = _calc_sidereal_body(mid, swe.MOON)
        in_target = _segment_key(lon) == target_key
        if (in_target and keep_left) or (not in_target and not keep_left):
            jd_left = mid
        else:
            jd_right = mid
    return 0.5 * (jd_left + jd_right)


def _find_ideal_moon_profiles(
    user_moon_lon: float,
    user_gender: str,
    partner_gender: str,
    min_guna_score: float,
    allow_dosha_cancellations: bool,
) -> List[IdealMoonProfile]:
    """Enumerate all zodiacal (Rashi, Nakshatra) pairs achieving >= min_guna_score."""
    profiles: List[IdealMoonProfile] = []
    seen = set()
    # Sample midpoint of each 13.33-deg Nakshatra and Rashi overlaps
    for nak_idx in range(27):
        nak_start = nak_idx * NAKSHATRA_SPAN
        nak_end = (nak_idx + 1) * NAKSHATRA_SPAN
        # Check sub-points inside the Nakshatra to catch Rashi boundaries (every ~3.33 deg)
        for frac in (0.125, 0.375, 0.625, 0.875):
            lon = (nak_start + frac * (nak_end - nak_start)) % 360.0
            rashi_idx = int(lon // 30.0) % 12
            key = (rashi_idx, nak_idx)
            if key in seen:
                continue
            seen.add(key)
            res = _score_for_moon(
                user_moon_lon, lon, user_gender, partner_gender, allow_dosha_cancellations
            )
            if res.effective_total >= min_guna_score:
                profiles.append(
                    IdealMoonProfile(
                        rashi_idx=rashi_idx,
                        rashi_name=RASHIS[rashi_idx],
                        nakshatra_idx=nak_idx,
                        nakshatra_name=NAKSHATRAS[nak_idx],
                        effective_total=res.effective_total,
                        raw_total=res.raw_total,
                        nadi_dosha=res.nadi_dosha,
                        nadi_dosha_cancelled=res.nadi_dosha_cancelled,
                        bhakoot_dosha=res.bhakoot_dosha,
                        bhakoot_dosha_cancelled=res.bhakoot_dosha_cancelled,
                        overall_verdict=res.overall_verdict,
                    )
                )
    profiles.sort(key=lambda p: (p.effective_total, p.raw_total), reverse=True)
    return profiles


def _compute_compatible_lagna_windows(
    start_utc: datetime,
    end_utc: datetime,
    mars_rashi_idx: int,
    want_lagna_manglik: bool,
    latitude: float,
    longitude: float,
    tz: ZoneInfo,
    ayanamsha: str,
) -> List[LagnaWindow]:
    """Scan a Moon window in 30-minute increments to find compatible Ascendant (Lagna) slots."""
    step = timedelta(minutes=30)
    cur = start_utc
    slots: List[LagnaWindow] = []
    active_start: Optional[datetime] = None
    active_rashi: Optional[int] = None
    active_manglik: bool = False

    while cur <= end_utc:
        lagna_lon = compute_lagna_longitude(cur, latitude, longitude, ayanamsha=ayanamsha)
        lagna_rashi = int(lagna_lon // 30.0) % 12
        mars_house = ((mars_rashi_idx - lagna_rashi) % 12) + 1
        is_lagna_manglik = (mars_house in MANGLIK_HOUSES) and (
            mars_rashi_idx not in MARS_OWN_OR_EXALTED_RASHIS
        )
        matches = is_lagna_manglik == want_lagna_manglik

        if matches:
            if active_start is None:
                active_start = cur
                active_rashi = lagna_rashi
                active_manglik = is_lagna_manglik
            elif lagna_rashi != active_rashi:
                slots.append(
                    LagnaWindow(
                        start_local=active_start.astimezone(tz),
                        end_local=cur.astimezone(tz),
                        lagna_rashi=RASHIS[active_rashi],
                        is_lagna_manglik=active_manglik,
                    )
                )
                active_start = cur
                active_rashi = lagna_rashi
                active_manglik = is_lagna_manglik
        else:
            if active_start is not None and active_rashi is not None:
                slots.append(
                    LagnaWindow(
                        start_local=active_start.astimezone(tz),
                        end_local=cur.astimezone(tz),
                        lagna_rashi=RASHIS[active_rashi],
                        is_lagna_manglik=active_manglik,
                    )
                )
                active_start = None
                active_rashi = None
        cur += step

    if active_start is not None and active_rashi is not None:
        slots.append(
            LagnaWindow(
                start_local=active_start.astimezone(tz),
                end_local=end_utc.astimezone(tz),
                lagna_rashi=RASHIS[active_rashi],
                is_lagna_manglik=active_manglik,
            )
        )
    return slots


def search_compatible_timeframes(
    user_birth: BirthDetails,
    user_gender: str,
    min_age: int,
    max_age: int,
    partner_gender: Optional[str] = None,
    min_guna_score: float = 24.0,
    allow_dosha_cancellations: bool = True,
    require_manglik_match: bool = True,
    include_intraday_lagna_windows: bool = True,
    max_windows: int = 50,
    reference_date: Optional[date] = None,
    custom_start_date: Optional[date] = None,
    custom_end_date: Optional[date] = None,
) -> TimeframeSearchResponse:
    """Sweep partner's preferred birth-date timeframe and return optimal compatibility windows."""
    if custom_start_date and custom_end_date:
        if custom_start_date > custom_end_date:
            raise ValueError("custom_start_date cannot exceed custom_end_date")
        start_date = custom_start_date
        end_date = custom_end_date
    else:
        if min_age > max_age:
            raise ValueError("min_age cannot exceed max_age")
        ref_day = reference_date or datetime.now(ZoneInfo(user_birth.timezone_name)).date()
        start_date = _subtract_years(ref_day, max_age)
        end_date = _subtract_years(ref_day, min_age)

    user_chart = generate_kundli(user_birth)
    user_moon_lon = user_chart.planets["Moon"].longitude
    tz = ZoneInfo(user_birth.timezone_name)

    if not partner_gender:
        ug = user_gender.strip().lower()
        partner_gender = "female" if ug == "male" else ("male" if ug == "female" else "other")

    start_utc = datetime(start_date.year, start_date.month, start_date.day, 0, 0, tzinfo=tz).astimezone(
        timezone.utc
    )
    end_utc = datetime(end_date.year, end_date.month, end_date.day, 23, 59, tzinfo=tz).astimezone(
        timezone.utc
    )

    _configure_swisseph(user_birth.ayanamsha)
    jd_start = datetime_to_jd_ut(start_utc)
    jd_end = datetime_to_jd_ut(end_utc)

    # Sweep in 6-hour (0.25 day) increments — a Nakshatra lasts ~24 hours, so 6h guarantees no skips
    step_jd = 0.25
    jds: List[float] = []
    cur = jd_start
    while cur <= jd_end:
        jds.append(cur)
        cur += step_jd
    if jds[-1] < jd_end:
        jds.append(jd_end)

    # Evaluate Moon segments & cache Ashtakoota results per segment key
    segment_cache: Dict[Tuple[int, int, int], AshtakootaResult] = {}
    samples: List[Tuple[float, float, Tuple[int, int, int], AshtakootaResult]] = []

    for jd in jds:
        moon_lon, _ = _calc_sidereal_body(jd, swe.MOON)
        seg = _segment_key(moon_lon)
        if seg not in segment_cache:
            segment_cache[seg] = _score_for_moon(
                user_moon_lon,
                moon_lon,
                user_gender,
                partner_gender,
                allow_dosha_cancellations,
            )
        samples.append((jd, moon_lon, seg, segment_cache[seg]))

    # Group consecutive qualifying samples of the same segment into exact windows
    raw_windows: List[Tuple[float, float, float, Tuple[int, int, int], AshtakootaResult]] = []
    i = 0
    n = len(samples)
    while i < n:
        jd_i, moon_i, seg_i, res_i = samples[i]
        if res_i.effective_total < min_guna_score:
            i += 1
            continue

        j = i
        while j + 1 < n and samples[j + 1][2] == seg_i:
            j += 1

        # Refine start & end boundaries via binary search
        if i == 0:
            w_start_jd = jd_i
        else:
            w_start_jd = _bisect_segment_edge(samples[i - 1][0], jd_i, seg_i, keep_left=False)

        if j == n - 1:
            w_end_jd = samples[j][0]
        else:
            w_end_jd = _bisect_segment_edge(samples[j][0], samples[j + 1][0], seg_i, keep_left=True)

        raw_windows.append((w_start_jd, w_end_jd, moon_i, seg_i, res_i))
        i = j + 1

    # Monthly heatmap + Manglik evaluation
    monthly_stats: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {"best_score": 0.0, "matching_hours": 0.0, "window_count": 0.0}
    )

    candidates: List[TimeframeMatchWindow] = []
    user_is_manglik = user_chart.manglik.effective_manglik

    for w_start_jd, w_end_jd, moon_lon_sample, seg, res in raw_windows:
        mid_jd = 0.5 * (w_start_jd + w_end_jd)
        mid_moon_lon, _ = _calc_sidereal_body(mid_jd, swe.MOON)
        mars_lon, _ = _calc_sidereal_body(mid_jd, swe.MARS)
        jup_lon, _ = _calc_sidereal_body(mid_jd, swe.JUPITER)

        moon_rashi_idx = int(mid_moon_lon // 30.0) % 12
        moon_nak_idx = int(mid_moon_lon // NAKSHATRA_SPAN) % 27
        mars_rashi_idx = int(mars_lon // 30.0) % 12
        jup_rashi_idx = int(jup_lon // 30.0) % 12

        mars_from_moon = ((mars_rashi_idx - moon_rashi_idx) % 12) + 1
        jup_to_mars = ((mars_rashi_idx - jup_rashi_idx) % 12) + 1
        chandra_manglik_raw = mars_from_moon in MANGLIK_HOUSES
        chandra_self_cancelled = (mars_rashi_idx in MARS_OWN_OR_EXALTED_RASHIS) or (
            jup_to_mars in (1, 5, 7, 9)
        )
        partner_chandra_manglik = chandra_manglik_raw and not chandra_self_cancelled

        manglik_ok = True
        if require_manglik_match:
            if not user_is_manglik and partner_chandra_manglik:
                manglik_ok = False

        w_start_utc = jd_ut_to_datetime(w_start_jd)
        w_end_utc = jd_ut_to_datetime(w_end_jd)
        w_start_local = w_start_utc.astimezone(tz)
        w_end_local = w_end_utc.astimezone(tz)
        duration_hours = round((w_end_jd - w_start_jd) * 24.0, 2)

        month_key = w_start_local.strftime("%Y-%m")
        m_entry = monthly_stats[month_key]
        m_entry["best_score"] = max(m_entry["best_score"], res.effective_total)
        m_entry["matching_hours"] += duration_hours
        m_entry["window_count"] += 1

        candidates.append(
            TimeframeMatchWindow(
                start_local=w_start_local,
                end_local=w_end_local,
                duration_hours=duration_hours,
                partner_moon_rashi=RASHIS[moon_rashi_idx],
                partner_moon_nakshatra=NAKSHATRAS[moon_nak_idx],
                partner_mars_rashi=RASHI_SHORT[mars_rashi_idx],
                partner_chandra_manglik=partner_chandra_manglik,
                manglik_compatible_at_midpoint=manglik_ok,
                ashtakoota=res,
                compatible_lagna_windows=[],
            )
        )

    # Rank: Manglik compatible first, then effective Guna score, then raw score, then duration
    candidates.sort(
        key=lambda w: (
            int(w.manglik_compatible_at_midpoint),
            w.ashtakoota.effective_total,
            w.ashtakoota.raw_total,
            w.duration_hours,
        ),
        reverse=True,
    )

    top_windows = candidates[:max_windows]

    # Enrich top windows with intra-day Lagna compatibility slots (fast for top K)
    if include_intraday_lagna_windows:
        for w in top_windows:
            mars_rashi_idx = RASHI_SHORT.index(w.partner_mars_rashi)
            w.compatible_lagna_windows = _compute_compatible_lagna_windows(
                start_utc=w.start_local.astimezone(timezone.utc),
                end_utc=w.end_local.astimezone(timezone.utc),
                mars_rashi_idx=mars_rashi_idx,
                want_lagna_manglik=user_is_manglik,
                latitude=user_birth.latitude,
                longitude=user_birth.longitude,
                tz=tz,
                ayanamsha=user_birth.ayanamsha,
            )

    ideal_profiles = _find_ideal_moon_profiles(
        user_moon_lon=user_moon_lon,
        user_gender=user_gender,
        partner_gender=partner_gender,
        min_guna_score=min_guna_score,
        allow_dosha_cancellations=allow_dosha_cancellations,
    )

    heatmap = [
        MonthlyHeatmapEntry(
            month=m,
            best_score=vals["best_score"],
            matching_hours=round(vals["matching_hours"], 2),
            window_count=int(vals["window_count"]),
        )
        for m, vals in sorted(monthly_stats.items())
    ]

    grouped: Dict[float, List[TimeframeMatchWindow]] = defaultdict(list)
    for w in candidates:
        grouped[round(w.ashtakoota.effective_total, 2)].append(w)

    score_groups = [
        ScoreGroup(score=sc, count=len(ws), windows=ws)
        for sc, ws in sorted(grouped.items(), key=lambda kv: kv[0], reverse=True)
    ]

    return TimeframeSearchResponse(
        user_kundli=user_chart,
        timeframe_start=start_date,
        timeframe_end=end_date,
        total_days_scanned=(end_date - start_date).days + 1,
        total_matching_windows=len(candidates),
        partner_gender_assumed=partner_gender,
        ideal_moon_profiles=ideal_profiles,
        monthly_heatmap=heatmap,
        top_windows=top_windows,
        score_groups=score_groups,
    )
