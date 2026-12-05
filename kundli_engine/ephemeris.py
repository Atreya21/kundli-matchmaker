"""High-precision sidereal Kundli and Panchang calculation engine using Swiss Ephemeris."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo

import swisseph as swe

from .constants import (
    BENEFIC_PLANETS,
    MANGLIK_HOUSES,
    MARS_OWN_OR_EXALTED_RASHIS,
    NAKSHATRA_GANA,
    NAKSHATRA_LORDS,
    NAKSHATRA_NADI,
    NAKSHATRA_YONI_IDX,
    NAKSHATRAS,
    NITYA_YOGAS,
    RASHI_LORDS,
    RASHI_SHORT,
    RASHI_VARNA,
    RASHIS,
    TITHIS,
    VIMSHOTTARI_YEARS,
    YONI_TYPES,
)
from .models import (
    BirthDetails,
    KundliChart,
    ManglikAnalysis,
    PanchangInfo,
    PlanetPosition,
)

NAKSHATRA_SPAN = 360.0 / 27.0
PADA_SPAN = 360.0 / 108.0

_AYANAMSHA_MODES: Dict[str, Tuple[int, str]] = {
    "lahiri": (swe.SIDM_LAHIRI, "Lahiri (Chitrapaksha)"),
    "raman": (swe.SIDM_RAMAN, "B.V. Raman"),
    "kp": (swe.SIDM_KRISHNAMURTI, "Krishnamurti (KP)"),
}

_SWE_PLANETS: Dict[str, int] = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
}

_MOVABLE_KARANAS = ("Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti")
_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _configure_swisseph(ayanamsha: str = "lahiri") -> str:
    """Configure Swiss Ephemeris path and sidereal mode, returning display name."""
    ephe_path = os.getenv("SWISSEPH_PATH")
    if ephe_path:
        swe.set_ephe_path(ephe_path)
    mode_id, label = _AYANAMSHA_MODES.get(ayanamsha.lower(), _AYANAMSHA_MODES["lahiri"])
    swe.set_sid_mode(mode_id, 0, 0)
    return label


def to_utc(dt_local: datetime, timezone_name: str) -> datetime:
    """Convert naive or aware local datetime to UTC."""
    if dt_local.tzinfo is None:
        aware = dt_local.replace(tzinfo=ZoneInfo(timezone_name))
    else:
        aware = dt_local
    return aware.astimezone(timezone.utc)


def datetime_to_jd_ut(dt_utc: datetime) -> float:
    """Convert UTC datetime to Julian Day (UT)."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt_utc.astimezone(timezone.utc)
    hour_decimal = (
        dt_utc.hour
        + dt_utc.minute / 60.0
        + dt_utc.second / 3600.0
        + dt_utc.microsecond / 3_600_000_000.0
    )
    return float(swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, hour_decimal))


def jd_ut_to_datetime(jd_ut: float) -> datetime:
    """Convert Julian Day (UT) back to a UTC datetime."""
    year, month, day, hour_float = swe.revjul(jd_ut)
    hour = int(hour_float)
    rem_min = (hour_float - hour) * 60.0
    minute = int(rem_min)
    rem_sec = (rem_min - minute) * 60.0
    second = int(rem_sec)
    microsecond = int(round((rem_sec - second) * 1_000_000))
    if microsecond >= 1_000_000:
        microsecond -= 1_000_000
        second += 1
    if second >= 60:
        second -= 60
        minute += 1
    if minute >= 60:
        minute -= 60
        hour += 1
    return datetime(year, month, day, hour % 24, minute, second, microsecond, tzinfo=timezone.utc)


def _calc_sidereal_body(jd_ut: float, body_id: int) -> Tuple[float, float]:
    """Return (sidereal_longitude_deg, speed_deg_per_day) using Swiss Ephemeris."""
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    result, _ = swe.calc_ut(jd_ut, body_id, flags)
    return result[0] % 360.0, float(result[3])


