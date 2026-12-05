# Kundli Matchmaker — Reverse Timeframe Discovery, Panchang Verification & Ashtakoota Statistics

A FastAPI + Swiss Ephemeris (`pyswisseph`) engine and web interface for Indian Vedic compatibility analysis, featuring **reverse birth-timeframe discovery**, **36-Guna Ashtakoota scoring with classical Dosha cancellations**, **independent ephemeris verification** (Drik Panchang & NASA JPL Horizons), and **exact combinatorial statistics** across all $108 \times 108 = 11{,}664$ Nakshatra-Pada pairs.

## What Makes It Different

1. **Reverse Timeframe Discovery (`POST /timeframe/search`):** Instead of only comparing two fixed birth charts, the engine takes a seeker's chart and a partner age window `[min_age, max_age]`, sweeps Moon longitudes across multi-year Swiss Ephemeris timelines, binary-searches exact Nakshatra/Rashi/Vashya boundaries, checks Chandra-Manglik compatibility, and ranks compatible birth windows.
2. **Exact Ashtakoota Combinatorial & Ephemeris Statistics (`GET /analytics/ashtakoota-distribution`):**
   - Exact enumeration over all $108 \times 108 = 11{,}664$ Nakshatra-Pada pairs:
     - Raw Guna Mean: `20.8531 / 36` ($P(\text{raw} \ge 18) = 69.65\%$)
     - Effective Guna Mean (with classical Dosha cancellations): `23.4235 ± 6.4447` (median `24.5`)
     - Thresholds: $P(\text{Guna} \ge 18) = 81.19\%$, $P(\text{Guna} \ge 24) = 54.91\%$, $P(\text{Guna} \ge 28) = 26.65\%$, $P(\text{Guna} \ge 32) = 8.21\%$
     - Exact Dosha rates: Nadi Dosha `33.33%` (`5.25%` cancelled); Bhakoot Dosha `50.00%` (`69.44%` cancelled by Graha Maitri $\ge 4$).
   - 5-year Swiss Ephemeris daily cohort check (`1995–2000`, `1,826` days): Nakshatra uniformity $\chi^2_{26} = 4.0854$.
3. **Drik Panchang Ephemeris Cross-Check (Dec 5, 2026, New Delhi, Lahiri Ayanamsha):**
   - Matches Drik Panchang transitions on the exact date: `Saubhagya -> Shobhana` Yoga (`07:53 IST`), `Chitra -> Swati` Nakshatra (`11:48 IST`), and `Krishna Dwadashi` (`Kaulava -> Taitila` Karana around `12:51 IST`).

## Quick Start

```bash
.venv/bin/uvicorn api.app:app --reload
```

- Interactive Web UI: `http://127.0.0.1:8000/`
- Swagger API Docs: `http://127.0.0.1:8000/docs`
- Run Test Suite (`15 passed`): `.venv/bin/pytest -v`

---
Atreya Ghoshal · B.Sc. (Hons.) Mathematics, Manipal University Jaipur · [atreya21.github.io](https://atreya21.github.io)
