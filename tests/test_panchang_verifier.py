"""Tests for External Panchang API verification adapters (credentials check & mocked responses)."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kundli_engine.ephemeris import generate_kundli
from kundli_engine.models import BirthDetails
from kundli_engine.panchang_verifier import verify_kundli_with_provider


def _sample_birth() -> BirthDetails:
    return BirthDetails(
        birth_datetime_local=datetime(1995, 5, 15, 10, 30),
        latitude=28.6139,
        longitude=77.2090,
        timezone_name="Asia/Kolkata",
    )


def test_missing_credentials_reported_safely(monkeypatch):
    monkeypatch.delenv("PROKERALA_CLIENT_ID", raising=False)
    monkeypatch.delenv("PROKERALA_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("ASTROLOGY_API_USER_ID", raising=False)
    monkeypatch.delenv("ASTROLOGY_API_KEY", raising=False)
    monkeypatch.delenv("FREE_ASTROLOGY_API_KEY", raising=False)

    import asyncio

    birth = _sample_birth()
    res_prok = asyncio.run(verify_kundli_with_provider(birth, provider="prokerala"))
    assert res_prok.status == "credentials_missing"
    assert "PROKERALA_CLIENT_ID" in res_prok.required_env_vars

    res_astro = asyncio.run(verify_kundli_with_provider(birth, provider="astrologyapi"))
    assert res_astro.status == "credentials_missing"

    res_free = asyncio.run(verify_kundli_with_provider(birth, provider="freeastrologyapi"))
    assert res_free.status == "credentials_missing"


def test_prokerala_verification_with_mocked_http(monkeypatch):
    import asyncio
    from kundli_engine.constants import RASHI_SHORT

    monkeypatch.setenv("PROKERALA_CLIENT_ID", "test_id")
    monkeypatch.setenv("PROKERALA_CLIENT_SECRET", "test_secret")

    birth = _sample_birth()
    local_chart = generate_kundli(birth)

    token_resp = MagicMock(status_code=200)
    token_resp.json.return_value = {"access_token": "mock_tok"}

    kundli_resp = MagicMock(status_code=200)
    kundli_resp.json.return_value = {
        "data": {
            "nakshatra_details": {
                "nakshatra": {"name": local_chart.moon_nakshatra_name, "pada": local_chart.moon_pada},
                "chandra_rasi": {"name": RASHI_SHORT[local_chart.moon_rashi_idx]},
            }
        }
    }

    mock_client = AsyncMock()
    mock_client.post.return_value = token_resp
    mock_client.get.return_value = kundli_resp
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_client)
    mock_cm.__aexit__ = AsyncMock(return_value=None)

    with patch("kundli_engine.panchang_verifier.httpx.AsyncClient", return_value=mock_cm):
        res = asyncio.run(verify_kundli_with_provider(birth, provider="prokerala", local_chart=local_chart))

    assert res.status == "verified"
    assert len(res.comparisons) == 3
    assert all(c.matches for c in res.comparisons)


def test_nasa_jpl_horizons_parser_with_mocked_http():
    import asyncio

    birth = _sample_birth()
    local_chart = generate_kundli(birth)
    sun_trop = (local_chart.planets["Sun"].longitude + local_chart.ayanamsha_deg) % 360.0
    moon_trop = (local_chart.planets["Moon"].longitude + local_chart.ayanamsha_deg) % 360.0

    def fake_get(url, params=None):
        cmd = params["COMMAND"]
        lon = sun_trop if "'10'" in cmd else moon_trop
        resp = MagicMock(status_code=200)
        resp.json.return_value = {
            "result": f"$$SOE\n 1995-May-15 05:00     {lon:.7f}  0.1234567\n$$EOE\n"
        }
        return resp

    mock_client = AsyncMock()
    mock_client.get.side_effect = fake_get
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_client)
    mock_cm.__aexit__ = AsyncMock(return_value=None)

    with patch("kundli_engine.panchang_verifier.httpx.AsyncClient", return_value=mock_cm):
        res = asyncio.run(
            verify_kundli_with_provider(birth, provider="nasa_jpl_horizons", local_chart=local_chart)
        )

    assert res.status == "verified"
    assert res.max_longitude_diff_arcmin < 0.1
