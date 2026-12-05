"""External Panchang & Ephemeris API integration for verifying local Kundli results."""

from __future__ import annotations

import base64
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel, Field

from .constants import NAKSHATRAS, RASHI_SHORT
from .ephemeris import generate_kundli, to_utc
from .models import BirthDetails, KundliChart

ProviderName = Literal["prokerala", "astrologyapi", "freeastrologyapi", "nasa_jpl_horizons"]


class FieldComparison(BaseModel):
    """Comparison of a single Kundli/Panchang field between local engine and external API."""

    field: str
    local_value: str
    external_value: str
    delta_arcmin: Optional[float] = None
    matches: bool


class PanchangVerificationResult(BaseModel):
    """Structured result from verifying a Kundli against an external Panchang/Astronomy API."""

    provider: str
    status: Literal["verified", "mismatch", "credentials_missing", "error"]
    message: str
    required_env_vars: List[str] = Field(default_factory=list)
    comparisons: List[FieldComparison] = Field(default_factory=list)
    max_longitude_diff_arcmin: Optional[float] = None
    raw_external_summary: Optional[Dict[str, Any]] = None


def _angular_diff_deg(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def _norm_name(val: str) -> str:
    return re.sub(r"[^a-z]", "", val.lower())


def _rashi_matches(local_rashi_name: str, ext_sign: str) -> bool:
    l_norm = _norm_name(local_rashi_name)
    e_norm = _norm_name(ext_sign)
    if not e_norm:
        return False
    return e_norm in l_norm or l_norm in e_norm


def _nakshatra_matches(local_nak: str, ext_nak: str) -> bool:
    l_norm = _norm_name(local_nak)
    e_norm = _norm_name(ext_nak)
    if not e_norm:
        return False
    return l_norm == e_norm or e_norm in l_norm or l_norm in e_norm


def _missing_creds(provider: str, env_vars: List[str]) -> PanchangVerificationResult:
    return PanchangVerificationResult(
        provider=provider,
        status="credentials_missing",
        message=(
            f"Missing required environment variables for {provider}: "
            + ", ".join(env_vars)
            + ". Add them to your ~/.env or project .env file."
        ),
        required_env_vars=env_vars,
    )


async def verify_prokerala(
    birth: BirthDetails,
    local_chart: KundliChart,
    timeout_s: float = 15.0,
) -> PanchangVerificationResult:
    """Verify Kundli Nakshatra/Rashi/Lagna via Prokerala Astrology API v2."""
    client_id = os.getenv("PROKERALA_CLIENT_ID")
    client_secret = os.getenv("PROKERALA_CLIENT_SECRET")
    if not client_id or not client_secret:
        return _missing_creds("prokerala", ["PROKERALA_CLIENT_ID", "PROKERALA_CLIENT_SECRET"])

    dt_local = (
        birth.birth_datetime_local
        if birth.birth_datetime_local.tzinfo is not None
        else birth.birth_datetime_local.replace(tzinfo=ZoneInfo(birth.timezone_name))
    )
    ayanamsha_code = {"lahiri": 1, "raman": 3, "kp": 5}[birth.ayanamsha]

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        token_resp = await client.post(
            "https://api.prokerala.com/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
        )
        if token_resp.status_code != 200:
            return PanchangVerificationResult(
                provider="prokerala",
                status="error",
                message=f"Prokerala OAuth token request failed ({token_resp.status_code})",
            )
        token = token_resp.json()["access_token"]

        resp = await client.get(
            "https://api.prokerala.com/v2/astrology/kundli",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "ayanamsa": ayanamsha_code,
                "coordinates": f"{birth.latitude},{birth.longitude}",
                "datetime": dt_local.isoformat(),
            },
        )
        if resp.status_code != 200:
            return PanchangVerificationResult(
                provider="prokerala",
                status="error",
                message=f"Prokerala Kundli API failed ({resp.status_code}): {resp.text[:250]}",
            )
        data = resp.json().get("data", {})

    nak_info = data.get("nakshatra_details", {})
    ext_nak = nak_info.get("nakshatra", {}).get("name", "")
    ext_pada = str(nak_info.get("nakshatra", {}).get("pada", ""))
    ext_rashi = nak_info.get("chandra_rasi", {}).get("name", "")

    comparisons = [
        FieldComparison(
            field="Moon Nakshatra",
            local_value=local_chart.moon_nakshatra_name,
            external_value=ext_nak,
            matches=_nakshatra_matches(local_chart.moon_nakshatra_name, ext_nak),
        ),
        FieldComparison(
            field="Moon Pada",
            local_value=str(local_chart.moon_pada),
            external_value=ext_pada,
            matches=str(local_chart.moon_pada) == ext_pada,
        ),
        FieldComparison(
            field="Moon Rashi",
            local_value=RASHI_SHORT[local_chart.moon_rashi_idx],
            external_value=ext_rashi,
            matches=_rashi_matches(local_chart.moon_rashi_name, ext_rashi),
        ),
    ]
    all_ok = all(c.matches for c in comparisons)
    return PanchangVerificationResult(
        provider="prokerala",
        status="verified" if all_ok else "mismatch",
        message="All checked fields match Prokerala Panchang API."
        if all_ok
        else "One or more fields differed from Prokerala Panchang API.",
        comparisons=comparisons,
        raw_external_summary=nak_info,
    )


