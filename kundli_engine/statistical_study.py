"""Combinatorial & Swiss Ephemeris statistical study of Ashtakoota (36-Guna) matching."""

from __future__ import annotations

import json
import math
import os
import random
import statistics
from datetime import datetime, timedelta, timezone
from typing import Dict, List

import swisseph as swe

from kundli_engine.matcher import score_moon_compatibility


def _sidereal_moon_lon(dt_utc: datetime) -> float:
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0.0, 0.0)
    jd = swe.julday(
        dt_utc.year,
        dt_utc.month,
        dt_utc.day,
        dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0,
    )
    xx, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
    return float(xx[0] % 360.0)


def _summarize_scores(scores: List[float], nadi_flags: List[bool], bhakoot_flags: List[bool]) -> Dict[str, object]:
    n = len(scores)
    sorted_s = sorted(scores)
    mean_v = statistics.mean(scores)
    sd_v = statistics.stdev(scores)
    med_v = statistics.median(scores)
    pass_18 = sum(1 for s in scores if s >= 18.0) / n
    pass_24 = sum(1 for s in scores if s >= 24.0) / n
    pass_28 = sum(1 for s in scores if s >= 28.0) / n

    # Histogram in 0.5-point or integer floor bins [0..36]
    hist: Dict[str, int] = {str(k): 0 for k in range(37)}
    for s in scores:
        b = min(36, max(0, int(round(s))))
        hist[str(b)] += 1

    return {
        "n_pairs": n,
        "mean": round(mean_v, 4),
        "sd": round(sd_v, 4),
        "median": round(med_v, 4),
        "min": round(sorted_s[0], 2),
        "max": round(sorted_s[-1], 2),
        "p_ge_18": round(pass_18, 4),
        "p_ge_24": round(pass_24, 4),
        "p_ge_28": round(pass_28, 4),
        "nadi_dosha_rate": round(sum(nadi_flags) / n, 4),
        "bhakoot_dosha_rate": round(sum(bhakoot_flags) / n, 4),
        "histogram_rounded": hist,
    }


