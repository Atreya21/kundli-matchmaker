# Kundli Matchmaker: Reverse Timeframe Discovery, Matchmaking & 36-Guna Statistical Engine

**Live Interactive Web App (Full-Stack FastAPI + Neon PostgreSQL):** [https://kundli-matchmaker.onrender.com/](https://kundli-matchmaker.onrender.com/) *(Free-tier cloud instance: initial cold-start wake-up takes ~30–50s if idle)*  
**Static Client-Side Mirror (GitHub Pages):** [https://atreya21.github.io/kundli-matchmaker/](https://atreya21.github.io/kundli-matchmaker/) *(Instant load, client-side only)*

A computational Vedic astronomy, privacy-first matchmaking platform, and finite-sample statistical compatibility project built with `pyswisseph` (Swiss Ephemeris, Lahiri/Raman/KP Ayanamsha), FastAPI, SQLAlchemy (PostgreSQL / SQLite), and an interactive browser UI.

---

## Core Features

1. **Reverse Timeframe Discovery (`POST /timeframe/search`):** Enter your birth details (with automatic **Country -> State -> City** latitude/longitude/timezone lookup) and sweep either a **Preferred Partner Age Range** or a **Custom Date Range**. Uses $O(\log N)$ binary boundary search on sidereal Moon transitions to organize all matching windows into **Score-Wise Divisions in descending order** with **Page 1, Page 2, Page 3** pagination and intra-day Lagna slots.
2. **Full Sidereal Kundli & 36-Guna Ashtakoota Engine (`POST /kundli/generate`, `POST /matches/kundli-compare`):** Computes Lagna, 9 Grahas, Panchang (Vara, Tithi, Paksha, Nakshatra, Yoga, Karana), Vimshottari Dasha balance, Manglik analysis, and all 8 Kootas — displaying both **Guna Score (Standard / AstroTalk)** and **With Dosha Cancellation** side-by-side.
3. **Private Cross-Device Matchmaking & Mutual-Consent Chat (`POST /users/register`, `POST /matches/find/me`, `POST /chat/send`):** Supports 3 profile photos, City/Age/Diet/Education filters, mutual-interest gating (chat unlocks only after both users accept), Block/Unmatch (`POST /matches/block`), and 4-second live chat polling backed by Neon PostgreSQL.
4. **Cross-Verified Against Drik Panchang & AstroTalk:**
   - **Drik Panchang (`15 May 1999, 10:30 AM IST, New Delhi`):** Moon (`Mesha`, `Bharani Pada 4`, `25.858 deg`), Sun (`Vrishabha`, `30.097 deg`), and Tithi (`Amavasya Krishna Paksha`) match Drik Panchang transitions.
   - **AstroTalk (`14 Jan 2005 12:00 PM Siuri` vs `24 Apr 2005 1:44 PM New Delhi`):** Matches all 8 Kootas identically (`Varna 1`, `Vashya 2`, `Tara 1.5`, `Yoni 1`, `Maitri 5`, `Gana 6`, `Bhakoot 0`, `Nadi 8` -> **`24.5 / 36` Raw**; **`31.5 / 36`** with friendly-lord Bhakoot cancellation).

---

## Combinatorial & Swiss Ephemeris Distribution of 36-Guna Scores

![Ashtakoota 36-Guna Distribution](figures/ashtakoot_score_distribution.svg)

### Statistical Formulation & Null Model
Let $\Omega = \mathbb{Z}_{108} \times \mathbb{Z}_{108}$ ($|\Omega| = 11{,}664$) denote the finite discrete space of ordered Nakshatra-Pada pairs $(p_1, p_2)$, and let the composite Ashtakoota score be the additive functional
$$S(p_1, p_2) = \sum_{k=1}^{8} W_k(p_1, p_2) \in [0, 36],$$
where $W_k$ denotes the $k$-th Koota sub-score (Varna $=1$, Vashya $=2$, Tara $=3$, Yoni $=4$, Graha Maitri $=5$, Gana $=6$, Bhakoot $=7$, Nadi $=8$). In `kundli_engine/statistical_study.py`, we compare:
1. **Exact Combinatorial Measure ($\mathbb{P}_{\text{exact}}$):** Full enumeration of all $108 \times 108 = 11{,}664$ pairs under uniform occupancy.
2. **Empirical Astronomical Measure ($\hat{\mathbb{P}}_{n}$, $n = 3{,}000$):** Monte Carlo sampling of $3{,}000$ random birth-date pairings across 1994–2002 evaluated via true Lahiri sidereal lunar longitudes (`pyswisseph`).

| Regime | Pairs | Mean ($\hat{\mu}$) | SD ($\hat{\sigma}$) | Median | $P(S \ge 18)$ | $P(S \ge 24)$ | $P(S \ge 28)$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact $108 \times 108$ (Raw) | 11,664 | 20.52 | 5.91 | 21.0 | 67.03% | 33.83% | 10.41% |
| Exact $108 \times 108$ (With Cancellations) | 11,664 | 23.09 | 6.29 | 24.5 | 80.08% | 53.78% | 24.13% |
| Swiss Ephemeris 1994–2002 (Raw) | 3,000 | 20.58 | 5.89 | 21.0 | 67.20% | 34.30% | 11.67% |
| Swiss Ephemeris 1994–2002 (With Cancellations) | 3,000 | 23.12 | 6.26 | 24.5 | 79.83% | 54.57% | 24.63% |

### Statistical Interpretation & Key Findings
1. **Non-Gaussian Multimodality Induced by Heavy-Weight Binary Jumps:** The empirical and exact PMFs exhibit pronounced sawtooth peaks (around $18, 20, 24, 26, 28$) rather than Gaussian unimodality because the two largest summands — **Bhakoot** ($W_7 \in \{0, 7\}$) and **Nadi** ($W_8 \in \{0, 8\}$) — contribute $41.7\%$ of the total scale as discrete Bernoulli jumps.
2. **Equivalence of Astronomical & Uniform Discrete Null Models:** The empirical Swiss Ephemeris moments ($\hat{\mu} = 20.58, \hat{\sigma} = 5.89$) match exact combinatorial moments ($\mu = 20.52, \sigma = 5.91$) within standard Monte Carlo error ($\text{SE}(\hat{\mu}) \approx \sigma / \sqrt{3000} \approx 0.108$), confirming that Keplerian lunar motion induces asymptotically uniform Nakshatra-Pada coverage over multi-year cohorts.
3. **Conditional Shift Under Classical *Parihara* (Dosha Cancellation):** Under raw scoring, structural Dosha incidence is $\mathbb{P}(\text{Nadi Dosha}) = 33.33\%$ ($34.63\%$ empirical) and $\mathbb{P}(\text{Bhakoot Dosha}) = 50.00\%$ ($48.93\%$ empirical). Applying classical cancellation rules yields an expected gain of $\Delta\mu = +2.57$ points ($20.52 \to 23.09$), lifts the $\ge 18/36$ acceptance probability from **67.03% to 80.08%**, and more than doubles upper-tail $\ge 28/36$ matches (**10.41% $\to$ 24.13%**).
4. **Decision-Theoretic Takeaway:** Because half of all random pairings incur raw Bhakoot Dosha, reporting both **Raw Guna** (matching AstroTalk's `24.5/36` benchmark) and **Dosha-Cancelled Effective Guna** (`31.5/36`) prevents high Type-I rejection error on otherwise compatible charts.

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