async def verify_astrologyapi(
    birth: BirthDetails,
    local_chart: KundliChart,
    timeout_s: float = 15.0,
) -> PanchangVerificationResult:
    """Verify planetary longitudes and astro details via AstrologyAPI."""
    user_id = os.getenv("ASTROLOGY_API_USER_ID")
    api_key = os.getenv("ASTROLOGY_API_KEY")
    if not user_id or not api_key:
        return _missing_creds("astrologyapi", ["ASTROLOGY_API_USER_ID", "ASTROLOGY_API_KEY"])

    dt_local = (
        birth.birth_datetime_local
        if birth.birth_datetime_local.tzinfo is not None
        else birth.birth_datetime_local.replace(tzinfo=ZoneInfo(birth.timezone_name))
    )
    offset_hours = (dt_local.utcoffset().total_seconds() / 3600.0) if dt_local.utcoffset() else 5.5
    payload = {
        "day": dt_local.day,
        "month": dt_local.month,
        "year": dt_local.year,
        "hour": dt_local.hour,
        "min": dt_local.minute,
        "lat": birth.latitude,
        "lon": birth.longitude,
        "tzone": offset_hours,
    }
    auth_token = base64.b64encode(f"{user_id}:{api_key}".encode()).decode()
    headers = {"Authorization": f"Basic {auth_token}"}

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        resp = await client.post(
            "https://json.astrologyapi.com/v1/planets",
            json=payload,
            headers=headers,
        )
        if resp.status_code != 200:
            return PanchangVerificationResult(
                provider="astrologyapi",
                status="error",
                message=f"AstrologyAPI request failed ({resp.status_code}): {resp.text[:250]}",
            )
        planets_ext = resp.json()

    comparisons: List[FieldComparison] = []
    max_arcmin = 0.0
    if isinstance(planets_ext, list):
        by_name = {str(p.get("name", "")).lower(): p for p in planets_ext}
        for pname, local_pos in local_chart.planets.items():
            ext_p = by_name.get(pname.lower())
            if not ext_p:
                continue
            ext_lon = float(ext_p.get("fullDegree", 0.0)) % 360.0
            diff_arcmin = round(_angular_diff_deg(local_pos.longitude, ext_lon) * 60.0, 3)
            max_arcmin = max(max_arcmin, diff_arcmin)
            comparisons.append(
                FieldComparison(
                    field=f"{pname} Longitude",
                    local_value=f"{local_pos.longitude:.4f}° ({NAKSHATRAS[local_pos.nakshatra_idx]})",
                    external_value=f"{ext_lon:.4f}° ({ext_p.get('nakshatra', '')})",
                    delta_arcmin=diff_arcmin,
                    matches=diff_arcmin <= 5.0,
                )
            )

    all_ok = bool(comparisons) and all(c.matches for c in comparisons)
    return PanchangVerificationResult(
        provider="astrologyapi",
        status="verified" if all_ok else "mismatch",
        message="Planetary longitudes verified within 5 arcminutes."
        if all_ok
        else "Discrepancy detected against AstrologyAPI.",
        comparisons=comparisons,
        max_longitude_diff_arcmin=round(max_arcmin, 3),
    )


