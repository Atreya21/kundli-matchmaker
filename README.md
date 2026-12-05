# Kundli Matchmaker: Reverse Timeframe Discovery & Ashtakoota Statistical Engine

A computational Vedic astronomy, matchmaking API, and statistical compatibility project built with `pyswisseph` (Swiss Ephemeris, Lahiri/Raman/KP Ayanamsha), FastAPI, SQLAlchemy, and a browser UI.

## What It Does

1. **Reverse Timeframe Discovery (`POST /timeframe/search`):** Instead of only comparing two fixed birth charts, sweeps an entire partner age range using Swiss Ephemeris, binary-searches exact Nakshatra/Rashi/Vashya boundaries, evaluates Manglik compatibility, and ranks optimal partner birth windows.
2. **Full Sidereal Kundli & 36-Guna Ashtakoota Engine (`POST /kundli/generate`, `POST /matches/kundli-compare`):** Computes Lagna, 9 Grahas, Panchang (Vara, Tithi, Paksha, Nakshatra, Yoga, Karana), Vimshottari Dasha balance, Manglik analysis, and 8-Koota compatibility with classical Nadi/Bhakoot/Manglik Dosha cancellation rules.
3. **Interactive Web UI (`GET /`):** Single-page interface for Reverse Timeframe Search, Kundli Comparison, Chart Inspection, and the 36-Guna Statistical Study.
4. **Combinatorial & Swiss Ephemeris Statistical Study (`kundli_engine/statistical_study.py`):** Compares exact enumeration across all $108 \times 108 = 11{,}664$ Nakshatra-Pada pairs against $3{,}000$ random birth pairs (1994–2002) under Lahiri Swiss Ephemeris.

![Ashtakoota 36-Guna Distribution](figures/ashtakoot_score_distribution.svg)

### Statistical Study Summary (Verified Output)

| Regime | Pairs | Mean / 36 | SD | $P(\text{Guna} \ge 18)$ | $P(\text{Guna} \ge 24)$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Exact $108 \times 108$ (Raw) | 11,664 | 20.85 | 5.99 | 69.65% | 36.66% |
| Exact $108 \times 108$ (With Cancellations) | 11,664 | 23.42 | 6.45 | 81.19% | 54.91% |
| Swiss Ephemeris 1994–2002 (Raw) | 3,000 | 20.90 | 5.97 | 69.27% | 36.53% |
| Swiss Ephemeris 1994–2002 (With Cancellations) | 3,000 | 23.45 | 6.41 | 80.67% | 55.47% |

### Cross-Verification Against Drik Panchang
Verified on `15 May 1999, 10:30 AM IST, New Delhi`:
- **Moon:** `Mesha (Aries)`, `Bharani Pada 4` (`25.858 deg`) — matches Drik Panchang (Bharani up to 11:47 AM, Mesha up to 5:00 PM).
- **Sun:** `Vrishabha (Taurus)` (`30.097 deg`) — matches Drik Panchang (entered Vrishabha at 8:20 AM).
- **Tithi / Paksha:** `Amavasya (Krishna Paksha)` — matches Drik Panchang (Amavasya up to 5:35 PM).

## Quick Start & Tests

```bash
.venv/bin/pytest -v
.venv/bin/uvicorn api.app:app --reload
```

Open `http://127.0.0.1:8000` for the web UI or `http://127.0.0.1:8000/docs` for Swagger API docs.

---
Atreya Ghoshal · [atreya21.github.io](https://atreya21.github.io)
