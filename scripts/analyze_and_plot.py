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

    # Default axes: Avg. Tech-Industry Wage on X, Detached Home Price on Y
    x_min, x_max = 60000, 225000
    y_min, y_max = 150000, 1480000

    def sx(val: float) -> float:
        return ml + (val - x_min) / (x_max - x_min) * pw

    def sy(val: float) -> float:
        return mt + ph - (val - y_min) / (y_max - y_min) * ph

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'style="font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif; background:#ffffff;">',
        f'<text x="{ml}" y="28" font-size="18" font-weight="700" fill="#0f172a">'
        "Tech Salaries vs. Detached Home Prices, North American Metros (2026)</text>",
        f'<text x="{ml}" y="47" font-size="12" fill="#475569">'
        "Tech-Industry Avg. Wage (CBRE Scoring Tech Talent 2026, USD) vs. Detached Home Price (Zillow ZHVI SFR &amp; CREA MLS HPI Single-Family, Nov 2026, USD)</text>",
    ]

    # Gridlines
    for xtick in range(75000, 225001, 25000):
        gx = sx(xtick)
        parts.append(f'<line x1="{gx:.1f}" y1="{mt}" x2="{gx:.1f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(
            f'<text x="{gx:.1f}" y="{mt+ph+20}" text-anchor="middle" font-size="11" fill="#475569">${xtick//1000}k</text>'
        )
    for ytick in range(200000, 1400001, 200000):
        gy = sy(ytick)
        parts.append(f'<line x1="{ml}" y1="{gy:.1f}" x2="{ml+pw}" y2="{gy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lbl = f"${ytick/1e6:.1f}M" if ytick >= 1000000 else f"${ytick//1000}k"
        parts.append(f'<text x="{ml-10}" y="{gy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{lbl}</text>')

    # Ratio iso-lines (home = mult * wage -> 3x, 5x, 8x, 12x)
    for mult, label, color in [(3, "3x", "#10b981"), (5, "5x", "#f59e0b"), (8, "8x", "#ef4444"), (12, "12x", "#be123c")]:
        x1 = max(x_min, y_min / mult)
        x2 = min(x_max, y_max / mult)
        if x1 < x2:
            parts.append(
                f'<line x1="{sx(x1):.1f}" y1="{sy(x1*mult):.1f}" x2="{sx(x2):.1f}" y2="{sy(x2*mult):.1f}" '
                f'stroke="{color}" stroke-width="1.3" stroke-dasharray="5,4" opacity="0.65"/>'
            )
            if mult == 12:
                lx, ly, anchor = sx(x2) + 5, sy(x2 * mult) + 14, "start"
            else:
                lx, ly, anchor = sx(x2) - 4, sy(x2 * mult) + 14, "end"
            parts.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-size="11" font-weight="600" fill="{color}">'
                f"{label} wage</text>"
            )

    # Axes
    parts.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(
        f'<text x="{ml + pw/2:.1f}" y="{h-18}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b">'
        "Average Annual Tech-Industry Wage (USD, CBRE 2026)</text>"
    )
    parts.append(
        f'<text x="22" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#1e293b" '
        f'transform="rotate(-90 22 {mt + ph/2:.1f})">Detached Home Price (USD, Nov 2026)</text>'
    )

    label_offsets = {
        "SF Bay Area": (-14, 4, "end"),
        "Seattle": (0, -14, "middle"),
        "Boston": (10, 4, "start"),
        "Austin": (10, 4, "start"),
        "San Diego": (10, 4, "start"),
        "New York Metro": (-12, -8, "end"),
        "Washington, D.C.": (10, -6, "start"),
        "Los Angeles-Orange Co.": (-10, -8, "end"),
        "Toronto": (-12, 4, "end"),
        "Vancouver": (10, 4, "start"),
        "Montreal": (-10, 4, "end"),
        "Waterloo Region": (10, 4, "start"),
        "Calgary": (-10, -8, "end"),
        "Edmonton": (-8, 14, "end"),
        "Pittsburgh": (9, 4, "start"),
        "Dallas-Ft. Worth": (10, 12, "start"),
        "Denver": (-10, -6, "end"),
        "Detroit": (8, 12, "start"),
        "Inland Empire": (8, -6, "start"),
        "Baltimore": (9, -6, "start"),
    }

    for r in sorted(rows, key=lambda d: d["workforce"], reverse=True):
        cx, cy = sx(r["wage"]), sy(r["home"])
        rad = max(4.5, min(12.5, math.sqrt(r["workforce"] / 2600)))
        fill = "#2563eb" if r["country"] == "US" else "#e11d48"
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{fill}" fill-opacity="0.72" '
            f'stroke="#ffffff" stroke-width="1.2">'
            f'<title>{r["market"]} (#{r["rank"]}): Wage ${r["wage"]:,.0f} | Detached Home ${r["home"]:,.0f} ({r["ratio"]:.1f}x)</title>'
            "</circle>"
        )

    for r in rows:
        if r["market"] in label_offsets:
            dx, dy, anchor = label_offsets[r["market"]]
            cx, cy = sx(r["wage"]), sy(r["home"])
            parts.append(
                f'<text x="{cx+dx:.1f}" y="{cy+dy:.1f}" text-anchor="{anchor}" font-size="11" '
                f'font-weight="600" fill="#1e293b">{r["market"]}</text>'
            )

    # Legend
    lx, ly = ml + 14, mt + 18
    parts.append(f'<circle cx="{lx}" cy="{ly}" r="5" fill="#2563eb" fill-opacity="0.8"/>')
    parts.append(f'<text x="{lx+10}" y="{ly+4}" font-size="11" fill="#334155">U.S. Metros (42) — Zillow ZHVI Single-Family</text>')
    parts.append(f'<circle cx="{lx}" cy="{ly+18}" r="5" fill="#e11d48" fill-opacity="0.8"/>')
    parts.append(f'<text x="{lx+10}" y="{ly+22}" font-size="11" fill="#334155">Canadian Metros (8) — CREA MLS HPI Single-Family (1.421 CAD/USD)</text>')
    parts.append(f'<text x="{lx-5}" y="{ly+38}" font-size="10.5" fill="#64748b">Bubble size scaled to 2025 tech workforce</text>')

    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(f"\nWrote static SVG plot to {out_path}")


if __name__ == "__main__":
    data = load_data(DATA_PATH)
    print_summary(data)
    render_svg(data, OUT_SVG)