async def verify_freeastrologyapi(
    birth: BirthDetails,
    local_chart: KundliChart,
    timeout_s: float = 15.0,
) -> PanchangVerificationResult:
    """Verify sidereal planetary positions via FreeAstrologyAPI."""
    api_key = os.getenv("FREE_ASTROLOGY_API_KEY")
    if not api_key:
        return _missing_creds("freeastrologyapi", ["FREE_ASTROLOGY_API_KEY"])

    dt_local = (
        birth.birth_datetime_local
        if birth.birth_datetime_local.tzinfo is not None
        else birth.birth_datetime_local.replace(tzinfo=ZoneInfo(birth.timezone_name))
    )
    offset_hours = (dt_local.utcoffset().total_seconds() / 3600.0) if dt_local.utcoffset() else 5.5
    payload = {
        "year": dt_local.year,
        "month": dt_local.month,
        "date": dt_local.day,
        "hours": dt_local.hour,
        "minutes": dt_local.minute,
        "seconds": dt_local.second,
        "latitude": birth.latitude,
        "longitude": birth.longitude,
        "timezone": offset_hours,
        "settings": {"observation_point": "geocentric", "ayanamsha": birth.ayanamsha},
    }

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        resp = await client.post(
            "https://json.freeastrologyapi.com/planets",
            json=payload,
            headers={"x-api-key": api_key, "Content-Type": "application/json"},
        )
        if resp.status_code != 200:
            return PanchangVerificationResult(
                provider="freeastrologyapi",
                status="error",
                message=f"FreeAstrologyAPI request failed ({resp.status_code}): {resp.text[:250]}",
            )
        body = resp.json()

    output = body.get("output", [])
    planet_map: Dict[str, Any] = {}
    if isinstance(output, list) and output:
        first = output[0]
        if isinstance(first, dict):
            planet_map = {k.lower(): v for k, v in first.items()}

    comparisons: List[FieldComparison] = []
    max_arcmin = 0.0
    for pname, local_pos in local_chart.planets.items():
        ext_p = planet_map.get(pname.lower())
        if not isinstance(ext_p, dict) or "fullDegree" not in ext_p:
            continue
        ext_lon = float(ext_p["fullDegree"]) % 360.0
        diff_arcmin = round(_angular_diff_deg(local_pos.longitude, ext_lon) * 60.0, 3)
        max_arcmin = max(max_arcmin, diff_arcmin)
        comparisons.append(
            FieldComparison(
                field=f"{pname} Longitude",
                local_value=f"{local_pos.longitude:.4f}°",
                external_value=f"{ext_lon:.4f}°",
                delta_arcmin=diff_arcmin,
                matches=diff_arcmin <= 5.0,
            )
        )

    all_ok = bool(comparisons) and all(c.matches for c in comparisons)
    return PanchangVerificationResult(
        provider="freeastrologyapi",
        status="verified" if all_ok else "mismatch",
        message="Planetary longitudes verified via FreeAstrologyAPI."
        if all_ok
        else "Could not verify all fields against FreeAstrologyAPI.",
        comparisons=comparisons,
        max_longitude_diff_arcmin=round(max_arcmin, 3),
    )


