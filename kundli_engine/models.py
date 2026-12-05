"""Domain data models for birth details, Kundli charts, Panchang, and matchmaking."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class BirthDetails(BaseModel):
    """Exact birth date, time, and location needed for sidereal Kundli computation."""

    birth_datetime_local: datetime = Field(
        ...,
        description="Local birth date and time (naive interpreted in `timezone_name`, or tz-aware).",
    )
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone_name: str = Field(
        default="Asia/Kolkata",
        description="IANA timezone identifier, e.g. 'Asia/Kolkata'.",
    )
    place_name: Optional[str] = Field(default=None, description="Optional city/place label.")
    ayanamsha: Literal["lahiri", "raman", "kp"] = Field(default="lahiri")
    node_mode: Literal["mean", "true"] = Field(default="mean")


class PlanetPosition(BaseModel):
    """Sidereal position and chart placement for a celestial body or Lagna."""

    name: str
    longitude: float = Field(..., description="Sidereal longitude in degrees [0, 360).")
    degree_in_rashi: float = Field(..., description="Degrees within the Rashi [0, 30).")
    rashi_idx: int = Field(..., ge=0, le=11)
    rashi_name: str
    nakshatra_idx: int = Field(..., ge=0, le=26)
    nakshatra_name: str
    pada: int = Field(..., ge=1, le=4)
    house_from_lagna: int = Field(..., ge=1, le=12)
    speed_deg_per_day: float = 0.0
    is_retrograde: bool = False


class PanchangInfo(BaseModel):
    """Core Panchang elements for a given moment and location."""

    julian_day_ut: float
    ayanamsha_name: str
    ayanamsha_deg: float
    vara: str
    tithi_idx: int
    tithi_name: str
    paksha: str
    nakshatra_idx: int
    nakshatra_name: str
    pada: int
    yoga_idx: int
    yoga_name: str
    karana_name: str


class ManglikAnalysis(BaseModel):
    """Manglik (Kuja) Dosha evaluation from Lagna, Moon, and Venus."""

    is_manglik_lagna: bool
    is_manglik_moon: bool
    is_manglik_venus: bool
    mars_house_from_lagna: int
    mars_house_from_moon: int
    mars_house_from_venus: int
    mars_rashi_idx: int
    severity: Literal["none", "mild", "moderate", "high"]
    self_cancellation_reasons: List[str] = Field(default_factory=list)
    effective_manglik: bool


class KundliChart(BaseModel):
    """Complete computed sidereal Janam Kundli."""

    birth_utc: datetime
    julian_day_ut: float
    ayanamsha_name: str
    ayanamsha_deg: float
    lagna: PlanetPosition
    planets: Dict[str, PlanetPosition]
    moon_rashi_idx: int
    moon_rashi_name: str
    moon_nakshatra_idx: int
    moon_nakshatra_name: str
    moon_pada: int
    moon_lord: str
    varna: str
    vashya: str
    yoni: str
    gana: str
    nadi: str
    dasha_balance_lord: str
    dasha_balance_years: float
    manglik: ManglikAnalysis
    panchang: PanchangInfo


class KootaScore(BaseModel):
    """Individual Koota score breakdown."""

    name: str
    max_points: float
    raw_points: float
    effective_points: float
    dosha_present: bool = False
    dosha_cancelled: bool = False
    note: str = ""


class AshtakootaResult(BaseModel):
    """Complete compatibility report between two Kundlis."""

    kootas: List[KootaScore]
    raw_total: float
    effective_total: float
    max_total: float = 36.0
    nadi_dosha: bool
    nadi_dosha_cancelled: bool
    bhakoot_dosha: bool
    bhakoot_dosha_cancelled: bool
    manglik_compatible: bool
    manglik_note: str
    overall_verdict: str
    compatibility_percentage: float
