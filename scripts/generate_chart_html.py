#!/usr/bin/env python3
"""
Generate the standalone animated bubble chart HTML for Tech Salaries vs. Home Prices,
North American Metros (2011–2026) with:
  - Home Type toggle: Detached Home (default) vs. Condo / Apartment
  - 3-way Price & PPP Basis toggle:
      1. Nominal USD (Market FX)
      2. Real 2026 Int'l $ (OECD/WB Consumption PPP + CPI)
      3. Ex-Housing Regional PPP (BEA ex-rent / StatCan ex-shelter, Real 2026 $)
  - Click-bubble city selection feeding a simplified side-by-side over-time subplot
    and numbers summary underneath.
"""

import json
from pathlib import Path

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Tech Salaries vs. Home Prices, North American Metros (2011–2026)</title>
  <script src="__TAILWIND_URL__"></script>
  <style>
__THEME_CSS__
    .tab-nums { font-variant-numeric: tabular-nums; }
    input[type="range"] { cursor: pointer; }
    .bubble-group { cursor: pointer; transition: opacity 160ms ease; }
    .bubble-label { pointer-events: none; user-select: none; }
    .pill-active {
      background-color: var(--primary);
      color: var(--primary-foreground);
      border-color: var(--primary);
    }
    .pill-idle {
      background-color: var(--content);
      color: var(--foreground);
      border-color: var(--border);
    }
    .pill-idle:hover {
      border-color: var(--primary);
    }
    .basis-active {
      background-color: var(--primary);
      color: var(--primary-foreground);
      border-color: var(--primary);
    }
    .basis-idle {
      background-color: transparent;
      color: var(--muted-foreground);
      border-color: transparent;
    }
    .basis-idle:hover {
      color: var(--foreground);
      background-color: var(--content);
    }
  </style>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-0">