def compute_moon_longitude(dt_utc: datetime, ayanamsha: str = "lahiri") -> float:
    """Fast calculation of Moon's sidereal longitude [0, 360) for temporal sweeps."""
    _configure_swisseph(ayanamsha)
    jd_ut = datetime_to_jd_ut(dt_utc)
    lon, _ = _calc_sidereal_body(jd_ut, swe.MOON)
    return lon


def compute_vashya_for_longitude(lon: float) -> str:
    """Return Vashya category taking dual-half signs (Dhanu, Makara) into account."""
    lon = lon % 360.0
    rashi_idx = int(lon // 30.0)
    deg = lon % 30.0
    if rashi_idx in (0, 1):
        return "Chatushpada"
    if rashi_idx in (2, 5, 6, 10):
        return "Manava"
    if rashi_idx in (3, 11):
        return "Jalachara"
    if rashi_idx == 4:
        return "Vanachara"
    if rashi_idx == 7:
        return "Keeta"
    if rashi_idx == 8:  # Dhanu
        return "Manava" if deg < 15.0 else "Chatushpada"
    # 9 Makara
    return "Chatushpada" if deg < 15.0 else "Jalachara"


def _build_position(
    name: str,
    lon: float,
    speed: float,
    lagna_rashi_idx: int,
) -> PlanetPosition:
    lon = lon % 360.0
    rashi_idx = int(lon // 30.0) % 12
    deg_in_rashi = lon % 30.0
    nak_idx = int(lon // NAKSHATRA_SPAN) % 27
    pada = int((lon % NAKSHATRA_SPAN) // PADA_SPAN) + 1
    if pada > 4:
        pada = 4
    house = ((rashi_idx - lagna_rashi_idx) % 12) + 1
    return PlanetPosition(
        name=name,
        longitude=round(lon, 6),
        degree_in_rashi=round(deg_in_rashi, 6),
        rashi_idx=rashi_idx,
        rashi_name=RASHIS[rashi_idx],
        nakshatra_idx=nak_idx,
        nakshatra_name=NAKSHATRAS[nak_idx],
        pada=pada,
        house_from_lagna=house,
        speed_deg_per_day=round(speed, 6),
        is_retrograde=speed < 0.0 and name not in ("Rahu", "Ketu", "Lagna", "Sun", "Moon"),
    )


def _karana_name(half_tithi_idx: int) -> str:
    if half_tithi_idx == 0:
        return "Kimstughna"
    if half_tithi_idx == 57:
        return "Shakuni"
    if half_tithi_idx == 58:
        return "Chatushpada"
    if half_tithi_idx == 59:
        return "Naga"
    return _MOVABLE_KARANAS[(half_tithi_idx - 1) % 7]


def generate_panchang(
    dt_utc: datetime,
    ayanamsha: str = "lahiri",
    dt_local_for_weekday: Optional[datetime] = None,
) -> PanchangInfo:
    """Compute core Panchang attributes (Tithi, Nakshatra, Yoga, Karana, Vara)."""
    aya_label = _configure_swisseph(ayanamsha)
    jd_ut = datetime_to_jd_ut(dt_utc)
    aya_deg = float(swe.get_ayanamsa_ut(jd_ut))

    sun_lon, _ = _calc_sidereal_body(jd_ut, swe.SUN)
    moon_lon, _ = _calc_sidereal_body(jd_ut, swe.MOON)

    diff = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff // 12.0) % 30
    half_tithi_idx = int(diff // 6.0) % 60
    paksha = "Shukla" if tithi_idx < 15 else "Krishna"

    nak_idx = int(moon_lon // NAKSHATRA_SPAN) % 27
    pada = min(4, int((moon_lon % NAKSHATRA_SPAN) // PADA_SPAN) + 1)

    yoga_idx = int(((moon_lon + sun_lon) % 360.0) // NAKSHATRA_SPAN) % 27

    ref_dt = dt_local_for_weekday or dt_utc
    vara = _WEEKDAYS[ref_dt.weekday()]

    return PanchangInfo(
        julian_day_ut=round(jd_ut, 8),
        ayanamsha_name=aya_label,
        ayanamsha_deg=round(aya_deg, 6),
        vara=vara,
        tithi_idx=tithi_idx + 1,
        tithi_name=TITHIS[tithi_idx],
        paksha=paksha,
        nakshatra_idx=nak_idx,
        nakshatra_name=NAKSHATRAS[nak_idx],
        pada=pada,
        yoga_idx=yoga_idx + 1,
        yoga_name=NITYA_YOGAS[yoga_idx],
        karana_name=_karana_name(half_tithi_idx),
    )


def analyze_manglik(
    lagna_rashi_idx: int,
    planets: Dict[str, PlanetPosition],
) -> ManglikAnalysis:
    """Evaluate Manglik (Kuja) Dosha from Lagna, Moon, and Venus with Parihar checks."""
    mars = planets["Mars"]
    moon = planets["Moon"]
    venus = planets["Venus"]

    h_lagna = ((mars.rashi_idx - lagna_rashi_idx) % 12) + 1
    h_moon = ((mars.rashi_idx - moon.rashi_idx) % 12) + 1
    h_venus = ((mars.rashi_idx - venus.rashi_idx) % 12) + 1

    is_lagna = h_lagna in MANGLIK_HOUSES
    is_moon = h_moon in MANGLIK_HOUSES
    is_venus = h_venus in MANGLIK_HOUSES

    cancellations = []
    if is_lagna or is_moon:
        if mars.rashi_idx in MARS_OWN_OR_EXALTED_RASHIS:
            cancellations.append(
                f"Mars is in own/exalted sign ({RASHI_SHORT[mars.rashi_idx]})"
            )
        # Classical house-sign exceptions
        if (
            (h_lagna == 1 and mars.rashi_idx == 0)
            or (h_lagna == 4 and mars.rashi_idx == 7)
            or (h_lagna == 7 and mars.rashi_idx in (3, 9))
            or (h_lagna == 8 and mars.rashi_idx in (8, 11))
            or (h_lagna == 12 and mars.rashi_idx in (1, 6))
        ):
            cancellations.append("Mars satisfies classical house-sign exception")

        # Strong benefic in 1st or 7th house
        for bname in BENEFIC_PLANETS:
            bhouse = planets[bname].house_from_lagna
            if bhouse in (1, 7):
                cancellations.append(f"Benefic {bname} placed in house {bhouse}")
                break

        # Jupiter aspect/conjunction on Mars (1st, 5th, 7th, 9th from Jupiter)
        jup = planets["Jupiter"]
        jup_to_mars = ((mars.rashi_idx - jup.rashi_idx) % 12) + 1
        if jup_to_mars in (1, 5, 7, 9):
            cancellations.append("Jupiter aspects/conjoins Mars")

    raw_hits = int(is_lagna) + int(is_moon)
    if raw_hits == 0 and not is_venus:
        severity = "none"
    elif raw_hits == 0 and is_venus:
        severity = "mild"
    elif cancellations:
        severity = "mild"
    elif raw_hits == 1:
        severity = "moderate"
    else:
        severity = "high"

    effective_manglik = (is_lagna or is_moon) and len(cancellations) == 0

    return ManglikAnalysis(
        is_manglik_lagna=is_lagna,
        is_manglik_moon=is_moon,
        is_manglik_venus=is_venus,
        mars_house_from_lagna=h_lagna,
        mars_house_from_moon=h_moon,
        mars_house_from_venus=h_venus,
        mars_rashi_idx=mars.rashi_idx,
        severity=severity,
        self_cancellation_reasons=cancellations,
        effective_manglik=effective_manglik,
    )


def compute_lagna_longitude(
    dt_utc: datetime,
    latitude: float,
    longitude: float,
    ayanamsha: str = "lahiri",
) -> float:
    """Compute sidereal Ascendant (Lagna) longitude for a given UTC datetime and location."""
    _configure_swisseph(ayanamsha)
    jd_ut = datetime_to_jd_ut(dt_utc)
    _, ascmc = swe.houses_ex(jd_ut, latitude, longitude, b"P", swe.FLG_SIDEREAL)
    return float(ascmc[0]) % 360.0


def generate_kundli(birth: BirthDetails) -> KundliChart:
    """Generate a full sidereal Janam Kundli and Panchang for given birth details."""
    aya_label = _configure_swisseph(birth.ayanamsha)
    dt_local = (
        birth.birth_datetime_local
        if birth.birth_datetime_local.tzinfo is not None
        else birth.birth_datetime_local.replace(tzinfo=ZoneInfo(birth.timezone_name))
    )
    dt_utc = to_utc(dt_local, birth.timezone_name)
    jd_ut = datetime_to_jd_ut(dt_utc)
    aya_deg = float(swe.get_ayanamsa_ut(jd_ut))

    _, ascmc = swe.houses_ex(jd_ut, birth.latitude, birth.longitude, b"P", swe.FLG_SIDEREAL)
    lagna_lon = float(ascmc[0]) % 360.0
    lagna_rashi_idx = int(lagna_lon // 30.0) % 12
    lagna_pos = _build_position("Lagna", lagna_lon, 0.0, lagna_rashi_idx)

    planets: Dict[str, PlanetPosition] = {}
    for pname, p_id in _SWE_PLANETS.items():
        lon, spd = _calc_sidereal_body(jd_ut, p_id)
        planets[pname] = _build_position(pname, lon, spd, lagna_rashi_idx)

    node_id = swe.TRUE_NODE if birth.node_mode == "true" else swe.MEAN_NODE
    rahu_lon, rahu_spd = _calc_sidereal_body(jd_ut, node_id)
    planets["Rahu"] = _build_position("Rahu", rahu_lon, rahu_spd, lagna_rashi_idx)
    planets["Ketu"] = _build_position("Ketu", (rahu_lon + 180.0) % 360.0, rahu_spd, lagna_rashi_idx)

    moon = planets["Moon"]
    moon_rashi_idx = moon.rashi_idx
    moon_nak_idx = moon.nakshatra_idx
    varna_name, _ = RASHI_VARNA[moon_rashi_idx]
    vashya_name = compute_vashya_for_longitude(moon.longitude)
    yoni_name = YONI_TYPES[NAKSHATRA_YONI_IDX[moon_nak_idx]]
    gana_name = NAKSHATRA_GANA[moon_nak_idx]
    nadi_name = NAKSHATRA_NADI[moon_nak_idx]

    # Vimshottari Dasha balance at birth
    dasha_lord = NAKSHATRA_LORDS[moon_nak_idx]
    frac_elapsed = (moon.longitude % NAKSHATRA_SPAN) / NAKSHATRA_SPAN
    balance_years = round((1.0 - frac_elapsed) * VIMSHOTTARI_YEARS[dasha_lord], 4)

    manglik = analyze_manglik(lagna_rashi_idx, planets)
    panchang = generate_panchang(dt_utc, birth.ayanamsha, dt_local_for_weekday=dt_local)

    return KundliChart(
        birth_utc=dt_utc,
        julian_day_ut=round(jd_ut, 8),
        ayanamsha_name=aya_label,
        ayanamsha_deg=round(aya_deg, 6),
        lagna=lagna_pos,
        planets=planets,
        moon_rashi_idx=moon_rashi_idx,
        moon_rashi_name=RASHIS[moon_rashi_idx],
        moon_nakshatra_idx=moon_nak_idx,
        moon_nakshatra_name=NAKSHATRAS[moon_nak_idx],
        moon_pada=moon.pada,
        moon_lord=RASHI_LORDS[moon_rashi_idx],
        varna=varna_name,
        vashya=vashya_name,
        yoni=yoni_name,
        gana=gana_name,
        nadi=nadi_name,
        dasha_balance_lord=dasha_lord,
        dasha_balance_years=balance_years,
        manglik=manglik,
        panchang=panchang,
    )
