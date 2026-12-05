# Kundli Matchmaker: Reverse Timeframe Discovery, Matchmaking & 36-Guna Statistical Engine

**Live Interactive Web App (GitHub Pages):** [https://atreya21.github.io/kundli-matchmaker/](https://atreya21.github.io/kundli-matchmaker/)

A computational Vedic astronomy, privacy-first matchmaking platform, and statistical compatibility project built with `pyswisseph` (Swiss Ephemeris, Lahiri/Raman/KP Ayanamsha), FastAPI, SQLAlchemy (PostgreSQL / SQLite), and an interactive browser UI.

---

## Core Features

1. **Reverse Timeframe Discovery (`POST /timeframe/search`):** Enter your birth details (with automatic **Country -> State -> City** latitude/longitude/timezone lookup) and sweep either a **Preferred Partner Age Range** or a **Custom Date Range**. Results are organized into **Score-Wise Divisions in descending order** with **Page 1, Page 2, Page 3** pagination and intra-day Lagna slots.
2. **Full Sidereal Kundli & 36-Guna Ashtakoota Engine (`POST /kundli/generate`, `POST /matches/kundli-compare`):** Computes Lagna, 9 Grahas, Panchang (Vara, Tithi, Paksha, Nakshatra, Yoga, Karana), Vimshottari Dasha balance, Manglik analysis, and all 8 Kootas — displaying both **Guna Score (Standard / AstroTalk)** and **With Dosha Cancellation** side-by-side.
3. **Private Cross-Device Matchmaking & Mutual-Consent Chat (`POST /users/register`, `POST /matches/find/me`, `POST /chat/send`):** Supports 3 profile photos, City/Age/Diet/Education filters, mutual-interest gating (chat unlocks only after both users accept), Block/Unmatch (`POST /matches/block`), and 4-second live chat polling.
4. **Cross-Verified Against Drik Panchang & AstroTalk:**
   - **Drik Panchang (`15 May 1999, 10:30 AM IST, New Delhi`):** Moon (`Mesha`, `Bharani Pada 4`, `25.858 deg`), Sun (`Vrishabha`, `30.097 deg`), and Tithi (`Amavasya Krishna Paksha`) match Drik Panchang transitions.
   - **AstroTalk (`14 Jan 2005 12:00 PM Siuri` vs `24 Apr 2005 1:44 PM New Delhi`):** Matches all 8 Kootas identically (`Varna 1`, `Vashya 2`, `Tara 1.5`, `Yoni 1`, `Maitri 5`, `Gana 6`, `Bhakoot 0`, `Nadi 8` -> **`24.5 / 36` Raw**; **`31.5 / 36`** with friendly-lord Bhakoot cancellation).

---

## Combinatorial & Swiss Ephemeris Distribution of 36-Guna Scores

![Ashtakoota 36-Guna Distribution](figures/ashtakoot_score_distribution.svg)

### Purpose & Methodology
This study (`kundli_engine/statistical_study.py`) quantifies the exact baseline probability distribution of 36-Guna compatibility scores across random human birth pairings, comparing exact discrete combinatorics ($108 \times 108 = 11{,}664$ Nakshatra-Pada pairs) against $n = 3{,}000$ real birth pairings (1994–2002) computed via the Lahiri Swiss Ephemeris.

| Regime | Pairs | Mean / 36 | SD | Median | $P(\text{Guna} \ge 18)$ | $P(\text{Guna} \ge 24)$ | $P(\text{Guna} \ge 28)$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact $108 \times 108$ (Raw) | 11,664 | 20.52 | 5.91 | 21.0 | 67.03% | 33.83% | 10.41% |
| Exact $108 \times 108$ (With Cancellations) | 11,664 | 23.09 | 6.29 | 24.5 | 80.08% | 53.78% | 24.13% |
| Swiss Ephemeris 1994–2002 (Raw) | 3,000 | 20.58 | 5.89 | 21.0 | 67.20% | 34.30% | 11.67% |
| Swiss Ephemeris 1994–2002 (With Cancellations) | 3,000 | 23.12 | 6.26 | 24.5 | 79.83% | 54.57% | 24.63% |

### Statistical Interpretation & Key Findings
1. **Multimodal (Sawtooth) Score Distribution:** Unlike a smooth Gaussian bell curve, 36-Guna scores cluster into sharp discrete peaks (near 18, 20, 24, 26, and 28) because the two heaviest Kootas — **Bhakoot** (7 points) and **Nadi** (8 points) — act as binary all-or-nothing jumps.
2. **Validation of Astronomical Null Model:** The 3,000-pair Swiss Ephemeris cohort ($\text{Mean} = 20.58$, $\text{SD} = 5.89$, $P(\ge 18) = 67.20\%$) aligns closely with exact $108 \times 108$ enumeration ($\text{Mean} = 20.52$, $\text{SD} = 5.91$, $P(\ge 18) = 67.03\%$), proving that real ecliptic lunar motion over multi-year cohorts induces near-uniform Nakshatra-Pada occupancy.
3. **Structural Dosha Incidence & *Parihara* Shift:** By combinatorics, **33.33%** of random pairs trigger Nadi Dosha and **50.00%** trigger raw Bhakoot Dosha (`34.63%` and `48.93%` empirically). Applying classical Bhakoot and Nadi cancellation rules increases the mean by **+2.57 points** ($20.52 \to 23.09$), lifts the $\ge 18/36$ pass rate from **67.03% to 80.08%**, and more than doubles $\ge 28/36$ matches (**10.41% $\to$ 24.13%**).
4. **Practical Matchmaking Implication:** Reporting both **Raw Guna** (matching AstroTalk's `24.5/36` benchmark) and **Dosha-Cancelled Effective Guna** (`31.5/36`) prevents falsely discarding compatible charts solely due to uncancelled 5-9 Bhakoot flags.

---

## Privacy & Security Architecture
- **Personal PIN Hashing:** User PINs are hashed with salted PBKDF2-HMAC-SHA256 (`reset_otp_hash` and `pin_hash`); plaintext PINs are never stored or returned.
- **Private Match Access:** Users authenticate via Email + PIN (`POST /matches/find/me`) to view only their own matches; email addresses of other users are masked, and blocked users (`POST /matches/block`) are excluded from match results and chat.
- **Mutual-Consent Chat & Self-Service Deletion:** Direct messaging (`POST /chat/send`) is strictly gated on mutual acceptance by both users, and users can permanently delete their account and associated data via `POST /users/delete/me`.
- **Cloud PostgreSQL Ready:** Configured with `render.yaml` + `DATABASE_URL` (Neon PostgreSQL) with no hardcoded secrets in version control.

---

## Local Backend & Tests

```bash
.venv/bin/pytest -v
.venv/bin/uvicorn api.app:app --reload
```

Open `http://127.0.0.1:8000` for the full FastAPI web app or `http://127.0.0.1:8000/docs` for Swagger API docs.

---
Atreya Ghoshal · [atreya21.github.io](https://atreya21.github.io)