__PAGES_NAV__
  <div class="max-w-7xl mx-auto px-3 sm:px-5 py-4 space-y-3 min-w-0">

    <!-- Header -->
    <div class="min-w-0">
      <div class="flex flex-wrap items-center gap-2">
        <h1 class="text-lg sm:text-xl font-semibold tracking-tight text-[var(--foreground)]">
          Tech Salaries vs. Home Prices, North American Metros
        </h1>
        <span class="text-xs px-2 py-0.5 rounded-full bg-[var(--card)] border border-[var(--border)] text-[var(--muted-foreground)]">
          21 Flagship Metros · 2011–2026
        </span>
      </div>
      <div class="mt-2.5 bg-[var(--card)] border border-[var(--border)] rounded-xl px-4 py-3 text-xs sm:text-sm text-[var(--foreground)] leading-relaxed space-y-2">
        <p>
          The salary-versus-home price tradeoff for engineers and tech workers has been discussed at length, but visualized less. In particular, Canada's situation (high home prices and low tech salaries) is floated as an explanation for its seemingly accelerating brain drain problem.
        </p>
        <p>
          In this visualization, I've tried to illustrate the nature and scale of the problem by comparing large North American cities on average tech industry wage and typical home price. The <a href="#sources" class="underline underline-offset-2 text-[var(--primary)] hover:opacity-80 font-medium">data sources</a> are explained and linked. You can (and should!) feel free to quibble with the methods and sources, and you may note that there are different display options (nominal USD at market exchange rates, inflation-adjusted PPP, and ex-housing regional PPP) that change the numbers, but don't change the trend. The message here is unmistakeable: for tech talent, Canada has both a wage and an affordability problem.
        </p>
      </div>
      <p class="text-xs text-[var(--muted-foreground)] mt-2.5">
        Bubble size = tech workforce · Diagonal rays = home-price-to-wage multiples · Click any bubble to select cities for comparison below.
      </p>
    </div>

    <!-- Home Type + 3-Way Price & PPP Basis Selector Bar -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-2.5 sm:p-3 space-y-2">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-2.5">
        <!-- Home Type Toggle -->
        <div class="flex items-center gap-2 shrink-0">
          <span class="text-xs font-medium text-[var(--muted-foreground)] hidden sm:inline">Home Type</span>
          <div class="flex items-center gap-1 p-1 rounded-lg bg-[var(--background)] border border-[var(--border)] whitespace-nowrap" role="tablist" aria-label="Housing type">
            <button data-hometype="detached" role="tab" aria-selected="true" class="hometype-btn basis-active text-xs px-3 py-1.5 rounded-md border font-semibold transition-colors">
              Detached Home
            </button>
            <button data-hometype="condo" role="tab" aria-selected="false" class="hometype-btn basis-idle text-xs px-3 py-1.5 rounded-md border font-semibold transition-colors">
              Condo / Apartment
            </button>
          </div>
        </div>

        <!-- 3-Way Price & PPP Basis Toggle -->
        <div class="flex items-center gap-1 p-1 rounded-lg bg-[var(--background)] border border-[var(--border)] overflow-x-auto whitespace-nowrap shrink-0" role="tablist" aria-label="Price and PPP adjustment basis">
          <button data-basis="nominal" role="tab" aria-selected="false" class="basis-btn basis-idle text-xs px-3 py-1.5 rounded-md border font-semibold transition-colors">
            1. Nominal USD (Market FX)
          </button>
          <button data-basis="real_ppp" role="tab" aria-selected="true" class="basis-btn basis-active text-xs px-3 py-1.5 rounded-md border font-semibold transition-colors">
            2. Real 2026 Int'l $ (PPP + CPI)
          </button>
          <button data-basis="ex_housing_rpp" role="tab" aria-selected="false" class="basis-btn basis-idle text-xs px-3 py-1.5 rounded-md border font-semibold transition-colors">
            3. Ex-Housing Regional PPP
          </button>
        </div>
      </div>
      <div id="basisExplain" class="text-xs text-[var(--muted-foreground)] leading-snug"></div>
    </div>

    <!-- Main Chart Card -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-3 sm:p-4 space-y-3">

      <!-- Filter & View Controls -->
      <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[var(--border)]">
        <!-- Region Filter Pills -->
        <div class="flex items-center gap-1.5 overflow-x-auto whitespace-nowrap" id="regionFilters">
          <button data-region="ALL" class="region-btn text-xs px-2.5 py-1 rounded-md border font-medium transition-colors pill-active">
            All Regions
          </button>
          <button data-region="US Coastal" class="region-btn text-xs px-2.5 py-1 rounded-md border font-medium transition-colors pill-idle inline-flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-full inline-block" style="background: var(--chart-1)"></span>US Coastal
          </button>
          <button data-region="US Sunbelt" class="region-btn text-xs px-2.5 py-1 rounded-md border font-medium transition-colors pill-idle inline-flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-full inline-block" style="background: var(--chart-2)"></span>US Sunbelt
          </button>
          <button data-region="US Heartland" class="region-btn text-xs px-2.5 py-1 rounded-md border font-medium transition-colors pill-idle inline-flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-full inline-block" style="background: var(--chart-4)"></span>US Heartland
          </button>
          <button data-region="Canada" class="region-btn text-xs px-2.5 py-1 rounded-md border font-medium transition-colors pill-idle inline-flex items-center gap-1.5">
            <span class="w-2.5 h-2.5 rounded-full inline-block" style="background: var(--chart-3)"></span>Canada
          </button>
        </div>

        <!-- Secondary View Controls -->
        <div class="flex flex-wrap items-center gap-2 text-xs">
          <button id="flipAxesBtn" class="px-2.5 py-1 rounded-md border font-medium transition-colors pill-idle" title="Swap Home Price and Tech Wage axes (Shortcut: F)">
            ⇄ Flip Axes
          </button>
          <div class="inline-flex items-center rounded-md border border-[var(--border)] overflow-hidden">
            <button id="scaleLinear" class="px-2.5 py-1 font-medium transition-colors pill-active border-0">Linear Y</button>
            <button id="scaleLog" class="px-2.5 py-1 font-medium transition-colors pill-idle border-0">Log Y</button>
          </div>
          <div class="inline-flex items-center rounded-md border border-[var(--border)] overflow-hidden">
            <button data-trail="pinned" class="trail-btn px-2.5 py-1 font-medium transition-colors pill-active border-0">Selected Trails</button>
            <button data-trail="all" class="trail-btn px-2.5 py-1 font-medium transition-colors pill-idle border-0">All Trails</button>
            <button data-trail="off" class="trail-btn px-2.5 py-1 font-medium transition-colors pill-idle border-0">No Trails</button>
          </div>
          <button id="clearPinsBtn" class="px-2.5 py-1 rounded-md border border-[var(--border)] bg-[var(--content)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] transition-colors hidden">
            Clear Selected (<span id="pinCount">0</span>)
          </button>
        </div>
      </div>

      <!-- SVG Plot Container -->
      <div class="relative w-full overflow-x-auto" id="plotWrap">
        <svg id="bubbleChartSvg" viewBox="0 0 980 510" class="w-full min-w-[620px] h-auto block" role="img" aria-label="Animated bubble chart of Tech Salaries vs. Home Prices, North American Metros (2011 to 2026)"></svg>

        <!-- Floating Compact Hover Pill -->
        <div id="tooltip" class="hidden pointer-events-none absolute z-20 inline-flex items-center gap-2 whitespace-nowrap rounded-full bg-[var(--card)] border border-[var(--border)] shadow-md px-3 py-1 text-xs tab-nums">
          <span id="ttDot" class="w-2.5 h-2.5 rounded-full shrink-0"></span>
          <span id="ttName" class="font-semibold text-[var(--foreground)]"></span>
          <span class="text-[var(--muted-foreground)]">·</span>
          <span id="ttStats" class="text-[var(--foreground)]"></span>
          <span class="text-[var(--muted-foreground)]">·</span>
          <span id="ttRatio" class="font-semibold text-[var(--foreground)]"></span>
        </div>
      </div>

      <!-- Timeline Playback Bar -->
      <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-2 border-t border-[var(--border)]">
        <div class="flex items-center gap-2 shrink-0">
          <button id="playPauseBtn" class="inline-flex items-center justify-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-[var(--primary)] text-[var(--primary-foreground)] hover:opacity-90 transition-opacity min-w-[92px]">
            <span id="playIcon">❚❚</span>
            <span id="playText">Pause</span>
          </button>
          <button id="replayBtn" class="px-2.5 py-1.5 rounded-lg text-xs font-medium border border-[var(--border)] bg-[var(--content)] text-[var(--foreground)] hover:border-[var(--primary)] transition-colors" title="Restart from 2011">
            ↺ 2011
          </button>
          <div class="inline-flex items-center rounded-lg border border-[var(--border)] overflow-hidden text-xs">
            <button data-speed="0.5" class="speed-btn px-2 py-1.5 font-medium pill-idle border-0">0.5×</button>
            <button data-speed="1" class="speed-btn px-2 py-1.5 font-medium pill-active border-0">1×</button>
            <button data-speed="2" class="speed-btn px-2 py-1.5 font-medium pill-idle border-0">2×</button>
          </div>
        </div>

        <!-- Year Scrubber -->
        <div class="flex-1 min-w-0 space-y-1">
          <input id="yearSlider" type="range" min="2011" max="2026" step="0.02" value="2011" class="w-full accent-[var(--primary)]" aria-label="Year scrubber 2011 to 2026" />
          <div class="flex justify-between text-xs text-[var(--muted-foreground)] tab-nums px-0.5">
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2011">2011</button>
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2014">2014</button>
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2017">2017</button>
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2020">2020</button>
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2022">2022 Peak</button>
            <button class="yr-jump hover:text-[var(--foreground)]" data-yr="2026">2026</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Simplified Side-by-Side City Summary: Over-Time Subplot (Left) + Selected City Numbers (Right) -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-3.5 sm:p-4 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[var(--border)]">
        <div class="flex flex-wrap items-center gap-2 min-w-0">
          <h2 id="compareTitle" class="text-sm font-semibold text-[var(--foreground)]">Selected Cities Over Time</h2>
          <span id="compareHint" class="text-xs text-[var(--muted-foreground)]">
            Preview · Click bubbles above to select cities
          </span>
        </div>
        <div class="flex items-center gap-2 text-xs">
          <div class="inline-flex items-center rounded-md border border-[var(--border)] overflow-hidden" role="tablist" aria-label="Subplot metric">
            <button data-submetric="price" role="tab" aria-selected="true" class="submetric-btn px-2.5 py-1 font-medium transition-colors pill-active border-0">Home Price</button>
            <button data-submetric="ratio" role="tab" aria-selected="false" class="submetric-btn px-2.5 py-1 font-medium transition-colors pill-idle border-0">Price / Wage</button>
          </div>
          <button id="compareClearBtn" class="px-2.5 py-1 rounded-md border border-[var(--border)] bg-[var(--content)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] transition-colors">
            Clear
          </button>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <!-- Left: Compact Price / Ratio Over-Time Subplot -->
        <div class="lg:col-span-6 min-w-0">
          <div class="flex items-center justify-between text-xs text-[var(--muted-foreground)] mb-1">
            <span id="subChartCaption">Detached Home Price (2011–2026)</span>
            <span id="subChartUnit" class="tab-nums">Real 2026 Int'l $</span>
          </div>
          <svg id="compareSvg" viewBox="0 0 460 225" class="w-full h-auto block" role="img" aria-label="Selected cities home price or ratio over time, 2011 to 2026"></svg>
        </div>

        <!-- Right: Simplified City Numbers Table -->
        <div class="lg:col-span-6 min-w-0 overflow-x-auto">
          <div id="compareEmpty" class="hidden rounded-lg border border-dashed border-[var(--border)] bg-[var(--content)]/50 px-4 py-8 text-center text-xs text-[var(--muted-foreground)] space-y-2">
            <div>Click any bubble in the plot above to add cities here for comparison.</div>
            <button id="restorePreviewBtn" class="text-[var(--primary)] underline underline-offset-2 hover:opacity-80 font-medium">
              Load sample comparison (Silicon Valley, Toronto, Vancouver)
            </button>
          </div>
          <table id="compareTable" class="w-full text-xs text-left border-collapse tab-nums">
            <thead>
              <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
                <th class="py-1.5 pr-2 font-semibold">City (<span class="inspYr">2011</span>)</th>
                <th class="py-1.5 px-2 font-semibold text-right" id="tblWageHdr">Real PPP Wage</th>
                <th class="py-1.5 px-2 font-semibold text-right" id="tblHomeHdr">Detached Home</th>
                <th class="py-1.5 pl-2 pr-1 font-semibold text-right" id="tblRatioHdr">Price / Wage</th>
                <th class="py-1.5 w-6"></th>
              </tr>
            </thead>
            <tbody id="compareTableBody" class="divide-y divide-[var(--border)]/60"></tbody>
          </table>
          <div id="compareFootnote" class="text-[11px] text-[var(--muted-foreground)] mt-2 tab-nums"></div>
        </div>
      </div>
    </div>

    <!-- Data Sources & Methods -->
    <section id="sources" class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-4 space-y-2.5 text-xs text-[var(--muted-foreground)] leading-relaxed scroll-mt-14">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 class="text-sm font-semibold text-[var(--foreground)]">Data Sources &amp; Methods</h2>
        <a href="https://github.com/graememoffat/north-america-tech-salaries-col#readme" target="_blank" rel="noopener noreferrer" class="text-[var(--primary)] underline underline-offset-2 hover:opacity-80 font-medium">
          Full methodology, scripts &amp; CSVs on GitHub ↗
        </a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div class="space-y-1">
          <div class="font-semibold text-[var(--foreground)]">Tech Wages &amp; Workforce</div>
          <p>
            Anchored to <a href="https://www.cbre.com/insights/reports/scoring-tech-talent-2026" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">CBRE Scoring Tech Talent 2026</a> (tech-industry average annual wages and workforce snapshots). Annual U.S. dynamics and the Silicon Valley (San Jose MSA) vs. San Francisco (SF–Oakland–Berkeley MSA) split use <a href="https://www.bls.gov/oes/" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">BLS OEWS (SOC 15-0000)</a>; Canadian history incorporates <a href="https://www150.statcan.gc.ca/n1/en/catalogue/71-001-X" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">Statistics Canada LFS</a> benchmarks. Cash wages exclude equity/RSU grants.
          </p>
        </div>
        <div class="space-y-1">
          <div class="font-semibold text-[var(--foreground)]">Home Prices (Detached &amp; Condo / Apt)</div>
          <p>
            U.S. metros use official monthly <a href="https://www.zillow.com/research/data/" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">Zillow Home Value Index (ZHVI)</a> Single-Family Residence (SFR) and Condo/Co-op time series (2011–Nov 2026). Canadian metros use official monthly <a href="https://www.crea.ca/housing-market-stats/mls-home-price-index/" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">CREA MLS® Home Price Index (HPI)</a> Single-Family Benchmark (1- &amp; 2-storey houses) and Apartment Benchmark series (Dec 2026 release, 2011–Nov 2026). Condo/apartment series reflect purchase price only and exclude monthly HOA/strata fees (which reduce mortgage borrowing capacity, though they partially bundle exterior maintenance and insurance that detached owners pay separately).
          </p>
        </div>
        <div class="space-y-1">
          <div class="font-semibold text-[var(--foreground)]">FX, Inflation &amp; PPP Adjustments</div>
          <p>
            <strong>Nominal USD:</strong> Annual <a href="https://www.bankofcanada.ca/rates/exchange/" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">Bank of Canada</a> market CAD/USD FX (0.99 → 1.42).
            <strong>Real 2026 Int'l $:</strong> Deflated to 2026 domestic dollars via <a href="https://www.bls.gov/cpi/" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">BLS CPI-U</a> &amp; <a href="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000501" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">StatCan CPI</a> and converted via <a href="https://data.worldbank.org/indicator/PA.NUS.PRVT.PP?locations=CA" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">World Bank / OECD Household Consumption PPP</a> (1.25 CAD/Int'l $).
            <strong>Ex-Housing Regional PPP:</strong> Real wages deflated by non-housing local prices (<a href="https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">BEA MARPP</a> ex-rent; <a href="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000301" target="_blank" rel="noopener noreferrer" class="underline text-[var(--primary)] hover:opacity-80">StatCan 18-10-0003-01</a> ex-shelter), leaving home prices unadjusted.
          </p>
        </div>
      </div>
    </section>
  </div>

  <script>
    // Verified 2011-2026 panel data generated by scripts/build_historical_panel.py
    const PANEL = __PANEL_JSON__;

    PANEL.markets.forEach((m) => {
      if (m.rows && !m.data) {
        m.data = m.rows.map((r, i) => ({
          y: 2011 + i,
          w: r[0],
          wl: r[1],
          hd: r[2],
          hdl: r[3],
          hdp: r[4],
          hc: r[5],
          hcl: r[6],
          hcp: r[7],
          wp: r[8],
          wr: r[9],
          wf: r[10],
          rd: Number((r[2] / r[0]).toFixed(2)),
          rrd: Number((r[4] / r[9]).toFixed(2)),
          rc: Number((r[5] / r[0]).toFixed(2)),
          rrc: Number((r[7] / r[9]).toFixed(2)),
        }));
      }
    });

    const REGION_COLORS = {
      "US Coastal": "var(--chart-1)",
      "US Sunbelt": "var(--chart-2)",
      "Canada": "var(--chart-3)",
      "US Heartland": "var(--chart-4)",
    };

    const REGION_HEX = {
      "US Coastal": "#2563eb",
      "US Sunbelt": "#d97706",
      "Canada": "#dc2626",
      "US Heartland": "#059669",
    };

    const EXTRA_PALETTE = [
      "#7c3aed", "#0891b2", "#db2777", "#4f46e5",
      "#0d9488", "#ea580c", "#9333ea", "#0284c7",
      "#be123c", "#65a30d"
    ];

    const DEFAULT_PREVIEW = ["Silicon Valley (San Jose)", "Toronto", "Vancouver"];

    const FIXED_HOME_SCALE = {
      linMin: 0,
      linMax: 2000000,
      logMin: 80000,
      logMax: 2100000,
      linTicks: [0, 400000, 800000, 1200000, 1600000, 2000000],
      logTicks: [100000, 150000, 250000, 400000, 650000, 1000000, 1500000, 2000000],
      rays: [
        { k: 3,  label: "3×" },
        { k: 5,  label: "5×" },
        { k: 8,  label: "8×" },
        { k: 10, label: "10×" },
        { k: 12, label: "12×" },
      ],
    };

    const HOME_META = {
      detached: {
        label: "Detached Home",
        shortLabel: "Detached",
        noun: "detached",
        ...FIXED_HOME_SCALE,
      },
      condo: {
        label: "Condo / Apartment",
        shortLabel: "Condo / Apt",
        noun: "condo",
        ...FIXED_HOME_SCALE,
      },
    };

    const BASIS_META = {
      nominal: {
        short: "Nominal USD",
        wageTitle: "Avg. Tech-Industry Wage (Nominal USD, FX)",
        homeSuffixLin: "(Nominal USD, FX)",
        homeSuffixLog: "(Nominal USD, Log)",
        tblWageHdr: "Nom. Wage",
        tblRatioHdr: "Price / Wage",
        explain: "Market exchange rates (0.99 → 1.42 CAD/USD) in current-year dollars · Best for U.S. employer hiring costs & cross-border USD comparisons.",
      },
      real_ppp: {
        short: "Real 2026 Int'l $",
        wageTitle: "Real Tech-Industry Wage (2026 Int'l $, PPP)",
        homeSuffixLin: "(2026 Int'l $, PPP)",
        homeSuffixLog: "(2026 Int'l $, Log)",
        tblWageHdr: "Real PPP Wage",
        tblRatioHdr: "Price / Wage",
        explain: "Inflation-adjusted to constant 2026 dollars (BLS CPI-U & StatCan CPI) + World Bank/OECD Consumption PPP (1.25 CAD/Int'l $) · Removes FX noise & inflation drift.",
      },
      ex_housing_rpp: {
        short: "Ex-Housing Regional PPP",
        wageTitle: "Ex-Housing Local Tech Wage (2026 Int'l $)",
        homeSuffixLin: "(2026 Int'l $, Unadj.)",
        homeSuffixLog: "(2026 Int'l $, Log)",
        tblWageHdr: "Ex-H. Wage",
        tblRatioHdr: "Ex-H. Multiple",
        explain: "Deflates tech wages by non-housing local prices (BEA 2024 ex-rent RPP; StatCan ex-shelter) while leaving home prices unadjusted.",
      },
    };

    function getEra(yearFloat) {
      const y = Math.floor(yearFloat);
      if (y <= 2013) return "Post-GFC Recovery & CAD Parity";
      if (y <= 2016) return "CAD Slide & Coastal Tech Boom";
      if (y <= 2019) return "Late-Cycle Cloud Expansion";
      if (y <= 2022) return "Pandemic ZIRP Housing Surge";
      if (y <= 2024) return "Rate-Hike Reset & Sunbelt Pullback";
      return "AI Wage Boom & Rate Stabilization";
    }

    // Geometry & scales
    const W = 980, H = 510;
    const PAD = { top: 28, right: 34, bottom: 54, left: 78 };
    const PW = W - PAD.left - PAD.right;
    const PH = H - PAD.top - PAD.bottom;
    const W_MIN = 48000, W_MAX = 248000;

    let state = {
      t: 2011.0,
      playing: true,
      speed: 1,
      flipped: false,
      flipMorphStart: null,
      flipMorphFrom: 0,
      flipMorphDur: 380,
      flipBlend: 0,
      homeType: "detached",
      prevHomeType: "detached",
      homeMorphStart: null,
      homeMorphDur: 380,
      homeBlend: 1,
      basis: "real_ppp",
      prevBasis: "real_ppp",
      basisMorphStart: null,
      basisMorphDur: 380,
      basisBlend: 1,
      region: "ALL",
      scale: "linear",
      trailMode: "pinned",
      pins: new Set(),
      previewList: [...DEFAULT_PREVIEW],
      subMetric: "price",
      hoveredMarket: null,
    };

    const fmtMoney = (n) => "$" + Math.round(n).toLocaleString("en-US");
    const fmtCompact = (n) => n >= 1e6
      ? "$" + (n / 1e6).toFixed(2).replace(/\.?0+$/, "") + "M"
      : "$" + Math.round(n / 1000) + "k";

    function normWage(wage) {
      return (wage - W_MIN) / (W_MAX - W_MIN);
    }

    function normHomeFor(home, homeType) {
      const hm = HOME_META[homeType];
      if (state.scale === "log") {
        const clamped = Math.max(hm.logMin, Math.min(hm.logMax, home));
        return (Math.log(clamped) - Math.log(hm.logMin)) / (Math.log(hm.logMax) - Math.log(hm.logMin));
      }
      const clamped = Math.max(hm.linMin, Math.min(hm.linMax, home));
      return (clamped - hm.linMin) / (hm.linMax - hm.linMin);
    }

    function pxX(wage, nh) {
      const nw = normWage(wage);
      const f = nw + (nh - nw) * state.flipBlend;
      return PAD.left + f * PW;
    }

    function pxY(wage, nh) {
      const nw = normWage(wage);
      const f = nh + (nw - nh) * state.flipBlend;
      return PAD.top + PH - f * PH;
    }

    function rScale(workforce) {
      return 6.5 + Math.sqrt(workforce / 400000) * 24;
    }

    function pointFor(d, basisKey, homeType) {
      const isCondo = homeType === "condo";
      const hNom = isCondo ? d.hc : d.hd;
      const hPpp = isCondo ? d.hcp : d.hdp;
      const rStd = isCondo ? d.rc : d.rd;
      const rEx  = isCondo ? d.rrc : d.rrd;
      if (basisKey === "nominal") return { x: d.w, y: hNom, ratio: rStd };
      if (basisKey === "real_ppp") return { x: d.wp, y: hPpp, ratio: rStd };
      return { x: d.wr, y: hPpp, ratio: rEx };
    }

    function pointWithBasisBlend(d, homeType) {
      const cur = pointFor(d, state.basis, homeType);
      if (state.basisBlend >= 0.999 || state.prevBasis === state.basis) return cur;
      const prev = pointFor(d, state.prevBasis, homeType);
      const b = state.basisBlend;
      const x = prev.x + (cur.x - prev.x) * b;
      const y = prev.y + (cur.y - prev.y) * b;
      return { x, y, ratio: y / x };
    }

    function blendedPoint(d) {
      const cur = pointWithBasisBlend(d, state.homeType);
      const curNh = normHomeFor(cur.y, state.homeType);
      if (state.homeBlend >= 0.999 || state.prevHomeType === state.homeType) {
        return { x: cur.x, y: cur.y, nh: curNh, ratio: cur.ratio };
      }
      const prev = pointWithBasisBlend(d, state.prevHomeType);
      const prevNh = normHomeFor(prev.y, state.prevHomeType);
      const b = state.homeBlend;
      const x = prev.x + (cur.x - prev.x) * b;
      const y = prev.y + (cur.y - prev.y) * b;
      const nh = prevNh + (curNh - prevNh) * b;
      return { x, y, nh, ratio: y / x };
    }

    function interpMarket(m, t) {
      const clamped = Math.max(2011, Math.min(2026, t));
      const idx0 = Math.min(14, Math.floor(clamped) - 2011);
      const frac = clamped - (2011 + idx0);
      const a = m.data[idx0];
      const b = m.data[idx0 + 1];
      const lerp = (u, v) => u + (v - u) * frac;

      const pa = blendedPoint(a);
      const pb = blendedPoint(b);
      const x = lerp(pa.x, pb.x);
      const y = lerp(pa.y, pb.y);
      const nh = lerp(pa.nh, pb.nh);
      const isCondo = state.homeType === "condo";
      const wl = lerp(a.wl, b.wl);
      const hl = lerp(isCondo ? a.hcl : a.hdl, isCondo ? b.hcl : b.hdl);
      const wf = lerp(a.wf, b.wf);
      return { x, y, nh, ratio: y / x, wl, hl, wf };
    }

    function interpSeries(dict, t) {
      const clamped = Math.max(2011, Math.min(2026, t));
      const y0 = Math.min(2025, Math.floor(clamped));
      const frac = clamped - y0;
      return dict[String(y0)] + (dict[String(y0 + 1)] - dict[String(y0)]) * frac;
    }

    // Build static SVG layers once
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.getElementById("bubbleChartSvg");

    function el(tag, attrs = {}, parent = null) {
      const node = document.createElementNS(svgNS, tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
      if (parent) parent.appendChild(node);
      return node;
    }

    const defs = el("defs", {}, svg);
    const clip = el("clipPath", { id: "plotClip" }, defs);
    el("rect", { x: PAD.left, y: PAD.top, width: PW, height: PH }, clip);

    const gridLayer = el("g", { id: "gridLayer" }, svg);
    const watermarkLayer = el("g", { id: "watermarkLayer" }, svg);
    const raysLayer = el("g", { id: "raysLayer", "clip-path": "url(#plotClip)" }, svg);
    const raysLabelLayer = el("g", { id: "raysLabelLayer" }, svg);
    const trailsLayer = el("g", { id: "trailsLayer", "clip-path": "url(#plotClip)" }, svg);
    const bubblesLayer = el("g", { id: "bubblesLayer" }, svg);
    const axesLayer = el("g", { id: "axesLayer" }, svg);

    // Background year watermark
    const wmYear = el("text", {
      x: PAD.left + PW - 14,
      y: PAD.top + PH - 36,
      "text-anchor": "end",
      fill: "var(--muted-foreground)",
      opacity: "0.14",
      "font-size": "132",
      "font-weight": "800",
      class: "tab-nums bubble-label",
    }, watermarkLayer);
    wmYear.textContent = "2011";

    const wmEra = el("text", {
      x: PAD.left + PW - 16,
      y: PAD.top + PH - 14,
      "text-anchor": "end",
      fill: "var(--muted-foreground)",
      opacity: "0.48",
      "font-size": "13",
      "font-weight": "600",
      class: "bubble-label",
    }, watermarkLayer);

    // Create persistent bubble & trail DOM nodes per market
    const marketNodes = {};
    PANEL.markets.forEach((m) => {
      const color = REGION_COLORS[m.region];
      const trailG = el("g", { "data-market": m.market }, trailsLayer);
      const trailPath = el("path", {
        fill: "none",
        stroke: color,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      }, trailG);
      const trailDotsG = el("g", {}, trailG);

      const g = el("g", { class: "bubble-group", "data-market": m.market }, bubblesLayer);
      const halo = el("circle", {
        fill: "none",
        stroke: color,
        "stroke-width": "2.5",
        opacity: "0",
      }, g);
      const circle = el("circle", {
        fill: color,
        "fill-opacity": "0.78",
        stroke: "var(--card)",
        "stroke-width": "1.6",
      }, g);
      const label = el("text", {
        "font-size": "12",
        "font-weight": "600",
        fill: "var(--foreground)",
        class: "bubble-label",
        "paint-order": "stroke",
        stroke: "var(--card)",
        "stroke-width": "3.5",
        "stroke-linejoin": "round",
      }, g);
      label.textContent = m.short;

      g.addEventListener("click", (ev) => {
        ev.stopPropagation();
        togglePin(m.market);
      });

      marketNodes[m.market] = { m, color, trailG, trailPath, trailDotsG, g, halo, circle, label, cx: 0, cy: 0, r: 0, visible: false };
    });

    function drawAxesAndRays() {
      gridLayer.innerHTML = "";
      raysLayer.innerHTML = "";
      raysLabelLayer.innerHTML = "";
      axesLayer.innerHTML = "";

      const meta = BASIS_META[state.basis];
      const hm = HOME_META[state.homeType];
      const wageTicks = [60000, 80000, 100000, 120000, 140000, 160000, 180000, 200000, 220000, 240000];
      const homeTicks = state.scale === "log" ? hm.logTicks : hm.linTicks;
      const fmtTick = (v) => v === 0
        ? "$0"
        : (v >= 1e6
          ? "$" + (v / 1e6).toFixed(v % 1e6 === 0 ? 1 : 2).replace(/\.0$/, "").replace(/0$/, "").replace(/\.$/, "") + "M"
          : "$" + Math.round(v / 1000) + "k");

      const xTicks = state.flipped ? homeTicks : wageTicks;
      const yTicks = state.flipped ? wageTicks : homeTicks;

      // X Grid & Ticks
      xTicks.forEach((v) => {
        const x = PAD.left + (state.flipped ? normHomeFor(v, state.homeType) : normWage(v)) * PW;
        el("line", {
          x1: x, y1: PAD.top, x2: x, y2: PAD.top + PH,
          stroke: "var(--border)", "stroke-width": "1", "stroke-dasharray": "3,4", opacity: "0.65"
        }, gridLayer);
        const t = el("text", {
          x, y: PAD.top + PH + 20, "text-anchor": "middle",
          fill: "var(--muted-foreground)", "font-size": "12", class: "tab-nums"
        }, axesLayer);
        t.textContent = fmtTick(v);
      });

      // Y Grid & Ticks
      yTicks.forEach((v) => {
        const y = PAD.top + PH - (state.flipped ? normWage(v) : normHomeFor(v, state.homeType)) * PH;
        el("line", {
          x1: PAD.left, y1: y, x2: PAD.left + PW, y2: y,
          stroke: "var(--border)", "stroke-width": "1", "stroke-dasharray": "3,4", opacity: "0.65"
        }, gridLayer);
        const t = el("text", {
          x: PAD.left - 10, y: y + 4, "text-anchor": "end",
          fill: "var(--muted-foreground)", "font-size": "12", class: "tab-nums"
        }, axesLayer);
        t.textContent = fmtTick(v);
      });

      // Axis frame & dynamic titles
      el("line", { x1: PAD.left, y1: PAD.top + PH, x2: PAD.left + PW, y2: PAD.top + PH, stroke: "var(--border)", "stroke-width": "1.2" }, axesLayer);
      el("line", { x1: PAD.left, y1: PAD.top, x2: PAD.left, y2: PAD.top + PH, stroke: "var(--border)", "stroke-width": "1.2" }, axesLayer);

      const homeAxisTitle = `${hm.label} Price ${state.scale === "log" ? meta.homeSuffixLog : meta.homeSuffixLin}`;

      const xTitle = el("text", {
        x: PAD.left + PW / 2, y: H - 10, "text-anchor": "middle",
        fill: "var(--muted-foreground)", "font-size": "12", "font-weight": "600"
      }, axesLayer);
      xTitle.textContent = state.flipped ? homeAxisTitle : meta.wageTitle;

      const yTitle = el("text", {
        x: 18, y: PAD.top + PH / 2, "text-anchor": "middle",
        fill: "var(--muted-foreground)", "font-size": "12", "font-weight": "600",
        transform: `rotate(-90, 18, ${PAD.top + PH / 2})`
      }, axesLayer);
      yTitle.textContent = state.flipped ? meta.wageTitle : homeAxisTitle;

      // Affordability Ratio Rays drawn at target orientation & home-type scale
      const targetX = (w, h) => PAD.left + (state.flipped ? normHomeFor(h, state.homeType) : normWage(w)) * PW;
      const targetY = (w, h) => PAD.top + PH - (state.flipped ? normWage(w) : normHomeFor(h, state.homeType)) * PH;
      const minH = state.scale === "log" ? hm.logMin : hm.linMin;
      const maxHBound = state.scale === "log" ? hm.logMax : hm.linMax;

      hm.rays.forEach(({ k, label }) => {
        const pts = [];
        const steps = 40;
        for (let i = 0; i <= steps; i++) {
          const w = W_MIN + (i / steps) * (W_MAX - W_MIN);
          const h = w * k;
          if (h >= minH && h <= maxHBound * 1.04) {
            pts.push(`${targetX(w, h).toFixed(1)},${targetY(w, h).toFixed(1)}`);
          }
        }
        if (pts.length > 1) {
          el("polyline", {
            points: pts.join(" "),
            fill: "none",
            stroke: "var(--muted-foreground)",
            "stroke-width": "1.1",
            "stroke-dasharray": "5,5",
            opacity: "0.34",
          }, raysLayer);

          const maxH = maxHBound * (state.scale === "log" ? 0.93 : 0.95);
          const maxW = W_MAX - 12000;
          const lw = Math.min(maxW, maxH / k);
          const lh = lw * k;
          const lx = targetX(lw, lh);
          const ly = targetY(lw, lh);
          if (lx > PAD.left + 40 && ly > PAD.top + 14 && ly < PAD.top + PH - 14) {
            const rt = el("text", {
              x: lx - 4,
              y: ly - 5,
              "text-anchor": "end",
              fill: "var(--muted-foreground)",
              opacity: "0.75",
              "font-size": "12",
              "font-weight": "600",
              class: "bubble-label",
            }, raysLabelLayer);
            rt.textContent = label;
          }
        }
      });
    }

    const LABEL_OFFSETS = {
      "Silicon Valley (San Jose)": { dx: 0, dy: -6, anchor: "middle", above: true },
      "San Francisco": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Seattle": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Vancouver": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Toronto": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Los Angeles-Orange Co.": { dx: 0, dy: -6, anchor: "middle", above: true },
      "San Diego": { dx: 8, dy: 4, anchor: "start", above: false },
      "New York Metro": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Boston": { dx: 8, dy: 4, anchor: "start", above: false },
      "Washington, D.C.": { dx: 8, dy: 12, anchor: "start", above: false },
      "Denver": { dx: 7, dy: 4, anchor: "start", above: false },
      "South Florida": { dx: -7, dy: 4, anchor: "end", above: false },
      "Austin": { dx: 7, dy: 4, anchor: "start", above: false },
      "Raleigh-Durham": { dx: 7, dy: -4, anchor: "start", above: false },
      "Atlanta": { dx: 7, dy: 4, anchor: "start", above: false },
      "Dallas-Ft. Worth": { dx: 7, dy: 12, anchor: "start", above: false },
      "Chicago": { dx: -7, dy: 4, anchor: "end", above: false },
      "Pittsburgh": { dx: 7, dy: 4, anchor: "start", above: false },
      "Montreal": { dx: -7, dy: 4, anchor: "end", above: false },
      "Ottawa": { dx: 7, dy: -4, anchor: "start", above: false },
      "Calgary": { dx: 7, dy: 10, anchor: "start", above: false },
    };

    const LABEL_OFFSETS_FLIPPED = {
      "Silicon Valley (San Jose)": { dx: 0, dy: -6, anchor: "middle", above: true },
      "San Francisco": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Seattle": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Austin": { dx: 0, dy: -6, anchor: "middle", above: true },
      "Boston": { dx: 0, dy: -6, anchor: "middle", above: true },
      "New York Metro": { dx: -7, dy: 4, anchor: "end", above: false },
      "Los Angeles-Orange Co.": { dx: 7, dy: 5, anchor: "start", above: false },
      "San Diego": { dx: 8, dy: 3, anchor: "start", above: false },
      "Washington, D.C.": { dx: 7, dy: 4, anchor: "start", above: false },
      "Denver": { dx: 7, dy: 4, anchor: "start", above: false },
      "Raleigh-Durham": { dx: 7, dy: 4, anchor: "start", above: false },
      "Pittsburgh": { dx: -6, dy: 4, anchor: "end", above: false },
      "Dallas-Ft. Worth": { dx: -6, dy: 4, anchor: "end", above: false },
      "Chicago": { dx: 7, dy: 4, anchor: "start", above: false },
      "Atlanta": { dx: 7, dy: -4, anchor: "start", above: false },
      "South Florida": { dx: -7, dy: -2, anchor: "end", above: false },
      "Montreal": { dx: -8, dy: 13, anchor: "middle", below: true },
      "Toronto": { dx: 0, dy: 13, anchor: "middle", below: true },
      "Vancouver": { dx: 7, dy: 4, anchor: "start", above: false },
      "Ottawa": { dx: 7, dy: 4, anchor: "start", above: false },
      "Calgary": { dx: -6, dy: 4, anchor: "end", above: false },
    };

    const ALWAYS_LABELED = new Set([
      "Silicon Valley (San Jose)", "San Francisco", "Seattle", "Toronto", "Vancouver", "New York Metro",
      "Los Angeles-Orange Co.", "Austin", "Boston", "Pittsburgh", "Montreal", "South Florida"
    ]);

    function isVisibleMarket(m) {
      return state.region === "ALL" || m.region === state.region;
    }

    function updateHeaderCopy() {
      const meta = BASIS_META[state.basis];
      const hm = HOME_META[state.homeType];
      const condoCaveat = state.homeType === "condo"
        ? " · Note: Condo/apartment prices reflect purchase price only and exclude monthly HOA/strata fees."
        : "";
      document.getElementById("basisExplain").textContent = meta.explain + condoCaveat;
      document.getElementById("tblWageHdr").textContent = meta.tblWageHdr;
      document.getElementById("tblHomeHdr").textContent = hm.label;
      document.getElementById("tblRatioHdr").textContent = meta.tblRatioHdr;
      document.getElementById("subChartCaption").textContent = state.subMetric === "price"
        ? `${hm.label} Price (2011–2026)`
        : `${hm.shortLabel} Price ÷ Wage (2011–2026)`;
      document.getElementById("subChartUnit").textContent = state.subMetric === "price"
        ? meta.short
        : (state.basis === "ex_housing_rpp" ? "Ex-Housing Multiple" : "Years of Tech Wage");
    }

    function syncBubbleOrder() {
      const ordered = [...PANEL.markets].sort((a, b) => {
        const ap = state.pins.has(a.market) ? 1 : 0;
        const bp = state.pins.has(b.market) ? 1 : 0;
        if (ap !== bp) return ap - bp;
        return b.data[15].wf - a.data[15].wf;
      });
      ordered.forEach((m) => bubblesLayer.appendChild(marketNodes[m.market].g));
    }

    function syncPinControls() {
      const clr = document.getElementById("clearPinsBtn");
      document.getElementById("pinCount").textContent = String(state.pins.size);
      clr.classList.toggle("hidden", state.pins.size === 0);
    }

    function activeCompareMarkets() {
      const names = state.pins.size > 0 ? [...state.pins] : state.previewList;
      return names
        .map((name) => PANEL.markets.find((m) => m.market === name))
        .filter(Boolean);
    }

    function renderFrame() {
      const yrDisplay = Math.round(state.t);
      const fx = interpSeries(PANEL.cad_per_usd, state.t);
      const hm = HOME_META[state.homeType];

      wmYear.textContent = String(yrDisplay);
      if (state.basis === "nominal") {
        wmEra.textContent = `${hm.label} · ${getEra(state.t)} · FX 1 USD = ${fx.toFixed(2)} CAD`;
      } else if (state.basis === "real_ppp") {
        wmEra.textContent = `${hm.label} · ${getEra(state.t)} · 2026 Int'l $ (PPP ${PANEL.ca_ppp_2026.toFixed(2)})`;
      } else {
        wmEra.textContent = `${hm.label} · ${getEra(state.t)} · Ex-Housing Regional RPP`;
      }

      const hasPins = state.pins.size > 0;

      const items = PANEL.markets.map((m) => ({ m, pt: interpMarket(m, state.t) }))
        .sort((a, b) => b.pt.wf - a.pt.wf);

      items.forEach(({ m, pt }) => {
        const node = marketNodes[m.market];
        const visible = isVisibleMarket(m);
        const isPinned = state.pins.has(m.market);
        const isHovered = state.hoveredMarket === m.market;
        const isSpotlight = isPinned || isHovered;

        node.visible = visible;
        if (!visible) {
          node.g.style.display = "none";
          node.trailG.style.display = "none";
          return;
        }
        node.g.style.display = "";

        const cx = pxX(pt.x, pt.nh);
        const cy = pxY(pt.x, pt.nh);
        const r = rScale(pt.wf);
        node.cx = cx;
        node.cy = cy;
        node.r = r;

        const dim = hasPins && !isSpotlight;
        node.g.style.opacity = dim ? "0.22" : "1";

        node.circle.setAttribute("cx", cx.toFixed(1));
        node.circle.setAttribute("cy", cy.toFixed(1));
        node.circle.setAttribute("r", r.toFixed(1));
        node.circle.setAttribute("fill-opacity", isSpotlight ? "0.92" : "0.76");
        node.circle.setAttribute("stroke-width", isSpotlight ? "2.4" : "1.5");

        node.halo.setAttribute("cx", cx.toFixed(1));
        node.halo.setAttribute("cy", cy.toFixed(1));
        node.halo.setAttribute("r", (r + 4.5).toFixed(1));
        node.halo.setAttribute("opacity", isSpotlight ? "0.75" : "0");

        const showLabel = isSpotlight || (!hasPins && (state.region !== "ALL" || ALWAYS_LABELED.has(m.market)));
        node.label.style.display = showLabel ? "" : "none";
        if (showLabel) {
          const off = (state.flipped ? LABEL_OFFSETS_FLIPPED : LABEL_OFFSETS)[m.market] || { dx: 0, dy: -6, anchor: "middle", above: true };
          const lx = (off.above || off.below) ? cx + off.dx : (off.dx >= 0 ? cx + r + off.dx : cx - r + off.dx);
          const ly = off.above ? cy - r + off.dy : (off.below ? cy + r + off.dy : cy + off.dy);
          node.label.setAttribute("x", Math.max(PAD.left + 4, Math.min(PAD.left + PW - 4, lx)).toFixed(1));
          node.label.setAttribute("y", Math.max(PAD.top + 14, Math.min(PAD.top + PH - 6, ly)).toFixed(1));
          node.label.setAttribute("text-anchor", off.anchor);
          node.label.setAttribute("font-weight", isSpotlight ? "700" : "600");
        }

        // Motion trail up to current playhead t
        const showTrail = (state.trailMode === "all" && !dim) ||
                          (state.trailMode === "pinned" && isSpotlight);

        if (showTrail && state.t > 2011.05) {
          node.trailG.style.display = "";
          const maxIdx = Math.floor(state.t) - 2011;
          const pts = [];
          for (let i = 0; i <= maxIdx; i++) {
            const bp = blendedPoint(m.data[i]);
            pts.push(`${pxX(bp.x, bp.nh).toFixed(1)},${pxY(bp.x, bp.nh).toFixed(1)}`);
          }
          pts.push(`${cx.toFixed(1)},${cy.toFixed(1)}`);
          node.trailPath.setAttribute("d", "M " + pts.join(" L "));
          node.trailPath.setAttribute("stroke-width", isSpotlight ? "2.6" : "1.6");
          node.trailPath.setAttribute("opacity", isSpotlight ? "0.78" : "0.35");

          node.trailDotsG.innerHTML = "";
          if (isSpotlight) {
            [2011, 2016, 2022].forEach((my) => {
              if (my <= Math.floor(state.t) && my < Math.round(state.t)) {
                const bp = blendedPoint(m.data[my - 2011]);
                const mx = pxX(bp.x, bp.nh);
                const myp = pxY(bp.x, bp.nh);
                el("circle", {
                  cx: mx.toFixed(1), cy: myp.toFixed(1), r: "3.2",
                  fill: node.color, stroke: "var(--card)", "stroke-width": "1.2", opacity: "0.9"
                }, node.trailDotsG);
                if (my === 2011 || my === 2022) {
                  const mt = el("text", {
                    x: (mx + 5).toFixed(1), y: (myp - 4).toFixed(1),
                    "font-size": "12", fill: "var(--muted-foreground)", class: "bubble-label tab-nums"
                  }, node.trailDotsG);
                  mt.textContent = "'" + String(my).slice(2);
                }
              }
            });
          }
        } else {
          node.trailG.style.display = "none";
        }
      });

      document.getElementById("yearSlider").value = state.t.toFixed(2);
      renderComparison();
    }

    function renderComparison() {
      const markets = activeCompareMarkets();
      const yrDisplay = Math.round(state.t);
      const isUserPins = state.pins.size > 0;

      document.querySelectorAll(".inspYr").forEach((s) => (s.textContent = String(yrDisplay)));
      const hintEl = document.getElementById("compareHint");
      if (isUserPins) {
        hintEl.textContent = `${markets.length} selected · Click bubbles above to add or remove`;
      } else if (markets.length > 0) {
        hintEl.textContent = "Sample comparison · Click any bubble above to pick your own cities";
      } else {
        hintEl.textContent = "Click any bubble above to add cities";
      }
      document.getElementById("compareClearBtn").classList.toggle("hidden", markets.length === 0);

      const emptyEl = document.getElementById("compareEmpty");
      const tableEl = document.getElementById("compareTable");
      const tbody = document.getElementById("compareTableBody");
      const footEl = document.getElementById("compareFootnote");
      const subSvg = document.getElementById("compareSvg");

      emptyEl.classList.toggle("hidden", markets.length > 0);
      tableEl.classList.toggle("hidden", markets.length === 0);

      subSvg.innerHTML = "";
      if (markets.length === 0) {
        tbody.innerHTML = "";
        footEl.textContent = "";
        const SW = 460, SH = 225;
        el("rect", {
          x: 1, y: 1, width: SW - 2, height: SH - 2, rx: 8,
          fill: "var(--content)", "fill-opacity": "0.45",
          stroke: "var(--border)", "stroke-dasharray": "4,4"
        }, subSvg);
        const msg = el("text", {
          x: SW / 2, y: SH / 2 + 4, "text-anchor": "middle",
          fill: "var(--muted-foreground)", "font-size": "12"
        }, subSvg);
        msg.textContent = "Click bubbles in the main chart to plot cities here";
        return;
      }

      // Build series data & region-matched colors for each selected city
      const usedColors = new Set();
      let extraIdx = 0;
      const series = markets.map((m) => {
        let color = REGION_HEX[m.region];
        if (!color || usedColors.has(color)) {
          color = EXTRA_PALETTE[extraIdx % EXTRA_PALETTE.length];
          extraIdx++;
        }
        usedColors.add(color);
        const pts = m.data.map((d) => {
          const bp = blendedPoint(d);
          return {
            y: d.y,
            val: state.subMetric === "price" ? bp.y : bp.ratio,
          };
        });
        const cur = interpMarket(m, state.t);
        const curVal = state.subMetric === "price" ? cur.y : cur.ratio;
        const p11 = blendedPoint(m.data[0]);
        return { m, color, pts, cur, curVal, p11 };
      });

      // Render compact side-by-side over-time SVG (460 x 225)
      const SW = 460, SH = 225;
      const mL = 54, mR = 92, mT = 16, mB = 26;
      const pW = SW - mL - mR;
      const pH = SH - mT - mB;

      const scaleVals = markets.flatMap((m) =>
        m.data.flatMap((d) => {
          const pd = pointWithBasisBlend(d, "detached");
          const pc = pointWithBasisBlend(d, "condo");
          return state.subMetric === "price" ? [pd.y, pc.y] : [pd.ratio, pc.ratio];
        })
      );
      const rawMax = Math.max(...scaleVals);

      let yMin, yMax, yTicks;
      if (state.subMetric === "price") {
        yMin = 0;
        const step = rawMax > 1300000 ? 400000 : rawMax > 750000 ? 250000 : rawMax > 400000 ? 150000 : 100000;
        yMax = Math.ceil((rawMax * 1.08) / step) * step;
        yTicks = [];
        for (let v = 0; v <= yMax; v += step) yTicks.push(v);
      } else {
        yMin = 0;
        const step = rawMax > 12 ? 4 : rawMax > 6 ? 2 : 1;
        yMax = Math.max(step * 2, Math.ceil((rawMax * 1.1) / step) * step);
        yTicks = [];
        for (let v = 0; v <= yMax; v += step) yTicks.push(v);
      }

      const sx = (yr) => mL + ((yr - 2011) / 15) * pW;
      const sy = (val) => mT + pH - ((val - yMin) / (yMax - yMin)) * pH;

      // Horizontal gridlines & Y ticks
      yTicks.forEach((v) => {
        const y = sy(v);
        el("line", {
          x1: mL, y1: y, x2: mL + pW, y2: y,
          stroke: "var(--border)", "stroke-width": "1", "stroke-dasharray": "3,3", opacity: "0.6"
        }, subSvg);
        const tl = el("text", {
          x: mL - 7, y: y + 4, "text-anchor": "end",
          fill: "var(--muted-foreground)", "font-size": "11", class: "tab-nums"
        }, subSvg);
        tl.textContent = state.subMetric === "price"
          ? (v === 0 ? "$0" : fmtCompact(v))
          : v.toFixed(0) + "×";
      });

      // X-axis baseline & year ticks
      el("line", { x1: mL, y1: mT + pH, x2: mL + pW, y2: mT + pH, stroke: "var(--border)", "stroke-width": "1.1" }, subSvg);
      [2011, 2014, 2017, 2020, 2023, 2026].forEach((yr) => {
        const x = sx(yr);
        const tx = el("text", {
          x, y: SH - 6, "text-anchor": "middle",
          fill: "var(--muted-foreground)", "font-size": "11", class: "tab-nums"
        }, subSvg);
        tx.textContent = String(yr);
      });

      // Playhead vertical line
      const phX = sx(state.t);
      el("line", {
        x1: phX.toFixed(1), y1: mT, x2: phX.toFixed(1), y2: mT + pH,
        stroke: "var(--muted-foreground)", "stroke-width": "1", "stroke-dasharray": "3,3", opacity: "0.55"
      }, subSvg);

      // Draw each city's trajectory
      const endLabels = [];
      const maxIdx = Math.floor(state.t) - 2011;
      series.forEach((s) => {
        const fullPts = s.pts.map((p) => `${sx(p.y).toFixed(1)},${sy(p.val).toFixed(1)}`).join(" ");
        el("polyline", {
          points: fullPts, fill: "none", stroke: s.color,
          "stroke-width": "1.6", opacity: "0.24"
        }, subSvg);

        const curPts = [];
        for (let i = 0; i <= maxIdx; i++) {
          curPts.push(`${sx(s.pts[i].y).toFixed(1)},${sy(s.pts[i].val).toFixed(1)}`);
        }
        curPts.push(`${phX.toFixed(1)},${sy(s.curVal).toFixed(1)}`);
        el("polyline", {
          points: curPts.join(" "), fill: "none", stroke: s.color,
          "stroke-width": "2.4", "stroke-linecap": "round", "stroke-linejoin": "round"
        }, subSvg);

        el("circle", {
          cx: phX.toFixed(1), cy: sy(s.curVal).toFixed(1), r: "4",
          fill: s.color, stroke: "var(--card)", "stroke-width": "1.5"
        }, subSvg);

        const endVal = s.pts[15].val;
        endLabels.push({
          text: s.m.short,
          color: s.color,
          rawY: sy(endVal),
          y: sy(endVal),
        });
      });

      // De-overlap right-hand end labels
      endLabels.sort((a, b) => a.rawY - b.rawY);
      const minGap = 13;
      for (let i = 1; i < endLabels.length; i++) {
        if (endLabels[i].y - endLabels[i - 1].y < minGap) {
          endLabels[i].y = endLabels[i - 1].y + minGap;
        }
      }
      if (endLabels.length > 0 && endLabels[endLabels.length - 1].y > mT + pH) {
        endLabels[endLabels.length - 1].y = mT + pH;
        for (let i = endLabels.length - 2; i >= 0; i--) {
          if (endLabels[i + 1].y - endLabels[i].y < minGap) {
            endLabels[i].y = endLabels[i + 1].y - minGap;
          }
        }
      }
      endLabels.forEach((lbl) => {
        const clampedY = Math.max(mT + 8, Math.min(mT + pH + 2, lbl.y));
        const txt = el("text", {
          x: mL + pW + 7, y: (clampedY + 3.5).toFixed(1),
          fill: lbl.color, "font-size": "11", "font-weight": "600"
        }, subSvg);
        txt.textContent = lbl.text;
      });

      // Render simplified city numbers table on right
      tbody.innerHTML = series.map((s) => {
        const wPct = ((s.cur.x - s.p11.x) / s.p11.x) * 100;
        const hPct = ((s.cur.y - s.p11.y) / s.p11.y) * 100;
        const wSign = wPct >= 0 ? "+" : "";
        const hSign = hPct >= 0 ? "+" : "";
        const ratioColor = s.cur.ratio < 3.5
          ? "var(--success)"
          : s.cur.ratio <= 5.5
            ? "var(--warning)"
            : "var(--error)";
        return `
          <tr class="hover:bg-[var(--content)]/50 transition-colors">
            <td class="py-2 pr-2">
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:${s.color}"></span>
                <div class="min-w-0">
                  <div class="font-semibold text-[var(--foreground)] truncate">${s.m.short}</div>
                  <div class="text-[11px] text-[var(--muted-foreground)]">${s.m.region}</div>
                </div>
              </div>
            </td>
            <td class="py-2 px-2 text-right">
              <div class="font-medium text-[var(--foreground)]">${fmtMoney(s.cur.x)}</div>
              <div class="text-[11px] text-[var(--muted-foreground)]">${wSign}${wPct.toFixed(0)}% vs '11</div>
            </td>
            <td class="py-2 px-2 text-right">
              <div class="font-medium text-[var(--foreground)]">${fmtMoney(s.cur.y)}</div>
              <div class="text-[11px] text-[var(--muted-foreground)]">${hSign}${hPct.toFixed(0)}% vs '11</div>
            </td>
            <td class="py-2 pl-2 pr-1 text-right">
              <div class="font-bold" style="color:${ratioColor}">${s.cur.ratio.toFixed(1)}×</div>
              <div class="text-[11px] text-[var(--muted-foreground)]">${s.p11.ratio.toFixed(1)}× in '11</div>
            </td>
            <td class="py-2 text-right">
              <button data-remove-market="${s.m.market.replace(/"/g, "&quot;")}" class="remove-city-btn w-5 h-5 inline-flex items-center justify-center rounded hover:bg-[var(--content)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] transition-colors" title="Remove ${s.m.short}">×</button>
            </td>
          </tr>`;
      }).join("");

      tbody.querySelectorAll(".remove-city-btn").forEach((btn) => {
        btn.addEventListener("click", () => removeComparedCity(btn.dataset.removeMarket));
      });

      const hm = HOME_META[state.homeType];
      const meta = BASIS_META[state.basis];
      footEl.textContent = `${yrDisplay} values shown in ${meta.short} · ${hm.label} prices · % change vs. 2011.`;
    }

    function removeComparedCity(market) {
      if (state.pins.size > 0) {
        state.pins.delete(market);
        if (state.pins.size === 0) state.previewList = [];
        syncBubbleOrder();
        syncPinControls();
        renderFrame();
      } else {
        state.previewList = state.previewList.filter((name) => name !== market);
        renderComparison();
      }
    }

    // Compact self-dismissing hover pill with geometric SVG hit-testing
    const tooltip = document.getElementById("tooltip");
    const plotWrap = document.getElementById("plotWrap");
    let lastPointer = null;

    function hitTestBubble(clientX, clientY) {
      const rect = svg.getBoundingClientRect();
      if (!rect.width || !rect.height) return null;
      const sx = ((clientX - rect.left) / rect.width) * W;
      const sy = ((clientY - rect.top) / rect.height) * H;
      if (sx < 0 || sx > W || sy < 0 || sy > H) return null;

      let best = null;
      let bestScore = Infinity;
      for (const m of PANEL.markets) {
        const node = marketNodes[m.market];
        if (!node.visible) continue;
        const dx = sx - node.cx;
        const dy = sy - node.cy;
        const distSq = dx * dx + dy * dy;
        const hitR = node.r + 3;
        if (distSq <= hitR * hitR) {
          const score = (state.pins.has(m.market) ? -1e6 : 0) + node.r;
          if (score < bestScore) {
            bestScore = score;
            best = m;
          }
        }
      }
      return best;
    }

    function updateTooltipPill(m, clientX, clientY) {
      const pt = interpMarket(m, state.t);
      const noun = HOME_META[state.homeType].noun;
      document.getElementById("ttDot").style.background = REGION_COLORS[m.region];
      document.getElementById("ttName").textContent = m.short;
      document.getElementById("ttStats").textContent = state.flipped
        ? `${fmtCompact(pt.y)} ${noun} · ${fmtCompact(pt.x)} wage`
        : `${fmtCompact(pt.x)} wage · ${fmtCompact(pt.y)} ${noun}`;
      document.getElementById("ttRatio").textContent = pt.ratio.toFixed(2) + "×";
      tooltip.classList.remove("hidden");

      const rect = plotWrap.getBoundingClientRect();
      const tw = tooltip.offsetWidth || 210;
      const th = tooltip.offsetHeight || 28;
      let left = clientX - rect.left + 12;
      let top = clientY - rect.top - th - 10;
      if (left + tw > rect.width - 8) left = clientX - rect.left - tw - 12;
      if (left < 6) left = 6;
      if (top < 6) top = clientY - rect.top + 14;
      tooltip.style.left = left + "px";
      tooltip.style.top = top + "px";
    }

    function clearHover() {
      const hadHover = state.hoveredMarket !== null;
      state.hoveredMarket = null;
      tooltip.classList.add("hidden");
      return hadHover;
    }

    function refreshHoverFromPointer(fromFrame = false) {
      if (!lastPointer) {
        if (clearHover() && !fromFrame) renderFrame();
        return;
      }
      const hit = hitTestBubble(lastPointer.clientX, lastPointer.clientY);
      if (hit) {
        const changed = state.hoveredMarket !== hit.market;
        state.hoveredMarket = hit.market;
        updateTooltipPill(hit, lastPointer.clientX, lastPointer.clientY);
        if (changed && !fromFrame) renderFrame();
      } else {
        if (clearHover() && !fromFrame) renderFrame();
      }
    }

    plotWrap.addEventListener("pointermove", (ev) => {
      lastPointer = { clientX: ev.clientX, clientY: ev.clientY };
      refreshHoverFromPointer(false);
    });
    plotWrap.addEventListener("pointerleave", () => {
      lastPointer = null;
      if (clearHover()) renderFrame();
    });
    svg.addEventListener("click", () => {
      lastPointer = null;
      if (clearHover()) renderFrame();
    });
    window.addEventListener("blur", () => {
      lastPointer = null;
      if (clearHover()) renderFrame();
    });
    window.addEventListener("scroll", () => {
      lastPointer = null;
      if (clearHover()) renderFrame();
    }, { passive: true });

    function togglePin(market) {
      if (state.pins.has(market)) {
        state.pins.delete(market);
        if (state.pins.size === 0) state.previewList = [];
      } else {
        state.pins.add(market);
      }
      syncBubbleOrder();
      syncPinControls();
      renderFrame();
    }

    function clearAllSelections() {
      state.pins.clear();
      state.previewList = [];
      syncBubbleOrder();
      syncPinControls();
      renderFrame();
    }

    function setPlaying(val) {
      state.playing = val;
      document.getElementById("playIcon").textContent = val ? "❚❚" : "▶";
      document.getElementById("playText").textContent = val ? "Pause" : (state.t >= 2025.98 ? "Replay" : "Play");
    }

    function setHomeType(nextType) {
      if (nextType === state.homeType) return;
      state.prevHomeType = state.homeType;
      state.homeType = nextType;
      state.homeMorphStart = performance.now();
      state.homeBlend = 0;

      document.querySelectorAll(".hometype-btn").forEach((b) => {
        const active = b.dataset.hometype === nextType;
        b.classList.toggle("basis-active", active);
        b.classList.toggle("basis-idle", !active);
        b.setAttribute("aria-selected", active ? "true" : "false");
      });

      updateHeaderCopy();
      drawAxesAndRays();
      renderFrame();
    }

    document.querySelectorAll(".hometype-btn").forEach((btn) => {
      btn.addEventListener("click", () => setHomeType(btn.dataset.hometype));
    });

    function setBasis(nextBasis) {
      if (nextBasis === state.basis) return;
      state.prevBasis = state.basis;
      state.basis = nextBasis;
      state.basisMorphStart = performance.now();
      state.basisBlend = 0;

      document.querySelectorAll(".basis-btn").forEach((b) => {
        const active = b.dataset.basis === nextBasis;
        b.classList.toggle("basis-active", active);
        b.classList.toggle("basis-idle", !active);
        b.setAttribute("aria-selected", active ? "true" : "false");
      });

      updateHeaderCopy();
      drawAxesAndRays();
      renderFrame();
    }

    document.querySelectorAll(".basis-btn").forEach((btn) => {
      btn.addEventListener("click", () => setBasis(btn.dataset.basis));
    });

    document.querySelectorAll(".submetric-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.subMetric = btn.dataset.submetric;
        document.querySelectorAll(".submetric-btn").forEach((b) => {
          const active = b === btn;
          b.classList.toggle("pill-active", active);
          b.classList.toggle("pill-idle", !active);
          b.setAttribute("aria-selected", active ? "true" : "false");
        });
        updateHeaderCopy();
        renderComparison();
      });
    });

    // Playback & filter bindings
    document.getElementById("playPauseBtn").addEventListener("click", () => {
      if (!state.playing && state.t >= 2025.98) state.t = 2011.0;
      setPlaying(!state.playing);
    });

    document.getElementById("replayBtn").addEventListener("click", () => {
      state.t = 2011.0;
      setPlaying(true);
      renderFrame();
    });

    document.getElementById("yearSlider").addEventListener("input", (e) => {
      setPlaying(false);
      state.t = parseFloat(e.target.value);
      renderFrame();
    });

    document.querySelectorAll(".yr-jump").forEach((btn) => {
      btn.addEventListener("click", () => {
        setPlaying(false);
        state.t = parseFloat(btn.dataset.yr);
        renderFrame();
      });
    });

    document.querySelectorAll(".speed-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.speed = parseFloat(btn.dataset.speed);
        document.querySelectorAll(".speed-btn").forEach((b) => {
          const active = b === btn;
          b.classList.toggle("pill-active", active);
          b.classList.toggle("pill-idle", !active);
        });
      });
    });

    document.querySelectorAll(".region-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.region = btn.dataset.region;
        document.querySelectorAll(".region-btn").forEach((b) => {
          const active = b === btn;
          b.classList.toggle("pill-active", active);
          b.classList.toggle("pill-idle", !active);
        });
        renderFrame();
      });
    });

    function syncScaleLabels() {
      const axisLetter = state.flipped ? "X" : "Y";
      document.getElementById("scaleLinear").textContent = `Linear ${axisLetter}`;
      document.getElementById("scaleLog").textContent = `Log ${axisLetter}`;
      const flipBtn = document.getElementById("flipAxesBtn");
      flipBtn.classList.toggle("pill-active", state.flipped);
      flipBtn.classList.toggle("pill-idle", !state.flipped);
    }

    function toggleFlipAxes() {
      state.flipMorphFrom = state.flipBlend;
      state.flipped = !state.flipped;
      state.flipMorphStart = performance.now();
      syncScaleLabels();
      drawAxesAndRays();
      renderFrame();
    }
    document.getElementById("flipAxesBtn").addEventListener("click", toggleFlipAxes);

    function setScale(sc) {
      state.scale = sc;
      document.getElementById("scaleLinear").classList.toggle("pill-active", sc === "linear");
      document.getElementById("scaleLinear").classList.toggle("pill-idle", sc !== "linear");
      document.getElementById("scaleLog").classList.toggle("pill-active", sc === "log");
      document.getElementById("scaleLog").classList.toggle("pill-idle", sc !== "log");
      drawAxesAndRays();
      renderFrame();
    }
    document.getElementById("scaleLinear").addEventListener("click", () => setScale("linear"));
    document.getElementById("scaleLog").addEventListener("click", () => setScale("log"));

    function setTrailMode(mode) {
      state.trailMode = mode;
      document.querySelectorAll(".trail-btn").forEach((b) => {
        const active = b.dataset.trail === mode;
        b.classList.toggle("pill-active", active);
        b.classList.toggle("pill-idle", !active);
      });
      renderFrame();
    }
    document.querySelectorAll(".trail-btn").forEach((btn) => {
      btn.addEventListener("click", () => setTrailMode(btn.dataset.trail));
    });

    document.getElementById("clearPinsBtn").addEventListener("click", clearAllSelections);
    document.getElementById("compareClearBtn").addEventListener("click", clearAllSelections);
    document.getElementById("restorePreviewBtn").addEventListener("click", () => {
      state.pins.clear();
      state.previewList = [...DEFAULT_PREVIEW];
      syncBubbleOrder();
      syncPinControls();
      renderFrame();
    });

    // Keyboard shortcuts: Space play/pause, 1/2/3 PPP basis, H home type, F flip axes, Esc dismiss popover
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        lastPointer = null;
        if (clearHover()) renderFrame();
        return;
      }
      if (e.target.tagName === "INPUT" || e.target.tagName === "BUTTON") return;
      if (e.code === "Space") {
        e.preventDefault();
        if (!state.playing && state.t >= 2025.98) state.t = 2011.0;
        setPlaying(!state.playing);
      } else if (e.key === "1") {
        setBasis("nominal");
      } else if (e.key === "2") {
        setBasis("real_ppp");
      } else if (e.key === "3") {
        setBasis("ex_housing_rpp");
      } else if (e.key === "h" || e.key === "H") {
        setHomeType(state.homeType === "detached" ? "condo" : "detached");
      } else if (e.key === "f" || e.key === "F") {
        toggleFlipAxes();
      }
    });

    // Smooth requestAnimationFrame loop
    let lastTs = null;
    const BASE_YEARS_PER_SEC = 1.15;

    function tick(ts) {
      if (lastTs === null) lastTs = ts;
      const dt = Math.min(0.08, (ts - lastTs) / 1000);
      lastTs = ts;

      let needsRender = false;

      if (state.basisMorphStart !== null) {
        const raw = Math.min(1, (ts - state.basisMorphStart) / state.basisMorphDur);
        state.basisBlend = 1 - Math.pow(1 - raw, 3);
        needsRender = true;
        if (raw >= 1) {
          state.basisMorphStart = null;
          state.basisBlend = 1;
          state.prevBasis = state.basis;
        }
      }

      if (state.homeMorphStart !== null) {
        const raw = Math.min(1, (ts - state.homeMorphStart) / state.homeMorphDur);
        state.homeBlend = 1 - Math.pow(1 - raw, 3);
        needsRender = true;
        if (raw >= 1) {
          state.homeMorphStart = null;
          state.homeBlend = 1;
          state.prevHomeType = state.homeType;
        }
      }

      if (state.flipMorphStart !== null) {
        const raw = Math.min(1, (ts - state.flipMorphStart) / state.flipMorphDur);
        const ease = 1 - Math.pow(1 - raw, 3);
        const target = state.flipped ? 1 : 0;
        state.flipBlend = state.flipMorphFrom + (target - state.flipMorphFrom) * ease;
        needsRender = true;
        if (raw >= 1) {
          state.flipMorphStart = null;
          state.flipBlend = target;
        }
      }

      if (state.playing) {
        state.t += dt * BASE_YEARS_PER_SEC * state.speed;
        if (state.t >= 2026.0) {
          state.t = 2026.0;
          setPlaying(false);
        }
        needsRender = true;
      }

      if (needsRender) {
        renderFrame();
        if (lastPointer || state.hoveredMarket !== null) {
          refreshHoverFromPointer(true);
        }
      }
      requestAnimationFrame(tick);
    }

    // Init
    syncScaleLabels();
    updateHeaderCopy();
    drawAxesAndRays();
    syncBubbleOrder();
    syncPinControls();
    renderFrame();
    requestAnimationFrame(tick);
  </script>