def run_statistical_study(
    n_empirical: int = 3000,
    seed: int = 42,
    save_dir: str | None = None,
) -> Dict[str, object]:
    # 1. Exact uniform-longitude enumeration over all 108 x 108 = 11,664 Pada midpoints
    pada_span = 360.0 / 108.0
    padas = [(i + 0.5) * pada_span for i in range(108)]

    exact_scores_raw: List[float] = []
    exact_scores_cancel: List[float] = []
    exact_nadi_raw: List[bool] = []
    exact_nadi_cancel: List[bool] = []
    exact_bhakoot_raw: List[bool] = []
    exact_bhakoot_cancel: List[bool] = []

    for b_lon in padas:
        for g_lon in padas:
            r_raw = score_moon_compatibility(b_lon, g_lon, allow_dosha_cancellations=False)
            r_can = score_moon_compatibility(b_lon, g_lon, allow_dosha_cancellations=True)
            exact_scores_raw.append(r_raw.effective_total)
            exact_scores_cancel.append(r_can.effective_total)
            exact_nadi_raw.append(r_raw.nadi_dosha)
            exact_nadi_cancel.append(r_can.nadi_dosha)
            exact_bhakoot_raw.append(r_raw.bhakoot_dosha)
            exact_bhakoot_cancel.append(r_can.bhakoot_dosha)

    # 2. Real Swiss Ephemeris empirical cohort (1994-2002 random birth instants)
    rng = random.Random(seed)
    start_dt = datetime(1994, 1, 1, 0, 0, tzinfo=timezone.utc)
    span_seconds = int((datetime(2002, 12, 31, 23, 59, tzinfo=timezone.utc) - start_dt).total_seconds())

    emp_scores_raw: List[float] = []
    emp_scores_cancel: List[float] = []
    emp_nadi_raw: List[bool] = []
    emp_nadi_cancel: List[bool] = []
    emp_bhakoot_raw: List[bool] = []
    emp_bhakoot_cancel: List[bool] = []

    for _ in range(n_empirical):
        dt1 = start_dt + timedelta(seconds=rng.randint(0, span_seconds))
        dt2 = start_dt + timedelta(seconds=rng.randint(0, span_seconds))
        lon1 = _sidereal_moon_lon(dt1)
        lon2 = _sidereal_moon_lon(dt2)
        r_raw = score_moon_compatibility(lon1, lon2, allow_dosha_cancellations=False)
        r_can = score_moon_compatibility(lon1, lon2, allow_dosha_cancellations=True)
        emp_scores_raw.append(r_raw.effective_total)
        emp_scores_cancel.append(r_can.effective_total)
        emp_nadi_raw.append(r_raw.nadi_dosha)
        emp_nadi_cancel.append(r_can.nadi_dosha)
        emp_bhakoot_raw.append(r_raw.bhakoot_dosha)
        emp_bhakoot_cancel.append(r_can.bhakoot_dosha)

    report = {
        "exact_108x108_raw": _summarize_scores(exact_scores_raw, exact_nadi_raw, exact_bhakoot_raw),
        "exact_108x108_with_cancellations": _summarize_scores(
            exact_scores_cancel, exact_nadi_cancel, exact_bhakoot_cancel
        ),
        "swisseph_cohort_raw": _summarize_scores(emp_scores_raw, emp_nadi_raw, emp_bhakoot_raw),
        "swisseph_cohort_with_cancellations": _summarize_scores(
            emp_scores_cancel, emp_nadi_cancel, emp_bhakoot_cancel
        ),
    }

    if save_dir:
        res_dir = os.path.join(save_dir, "results")
        fig_dir = os.path.join(save_dir, "figures")
        os.makedirs(res_dir, exist_ok=True)
        os.makedirs(fig_dir, exist_ok=True)
        with open(os.path.join(res_dir, "ashtakoot_statistical_study.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        render_distribution_svg(
            os.path.join(fig_dir, "ashtakoot_score_distribution.svg"),
            report["exact_108x108_with_cancellations"],
            report["swisseph_cohort_with_cancellations"],
        )
    return report


def render_distribution_svg(out_path: str, exact: Dict[str, object], emp: Dict[str, object]) -> None:
    width, height = 880, 400
    pad_l, pad_r, pad_t, pad_b = 65, 30, 60, 55
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    ex_h = exact["histogram_rounded"]
    em_h = emp["histogram_rounded"]
    ex_n = exact["n_pairs"]
    em_n = emp["n_pairs"]

    ex_p = [ex_h[str(k)] / ex_n for k in range(37)]
    em_p = [em_h[str(k)] / em_n for k in range(37)]
    max_y = max(max(ex_p), max(em_p)) * 1.18

    def y_px(v: float) -> float:
        return pad_t + plot_h * (1.0 - v / max_y)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#0f172a"/>',
        '<text x="65" y="30" fill="#f8fafc" font-family="system-ui, sans-serif" font-size="17" font-weight="700">Ashtakoota 36-Guna Distribution: Exact 108x108 Enumeration vs. Swiss Ephemeris (1994-2002)</text>',
        f'<text x="65" y="48" fill="#94a3b8" font-family="system-ui, sans-serif" font-size="12">With classical Dosha cancellations: Mean = {emp["mean"]:.2f}/36, SD = {emp["sd"]:.2f}, P(Guna &gt;= 18) = {emp["p_ge_18"]*100:.1f}%</text>',
    ]

    for i in range(5):
        v = max_y * (i / 4.0)
        yp = y_px(v)
        lines.append(f'<line x1="{pad_l}" y1="{yp:.1f}" x2="{width - pad_r}" y2="{yp:.1f}" stroke="#1e293b" stroke-width="1"/>')
        lines.append(f'<text x="{pad_l - 8}" y="{yp + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="monospace" font-size="11">{v*100:.1f}%</text>')

    step = plot_w / 37.0
    bw = step * 0.68
    pts = []
    for k in range(37):
        bx = pad_l + k * step + step * 0.16
        by = y_px(em_p[k])
        bh = y_px(0.0) - by
        color = "#38bdf8" if k >= 18 else "#64748b"
        lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="1.5" fill="{color}" opacity="0.85"/>')
        pts.append((bx + bw / 2.0, y_px(ex_p[k])))
        if k % 3 == 0:
            lines.append(f'<text x="{bx + bw/2:.1f}" y="{height - pad_b + 18}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="11">{k}</text>')

    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    lines.append(f'<polyline fill="none" stroke="#f59e0b" stroke-width="2.2" points="{poly}"/>')

    # Threshold line at 18
    x18 = pad_l + 18 * step
    lines.append(f'<line x1="{x18:.1f}" y1="{pad_t}" x2="{x18:.1f}" y2="{height - pad_b}" stroke="#22c55e" stroke-width="1.5" stroke-dasharray="4,3"/>')
    lines.append(f'<text x="{x18 + 5:.1f}" y="{pad_t + 14}" fill="#4ade80" font-family="monospace" font-size="11">18/36 Threshold</text>')

    lines.append(f'<text x="{pad_l + plot_w/2:.1f}" y="{height - 14}" text-anchor="middle" fill="#cbd5e1" font-family="system-ui, sans-serif" font-size="12">Ashtakoota Score (0 to 36 Gunas) | Bars: Swiss Ephemeris (n=3,000) | Line: Exact 11,664 Pada Pairs</text>')
    lines.append('</svg>')

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rep = run_statistical_study(save_dir=root)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "histogram_rounded"} for k, v in rep.items()}, indent=2))
