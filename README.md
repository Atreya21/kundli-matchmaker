# Kundli Matchmaker: Reverse Timeframe Discovery, Matchmaking & 36-Guna Statistical Engine

**Live Interactive Web App:** [https://atreya21.github.io/kundli-matchmaker/](https://atreya21.github.io/kundli-matchmaker/)

A computational Vedic astronomy, matchmaking API, and statistical compatibility project built with `pyswisseph` (Swiss Ephemeris, Lahiri/Raman/KP Ayanamsha), FastAPI, SQLAlchemy, and an interactive browser UI.

---

## Core Features

1. **Reverse Timeframe Discovery (`POST /timeframe/search`):** Enter your birth details (with automatic **Country -> State -> City** latitude/longitude/timezone lookup) and sweep either a **Preferred Partner Age Range** or a **Custom Date Range**. Results are organized into **Score-Wise Divisions in descending order** (`33.0`, `32.5`, `32.0`, ...) with **Page 1, Page 2, Page 3** pagination and intra-day Lagna slots.
2. **Full Sidereal Kundli & 36-Guna Ashtakoota Engine (`POST /kundli/generate`, `POST /matches/kundli-compare`):** Computes Lagna, 9 Grahas, Panchang (Vara, Tithi, Paksha, Nakshatra, Yoga, Karana), Vimshottari Dasha balance, Manglik analysis, and all 8 Kootas with classical Nadi, Bhakoot, and Manglik cancellation rules.
3. **Registered User Matchmaking (`POST /users/register`, `POST /matches/find/{user_id}`):** Stores user profiles and precomputed Kundlis in SQLite so newly registered users can immediately discover compatible matches across registered members.
4. **Cross-Verified Against Drik Panchang:** Verified on `15 May 1999, 10:30 AM IST, New Delhi` — Moon (`Mesha`, `Bharani Pada 4`, `25.858 deg`), Sun (`Vrishabha`, `30.097 deg`), and Tithi (`Amavasya Krishna Paksha`) match Drik Panchang transitions.

---

## Combinatorial & Swiss Ephemeris Distribution of 36-Guna Scores

![Ashtakoota 36-Guna Distribution](figures/ashtakoot_score_distribution.svg)

### Purpose of This Statistical Study
Rather than treating Vedic compatibility scores as isolated numbers, this study (`kundli_engine/statistical_study.py`) measures the exact baseline probability distribution of 36-Guna scores across random human birth pairings:

- **Blue & Slate Bars (Swiss Ephemeris Cohort, $n = 3{,}000$):** Empirical histogram of $3{,}000$ randomly sampled birth-date pairs across 1994–2002 using true Lahiri sidereal Moon longitudes. Blue bars highlight scores $\ge 18/36$ (traditional compatibility threshold); slate bars mark scores $< 18/36$.
- **Orange Line (Exact $108 \times 108 = 11{,}664$ Pada Enumeration):** Exact theoretical distribution computed by enumerating every possible Nakshatra-Pada pair. Its tight alignment with the empirical bars confirms that real lunar motion induces nearly uniform Nakshatra coverage over multi-year cohorts.
- **Green Dashed Line ($18/36$ Threshold) & Dosha Cancellation Effect:** Without classical Dosha cancellations, the mean score is **20.90 / 36** (`69.27%` pass $\ge 18$, `36.53%` reach $\ge 24$). Applying traditional Nadi and Bhakoot cancellation rules shifts the mean to **23.45 / 36**, raising the $\ge 18$ pass rate to **80.67%** and the $\ge 24$ rate to **55.47%**.

| Regime | Pairs | Mean / 36 | SD | $P(\text{Guna} \ge 18)$ | $P(\text{Guna} \ge 24)$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Exact $108 \times 108$ (Raw) | 11,664 | 20.85 | 5.99 | 69.65% | 36.66% |
| Exact $108 \times 108$ (With Cancellations) | 11,664 | 23.42 | 6.45 | 81.19% | 54.91% |
| Swiss Ephemeris 1994–2002 (Raw) | 3,000 | 20.90 | 5.97 | 69.27% | 36.53% |
| Swiss Ephemeris 1994–2002 (With Cancellations) | 3,000 | 23.45 | 6.41 | 80.67% | 55.47% |

---

## Local Backend & Tests

```bash
.venv/bin/pytest -v
.venv/bin/uvicorn api.app:app --reload
```

Open `http://127.0.0.1:8000` for the full FastAPI + SQLite web app or `http://127.0.0.1:8000/docs` for Swagger API docs.

---
Atreya Ghoshal · [atreya21.github.io](https://atreya21.github.io)
