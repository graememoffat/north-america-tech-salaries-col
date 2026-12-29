# Tech Salaries vs. Home Prices, North American Metros

> **Live Interactive Charts (GitHub Pages):**
> - **[2011–2026 Interactive Evolution (21 Flagship Metros + 3-Way PPP Toggle)](https://graememoffat.github.io/north-america-tech-salaries-col/)**
> - **[2026 Top 50 CBRE Scorecard & Housing Ratios Snapshot](https://graememoffat.github.io/north-america-tech-salaries-col/baseline-2026.html)**

Baseline analysis and 16-year historical evolution comparing tech-industry wages across the **Top 50 North American tech talent markets** (42 U.S. + 8 Canadian metros) against typical metro home values.

![Tech Salaries vs. Home Prices (2026 Top 50 Metros)](output/salaries_vs_home_prices.svg)

## Current Dataset (`data/north_america_tech_salaries_housing_2026.csv`)

- **Tech Salaries:** CBRE *Scoring Tech Talent 2026* (published August 2026), Figure 11 — *Average Annual Wage for Tech Talent Employed by the Tech Industry* (2024 wages in USD, sourced from U.S. Census Bureau / IPUMS & Statistics Canada). Also includes CBRE scorecard rank, score, 2025 tech workforce size, 3-year job growth, and tech concentration.
- **U.S. Home Values (42 metros):** Zillow Home Value Index (**ZHVI**), November 2026 (Zillow November 2026 Market Report + Zillow Home Values for Madison, WI). Redfin October 2026 median closed sale prices and Zillow November 2026 typical rents (**ZORI**) are included as companion columns where available.
  - *SF Bay Area note:* CBRE combines the San Francisco–Oakland–Berkeley and San Jose–Sunnyvale–Santa Clara MSAs. The primary home value uses a population-weighted blend (~70/30) of Zillow's San Francisco MSA ($1,125,012) and San Jose MSA ($1,511,912) = **$1,241,082**.
- **Canadian Home Values (8 metros):** CREA **MLS® HPI Composite Benchmark Price**, November 2026 (via TRREB, GVR, QPAREB, OREB, CREB, RAE, Cornerstone), converted from CAD to USD at the November 2026 monthly average spot rate (**1.421 CAD/USD**). Local CAD values are preserved in `home_price_local`.

## Historical Evolution Panel (`data/north_america_tech_evolution_2011_2026.csv`)

16-year annual panel (`2011–2026`, 336 rows) tracking **21 flagship North American tech metros** (16 U.S. + 5 Canadian) for animated bubble-chart analysis, including disaggregating CBRE's combined `SF Bay Area` (#1) into **Silicon Valley (`San Jose–Sunnyvale–Santa Clara` MSA)** and **San Francisco (`San Francisco–Oakland–Berkeley` MSA)**:

- **U.S. Historical Home Prices (16 metros):** September S&P CoreLogic Case-Shiller Home Price Indices (11 metros, including 5-county San Francisco–Oakland–Berkeley) and Q3 FHFA House Price Indices (Silicon Valley / San Jose `ATNHPIUS41940Q`, Austin, San Diego, Raleigh–Durham, Pittsburgh) indexed to each metro's November 2026 Zillow ZHVI (`$1,511,912` San Jose MSA; `$1,125,012` San Francisco MSA).
- **Canadian Historical Home Prices (5 metros):** Official regional annual series (TRREB GTA, CREA/GVR Vancouver HPI, CMHC/Centris Montreal, OREB Ottawa, CREB Calgary) indexed to November 2026 CREA MLS HPI Composite Benchmarks, converted to USD using each year's **Bank of Canada annual average CAD/USD exchange rate** (`0.9891` in 2011 → `1.421` in Nov 2026).
- **Historical Tech Wages:** Anchored to CBRE *Scoring Tech Talent 2026* tech-industry wages (with Silicon Valley `$227,396` and San Francisco `$195,332` disaggregated via the official BLS OEWS SOC `15-0000` annual mean wage ratio `1.1642` so their employment-weighted average equals CBRE's `$211,048` Bay Area benchmark; plus verified CBRE 2020 Canada / StatCan LFS 2014 & 2019 CAD benchmarks for Canada), shaped annually via BLS OEWS / DTG SOC `15-0000` national wage dynamics and verified CBRE metro growth tilts.
- **Tech Workforce (Bubble Size):** Interpolated across verified CBRE workforce snapshots (`2013`, `2014`, `2015`, `2018`, `2019`, `2020`, `2022`, `2025`), with Bay Area anchors partitioned into Silicon Valley (`184,160` in 2025) and San Francisco (`191,570` in 2025; sum = `375,730`) via annual BLS OEWS SOC `15-0000` employment shares.
- **Three Price & PPP Bases (Live Toggle in Interactive Chart):**
  1. **Nominal USD (Market FX):** Current-year dollars converted using annual Bank of Canada CAD/USD market rates (`0.9891` → `1.4210`).
  2. **Real 2026 Int'l \$ (Consumption PPP + CPI):** Deflated to constant 2026 domestic dollars via official BLS CPI-U (`224.9` → `333.1`) and Statistics Canada CPI (`119.9` → `168.6`), then converted cross-border using the World Bank / OECD Canada Household Final Consumption PPP (`PA.NUS.PRVT.PP = 1.260` in 2025, CPI-extrapolated to **`1.2503` CAD/Int'l \$** in 2026).
  3. **Ex-Housing Regional PPP:** Real 2026 Int'l \$ wages divided by each metro's **non-housing** local price index—derived from BEA 2024 MARPP via the Geary harmonic identity (`s_R = 0.16`, validated to `0.15` index-point MAE across 6 ground-truth MSAs; e.g., Silicon Valley `101.2` ex-housing vs. `211.9` rents, San Francisco `107.3` ex-housing vs. `194.7` rents) for U.S. metros and Statistics Canada Table `18-10-0003-01` (weighted by `11-633-x` Table 1 non-shelter household shares) for Canadian metros—leaving housing solely on the X-axis with zero double-counting.

## Reproducing All Data & GitHub Pages Charts

```bash
python3 scripts/build_historical_panel.py    # Rebuilds data/north_america_tech_evolution_2011_2026.{csv,json}
python3 scripts/generate_chart_html.py       # Rebuilds output/tech_salaries_vs_home_prices_na.html & docs/index.html
python3 scripts/generate_baseline_html.py    # Rebuilds output/salaries_vs_home_prices.html & docs/baseline-2026.html
python3 scripts/analyze_and_plot.py          # Prints summary stats & rebuilds output/salaries_vs_home_prices.svg
```

## Suggested Next-Phase Sources

1. **Housing Cross-Checks:** Redfin Data Center (closed median sale prices), NAR quarterly metro single-family medians, FHFA HPI.
2. **Broader Cost of Living:** BEA Regional Price Parities (RPP), MIT Living Wage Calculator, Zillow ZORI + CMHC/Rentals.ca rents, federal/state/provincial tax calculators.
3. **Total Compensation Cross-Checks:** BLS OEWS & Statistics Canada LFS (occupation-level base wages), Levels.fyi (equity/RSU-inclusive total comp).