__THEME_SCRIPT__
</body>
</html>
"""

STANDALONE_THEME_CSS = """    :root {
      --background: #f8fafc;
      --foreground: #0f172a;
      --card: #ffffff;
      --card-border: #e2e8f0;
      --content: #f1f5f9;
      --border: #cbd5e1;
      --muted-foreground: #475569;
      --primary: #2563eb;
      --primary-foreground: #ffffff;
      --chart-1: #2563eb;
      --chart-2: #d97706;
      --chart-3: #dc2626;
      --chart-4: #059669;
      --success: #059669;
      --warning: #d97706;
      --error: #dc2626;
    }
    html.dark {
      --background: #0b1120;
      --foreground: #f1f5f9;
      --card: #111827;
      --card-border: #1f2937;
      --content: #1e293b;
      --border: #334155;
      --muted-foreground: #94a3b8;
      --primary: #3b82f6;
      --primary-foreground: #ffffff;
      --chart-1: #60a5fa;
      --chart-2: #fbbf24;
      --chart-3: #f87171;
      --chart-4: #34d399;
      --success: #34d399;
      --warning: #fbbf24;
      --error: #f87171;
    }"""

PAGES_NAV = """  <nav class="border-b border-[var(--border)] bg-[var(--card)]/90 backdrop-blur sticky top-0 z-30">
    <div class="max-w-7xl mx-auto px-3 sm:px-5 py-2 flex flex-wrap items-center justify-between gap-2 text-xs">
      <div class="flex items-center gap-1.5 overflow-x-auto whitespace-nowrap">
        <a href="./" aria-current="page" class="px-3 py-1.5 rounded-md font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">
          2011–2026 Evolution (21 Metros)
        </a>
        <a href="./baseline-2026.html" class="px-3 py-1.5 rounded-md font-medium border border-[var(--border)] bg-[var(--content)] text-[var(--foreground)] hover:border-[var(--primary)] transition-colors">
          2026 Snapshot (Top 50 Metros)
        </a>
      </div>
      <div class="flex items-center gap-2">
        <a href="https://github.com/graememoffat/north-america-tech-salaries-col" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1.5 rounded-md border border-[var(--border)] bg-[var(--content)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] hover:border-[var(--primary)] transition-colors">
          Data &amp; Code on GitHub ↗
        </a>
        <button id="themeToggle" type="button" class="px-2.5 py-1.5 rounded-md border border-[var(--border)] bg-[var(--content)] text-[var(--foreground)] hover:border-[var(--primary)] transition-colors" title="Toggle light/dark theme" aria-label="Toggle light or dark theme">
          ☾ Dark
        </button>
      </div>
    </div>
  </nav>"""

THEME_SCRIPT = """  <script>
    (function () {
      const root = document.documentElement;
      const btn = document.getElementById("themeToggle");
      const saved = localStorage.getItem("na-tech-theme");
      const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
      function apply(dark) {
        root.classList.toggle("dark", dark);
        if (btn) btn.textContent = dark ? "☀ Light" : "☾ Dark";
      }
      apply(saved ? saved === "dark" : prefersDark);
      if (btn) {
        btn.addEventListener("click", function () {
          const next = !root.classList.contains("dark");
          localStorage.setItem("na-tech-theme", next ? "dark" : "light");
          apply(next);
        });
      }
    })();
  </script>"""


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    json_path = base_dir / "data" / "north_america_tech_evolution_2011_2026.json"
    out_workspace = base_dir / "output" / "tech_salaries_vs_home_prices_na.html"
    out_pages = base_dir / "docs" / "index.html"

    raw = json.loads(json_path.read_text(encoding="utf-8"))
    compact = {
        "years": raw["years"],
        "cad_per_usd": raw["cad_per_usd"],
        "ca_ppp_2026": raw["ca_ppp_2026"],
        "us_cpi": raw["us_cpi"],
        "ca_cpi": raw["ca_cpi"],
        "markets": [
            {
                "market": m["market"],
                "short": m["short"],
                "country": m["country"],
                "region": m["region"],
                "currency": m["currency"],
                "rank": m["rank"],
                "rpp_all": m["rpp_all"],
                "rpp_ex": m["rpp_ex"],
                "rows": [
                    [
                        d["w"],
                        d["wl"],
                        d["hd"],
                        d["hdl"],
                        d["hdp"],
                        d["hc"],
                        d["hcl"],
                        d["hcp"],
                        d["wp"],
                        d["wr"],
                        d["wf"],
                    ]
                    for d in m["data"]
                ],
            }
            for m in raw["markets"]
        ],
    }
    panel_json = json.dumps(compact, separators=(",", ":"))

    html_standalone = (
        HTML_TEMPLATE
        .replace("__TAILWIND_URL__", "https://cdn.tailwindcss.com")
        .replace("__THEME_CSS__", STANDALONE_THEME_CSS)
        .replace("__PAGES_NAV__", PAGES_NAV)
        .replace("__THEME_SCRIPT__", THEME_SCRIPT)
        .replace("__PANEL_JSON__", panel_json)
    )

    for target in (out_workspace, out_pages):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html_standalone, encoding="utf-8")
        print(f"Wrote {target} ({len(html_standalone):,} bytes)")


if __name__ == "__main__":
    main()
