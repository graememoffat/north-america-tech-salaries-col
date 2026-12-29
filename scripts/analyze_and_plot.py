#!/usr/bin/env python3
"""Analyze CBRE 2026 tech salaries vs. Nov 2026 metro home values and render a standalone SVG scatter plot."""

import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "north_america_tech_salaries_housing_2026.csv"
OUT_SVG = ROOT / "output" / "salaries_vs_home_prices.svg"


def load_data(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            wage = float(r["avg_tech_industry_wage_usd"])
            home = float(r["home_price_usd"])
            rows.append(
                {
                    "rank": int(r["rank"]),
                    "market": r["market"],
                    "country": r["country"],
                    "market_size": r["market_size"],
                    "score": float(r["cbre_score"]),
                    "workforce": int(r["tech_workforce_2025"]),
                    "wage": wage,
                    "home": home,
                    "ratio": home / wage,
                    "home_local": float(r["home_price_local"]),
                    "currency": r["local_currency"],
                }
            )
    return rows


def ols_regression(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    mx = statistics.mean(xs)
    my = statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    r = sxy / math.sqrt(sxx * syy)
    return slope, intercept, r


def print_summary(rows: list[dict]) -> None:
    us = [r for r in rows if r["country"] == "US"]
    ca = [r for r in rows if r["country"] == "Canada"]

    print(f"Total markets: {len(rows)} ({len(us)} U.S., {len(ca)} Canada)")
    for label, grp in [("All 50", rows), ("U.S. (42)", us), ("Canada (8)", ca)]:
        med_w = statistics.median(r["wage"] for r in grp)
        med_h = statistics.median(r["home"] for r in grp)
        med_r = statistics.median(r["ratio"] for r in grp)
        _, _, corr = ols_regression([r["wage"] for r in grp], [r["home"] for r in grp])
        print(
            f"  {label:10s} | Median Wage: ${med_w:,.0f} | Median Home: ${med_h:,.0f} "
            f"| Median Ratio: {med_r:.2f}x | r = {corr:.2f}"
        )

    by_ratio = sorted(rows, key=lambda r: r["ratio"])
    print("\nMost affordable (lowest Home Price / Tech Wage):")
    for r in by_ratio[:7]:
        print(f"  {r['market']:22s} ({r['country']:6s}) | ${r['wage']:>7,.0f} | ${r['home']:>9,.0f} | {r['ratio']:.2f}x")

    print("\nLeast affordable (highest Home Price / Tech Wage):")
    for r in by_ratio[-7:][::-1]:
        print(f"  {r['market']:22s} ({r['country']:6s}) | ${r['wage']:>7,.0f} | ${r['home']:>9,.0f} | {r['ratio']:.2f}x")


def render_svg(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 960, 600
    ml, mr, mt, mb = 85, 35, 62, 68
    pw, ph = w - ml - mr, h - mt - mb

    # Flipped axes: Typical Home Value on X, Avg. Tech-Industry Wage on Y
    x_min, x_max = 150000, 1350000
    y_min, y_max = 60000, 225000

    def sx(val: float) -> float:
        return ml + (val - x_min) / (x_max - x_min) * pw

    def sy(val: float) -> float:
        return mt + ph - (val - y_min) / (y_max - y_min) * ph

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'style="font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif; background:#ffffff;">',
        f'<text x="{ml}" y="28" font-size="18" font-weight="700" fill="#0f172a">'
        "Tech Salaries vs. Home Prices, North American Metros (2026)</text>",
        f'<text x="{ml}" y="47" font-size="12" fill="#475569">'
        "Typical Home Value (Zillow ZHVI &amp; CREA MLS HPI, Nov 2026, USD) vs. Tech-Industry Avg. Wage (CBRE Scoring Tech Talent 2026)</text>",
    ]

    # Gridlines
    for xtick in range(200000, 1300001, 200000):
        gx = sx(xtick)
        parts.append(f'<line x1="{gx:.1f}" y1="{mt}" x2="{gx:.1f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        lbl = f"${xtick/1e6:.1f}M" if xtick >= 1000000 else f"${xtick//1000}k"
        parts.append(
            f'<text x="{gx:.1f}" y="{mt+ph+20}" text-anchor="middle" font-size="11" fill="#475569">{lbl}</text>'
        )
    for ytick in range(75000, 225001, 25000):
        gy = sy(ytick)
        parts.append(f'<line x1="{ml}" y1="{gy:.1f}" x2="{ml+pw}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{ml-10}" y="{gy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">${ytick//1000}k</text>')

    # Ratio iso-lines (home = mult * wage -> 3x, 5x, 8x)
    for mult, label, color in [(3, "3x", "#10b981"), (5, "5x", "#f59e0b"), (8, "8x", "#ef4444")]:
        w1 = max(y_min, x_min / mult)
        w2 = min(y_max, x_max / mult)
        if w1 < w2:
            parts.append(
                f'<line x1="{sx(w1*mult):.1f}" y1="{sy(w1):.1f}" x2="{sx(w2*mult):.1f}" y2="{sy(w2):.1f}" '
                f'stroke="{color}" stroke-width="1.3" stroke-dasharray="5,4" opacity="0.65"/>'
            )
            lx, ly = sx(w2 * mult) - 6, sy(w2) + 15
            parts.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="end" font-size="11" font-weight="600" fill="{color}">'
                f"{label} wage</text>"
            )

    # Axes
    parts.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(
        f'<text x="{ml + pw/2:.1f}" y="{h-18}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b">'
        "Typical Home Value (USD, Nov 2026)</text>"
    )
    parts.append(
        f'<text x="22" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b" '
        f'transform="rotate(-90 22 {mt + ph/2:.1f})">Average Annual Tech-Industry Wage (USD, CBRE 2026)</text>'
    )

    label_offsets = {
        "SF Bay Area": (-15, 4, "end"),
        "Seattle": (13, 4, "start"),
        "Boston": (11, -8, "start"),
        "Austin": (-11, -9, "end"),
        "San Diego": (10, 4, "start"),
        "New York Metro": (14, 4, "start"),
        "Washington, D.C.": (-12, -8, "end"),
        "Los Angeles-Orange Co.": (12, 4, "start"),
        "Toronto": (0, 21, "middle"),
        "Vancouver": (11, 4, "start"),
        "Montreal": (0, 18, "middle"),
        "Waterloo Region": (9, -8, "start"),
        "Calgary": (9, 13, "start"),
        "Edmonton": (-8, 13, "end"),
        "Pittsburgh": (-9, -6, "end"),
        "Dallas-Ft. Worth": (-12, 12, "end"),
        "Denver": (10, -6, "start"),
        "Detroit": (-8, 4, "end"),
        "Inland Empire": (9, 12, "start"),
        "Baltimore": (-10, -6, "end"),
    }

    for r in sorted(rows, key=lambda d: d["workforce"], reverse=True):
        cx, cy = sx(r["home"]), sy(r["wage"])
        rad = max(4.5, min(12.5, math.sqrt(r["workforce"] / 2600)))
        fill = "#2563eb" if r["country"] == "US" else "#e11d48"
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{fill}" fill-opacity="0.72" '
            f'stroke="#ffffff" stroke-width="1.2">'
            f'<title>{r["market"]} (#{r["rank"]}): Home ${r["home"]:,.0f} | Wage ${r["wage"]:,.0f} ({r["ratio"]:.1f}x)</title>'
            "</circle>"
        )

    for r in rows:
        if r["market"] in label_offsets:
            dx, dy, anchor = label_offsets[r["market"]]
            cx, cy = sx(r["home"]), sy(r["wage"])
            parts.append(
                f'<text x="{cx+dx:.1f}" y="{cy+dy:.1f}" text-anchor="{anchor}" font-size="11" '
                f'font-weight="600" fill="#1e293b">{r["market"]}</text>'
            )

    # Legend (upper-left quadrant is open in flipped orientation)
    lx, ly = ml + 16, mt + 20
    parts.append(f'<circle cx="{lx}" cy="{ly}" r="5" fill="#2563eb" fill-opacity="0.8"/>')
    parts.append(f'<text x="{lx+10}" y="{ly+4}" font-size="11" fill="#334155">U.S. Metros (42) — Zillow ZHVI</text>')
    parts.append(f'<circle cx="{lx}" cy="{ly+18}" r="5" fill="#e11d48" fill-opacity="0.8"/>')
    parts.append(f'<text x="{lx+10}" y="{ly+22}" font-size="11" fill="#334155">Canadian Metros (8) — CREA MLS HPI (1.421 CAD/USD)</text>')
    parts.append(f'<text x="{lx-5}" y="{ly+38}" font-size="10.5" fill="#64748b">Bubble size scaled to 2025 tech workforce</text>')

    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(f"\nWrote static SVG plot to {out_path}")


if __name__ == "__main__":
    data = load_data(DATA_PATH)
    print_summary(data)
    render_svg(data, OUT_SVG)