async def verify_nasa_jpl_horizons(
    birth: BirthDetails,
    local_chart: KundliChart,
    timeout_s: float = 20.0,
) -> PanchangVerificationResult:
    """Verify geocentric ecliptic Sun & Moon longitudes against NASA JPL Horizons (no API key needed)."""
    dt_utc = to_utc(birth.birth_datetime_local, birth.timezone_name)
    t_str = dt_utc.strftime("%Y-%m-%d %H:%M:%S")
    t_end = datetime.fromtimestamp(dt_utc.timestamp() + 60, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    comparisons: List[FieldComparison] = []
    max_arcmin = 0.0

    async with httpx.AsyncClient(timeout=timeout_s) as client:
        for body_name, horizons_cmd in (("Sun", "10"), ("Moon", "301")):
            params = {
                "format": "json",
                "COMMAND": f"'{horizons_cmd}'",
                "OBJ_DATA": "'NO'",
                "MAKE_EPHEM": "'YES'",
                "EPHEM_TYPE": "'OBSERVER'",
                "CENTER": "'500@399'",
                "START_TIME": f"'{t_str}'",
                "STOP_TIME": f"'{t_end}'",
                "STEP_SIZE": "'1 m'",
                "QUANTITIES": "'31'",
            }
            resp = await client.get("https://ssd.jpl.nasa.gov/api/horizons.api", params=params)
            if resp.status_code != 200:
                return PanchangVerificationResult(
                    provider="nasa_jpl_horizons",
                    status="error",
                    message=f"NASA JPL Horizons request failed ({resp.status_code})",
                )
            text = resp.json().get("result", "")
            m = re.search(r"\$\$SOE\s+[^\n]*?\s+([0-9]+\.[0-9]+)\s+([-+]?[0-9]+\.[0-9]+)", text)
            if not m:
                return PanchangVerificationResult(
                    provider="nasa_jpl_horizons",
                    status="error",
                    message=f"Could not parse Horizons output for {body_name}.",
                )
            tropical_ecl_lon = float(m.group(1))
            ext_sidereal_lon = (tropical_ecl_lon - local_chart.ayanamsha_deg) % 360.0
            local_lon = local_chart.planets[body_name].longitude
            diff_arcmin = round(_angular_diff_deg(local_lon, ext_sidereal_lon) * 60.0, 3)
            max_arcmin = max(max_arcmin, diff_arcmin)
            comparisons.append(
                FieldComparison(
                    field=f"{body_name} Sidereal Longitude",
                    local_value=f"{local_lon:.4f}°",
                    external_value=f"{ext_sidereal_lon:.4f}° (JPL - {local_chart.ayanamsha_name})",
                    delta_arcmin=diff_arcmin,
                    matches=diff_arcmin <= 2.0,
                )
            )

    all_ok = all(c.matches for c in comparisons)
    return PanchangVerificationResult(
        provider="nasa_jpl_horizons",
        status="verified" if all_ok else "mismatch",
        message="Sun and Moon sidereal longitudes verified against NASA JPL Horizons within 2 arcminutes."
        if all_ok
        else "Discrepancy detected against NASA JPL Horizons.",
        comparisons=comparisons,
        max_longitude_diff_arcmin=round(max_arcmin, 3),
    )


async def verify_kundli_with_provider(
    birth: BirthDetails,
    provider: ProviderName = "prokerala",
    local_chart: Optional[KundliChart] = None,
) -> PanchangVerificationResult:
    """Verify a birth chart against the selected external Panchang or astronomical API."""
    chart = local_chart or generate_kundli(birth)
    if provider == "prokerala":
        return await verify_prokerala(birth, chart)
    if provider == "astrologyapi":
        return await verify_astrologyapi(birth, chart)
    if provider == "freeastrologyapi":
        return await verify_freeastrologyapi(birth, chart)
    if provider == "nasa_jpl_horizons":
        return await verify_nasa_jpl_horizons(birth, chart)
    raise ValueError(f"Unsupported provider: {provider}")
