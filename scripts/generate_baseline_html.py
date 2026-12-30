#!/usr/bin/env python3
"""
Generate the standalone 2026 Top 50 Metros interactive scatter plot and CBRE scorecard
table (with Detached Home vs. Condo/Apartment toggle) for both
output/salaries_vs_home_prices.html and docs/baseline-2026.html.
"""

import csv
import json
from pathlib import Path

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Tech Salaries vs. Home Prices — 2026 Top 50 North American Metros</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    :root {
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
      --chart-2: #dc2626;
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
      --chart-2: #f87171;
      --success: #34d399;
      --warning: #fbbf24;
      --error: #f87171;
    }
    .tab-nums { font-variant-numeric: tabular-nums; }
    .bubble { transition: opacity 140ms ease, r 140ms ease, stroke-width 140ms ease; cursor: pointer; }
    .bubble:hover, .bubble.active { stroke: var(--foreground); stroke-width: 2px; fill-opacity: 0.96; }
    .btn-seg {
      border: 1px solid var(--border);
      background: var(--content);
      color: var(--foreground);
      transition: background-color 120ms ease, color 120ms ease, border-color 120ms ease;
    }
    .btn-seg:hover { border-color: var(--primary); }
    .btn-seg[data-active="true"] {
      background: var(--primary);
      color: var(--primary-foreground);
      border-color: var(--primary);
    }
    th.sortable { cursor: pointer; user-select: none; }
    th.sortable:hover { color: var(--foreground); }
  </style>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-0">
  <nav class="border-b border-[var(--border)] bg-[var(--card)]/90 backdrop-blur sticky top-0 z-30">
    <div class="max-w-7xl mx-auto px-3 sm:px-5 py-2 flex flex-wrap items-center justify-between gap-2 text-xs">
      <div class="flex items-center gap-1.5 overflow-x-auto whitespace-nowrap">
        <a href="./" class="px-3 py-1.5 rounded-md font-medium border border-[var(--border)] bg-[var(--content)] text-[var(--foreground)] hover:border-[var(--primary)] transition-colors">
          2011–2026 Evolution (21 Metros)
        </a>
        <a href="./baseline-2026.html" aria-current="page" class="px-3 py-1.5 rounded-md font-semibold bg-[var(--primary)] text-[var(--primary-foreground)]">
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
  </nav>

  <div class="max-w-7xl mx-auto px-3 sm:px-5 py-4 space-y-3 min-w-0">
    <!-- Header -->
    <div class="min-w-0">
      <div class="flex flex-wrap items-center gap-2">
        <h1 class="text-lg sm:text-xl font-semibold tracking-tight text-[var(--foreground)]">
          Tech Salaries vs. Home Prices, North American Metros
        </h1>
        <span class="text-xs px-2 py-0.5 rounded-full bg-[var(--card)] border border-[var(--border)] text-[var(--muted-foreground)]">
          Top 50 CBRE Scorecard Markets · 2026 Snapshot
        </span>
      </div>
      <p class="text-xs text-[var(--muted-foreground)] mt-1">
        Full CBRE Scoring Tech Talent 2026 Top 50 (42 U.S. + 8 Canadian metros) plotted against November 2026 Detached Home and Condo/Apartment prices (Zillow ZHVI SFR/Condo &amp; CREA MLS® HPI Single-Family/Apartment at 1.421 CAD/USD). Click any bubble to pin details.
      </p>
    </div>

    <!-- Scatter Card -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-3 sm:p-4 space-y-3 select-none">
      <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[var(--card-border)] text-xs">
        <div class="flex flex-wrap items-center gap-2">
          <!-- Home Type Toggle -->
          <div class="inline-flex items-center gap-1 p-0.5 rounded-lg bg-[var(--background)] border border-[var(--border)]" role="group" aria-label="Home type">
            <button class="btn-seg px-2.5 py-1 rounded-md font-semibold border-0" data-hometype="detached" data-active="true">Detached Home</button>
            <button class="btn-seg px-2.5 py-1 rounded-md font-semibold border-0" data-hometype="condo" data-active="false">Condo / Apartment</button>
          </div>
          <!-- Country Filter -->
          <div class="inline-flex items-center gap-1.5" role="group" aria-label="Country filter">
            <button class="btn-seg px-2.5 py-1 rounded-md font-medium" data-country="ALL" data-active="true">All (50)</button>
            <button class="btn-seg px-2.5 py-1 rounded-md font-medium" data-country="US" data-active="false">U.S. (42)</button>
            <button class="btn-seg px-2.5 py-1 rounded-md font-medium" data-country="Canada" data-active="false">Canada (8)</button>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-3 text-[var(--muted-foreground)]">
          <button id="flipAxesBtn" type="button" class="btn-seg px-2.5 py-1 rounded-md font-medium" data-active="false" title="Swap Home Price and Tech Wage axes">
            ⇄ Flip Axes
          </button>
          <label class="inline-flex items-center gap-1.5 cursor-pointer">
            <input id="largeOnly" type="checkbox" class="accent-[var(--primary)]" />
            <span>Large (&gt;50k)</span>
          </label>
          <label class="inline-flex items-center gap-1.5 cursor-pointer">
            <input id="showGuides" type="checkbox" checked class="accent-[var(--primary)]" />
            <span>3× / 5× / 8× guides</span>
          </label>
        </div>
      </div>

      <div id="chartWrap" class="relative w-full overflow-x-auto min-w-0">
        <svg id="plot" viewBox="0 0 920 430" class="w-full min-w-[600px] h-auto block" role="img" aria-label="Scatter plot of tech salaries versus home prices across 50 North American metros in 2026"></svg>
        <div id="tooltip" class="hidden pointer-events-none absolute z-20 w-64 rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-xs shadow-lg"></div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 pt-2 border-t border-[var(--card-border)] text-xs text-[var(--muted-foreground)]">
        <div class="flex items-center gap-3">
          <span class="inline-flex items-center gap-1.5">
            <span class="inline-block w-2.5 h-2.5 rounded-full" style="background: var(--chart-1)"></span>
            <span id="legendUS">U.S. (Zillow ZHVI SFR, Nov 2026)</span>
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="inline-block w-2.5 h-2.5 rounded-full" style="background: var(--chart-2)"></span>
            <span id="legendCA">Canada (CREA Single-Family HPI, 1.421 FX)</span>
          </span>
          <span class="hidden sm:inline">· Bubble size = 2025 tech workforce</span>
        </div>
        <span>CBRE Scoring Tech Talent 2026 · Housing Nov 2026</span>
      </div>
    </div>

    <!-- Top 50 CBRE 2026 Scorecard Table -->
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-xl p-3 sm:p-4 space-y-2.5">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-sm font-semibold text-[var(--foreground)]">CBRE 2026 Top 50 Scorecard &amp; Housing Ratios</h2>
          <p class="text-xs text-[var(--muted-foreground)]">Click any column header to sort · Filtered by home type and country/size controls above.</p>
        </div>
        <input id="searchInput" type="search" placeholder="Filter metro…" class="text-xs px-2.5 py-1.5 rounded-md border border-[var(--border)] bg-[var(--content)] text-[var(--foreground)] placeholder:text-[var(--muted-foreground)] focus:outline-none focus:border-[var(--primary)] w-48" />
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-xs text-left border-collapse tab-nums">
          <thead>
            <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
              <th class="sortable py-2 pr-2 font-semibold" data-sort="rank">#</th>
              <th class="sortable py-2 pr-3 font-semibold" data-sort="market">Metro</th>
              <th class="sortable py-2 pr-3 font-semibold" data-sort="country">Country</th>
              <th class="sortable py-2 pr-3 font-semibold text-right" data-sort="score">CBRE Score</th>
              <th class="sortable py-2 pr-3 font-semibold text-right" data-sort="wage">Avg. Tech Wage</th>
              <th id="homeColHdr" class="sortable py-2 pr-3 font-semibold text-right" data-sort="home">Detached Home (USD)</th>
              <th class="sortable py-2 pr-3 font-semibold text-right" data-sort="ratio">Price / Wage</th>
              <th class="sortable py-2 pr-3 font-semibold text-right" data-sort="wf">Tech Workforce</th>
              <th class="sortable py-2 font-semibold text-right" data-sort="growth">3-Yr Growth</th>
            </tr>
          </thead>
          <tbody id="scoreTableBody" class="divide-y divide-[var(--card-border)]"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    const DATA = __DATA_JSON__;

    const LABELS_UNFLIPPED = {
      "SF Bay Area":    {dx: -12, dy: 4, anchor: "end"},
      "Seattle":        {dx: 0,   dy: -14, anchor: "middle"},
      "Boston":         {dx: 10,  dy: 4, anchor: "start"},
      "Austin":         {dx: 10,  dy: 4, anchor: "start"},
      "San Diego":      {dx: 10,  dy: 4, anchor: "start"},
      "New York Metro": {dx: -14, dy: -6, anchor: "end"},
      "Los Angeles-Orange Co.": {dx: -12, dy: -5, anchor: "end"},
      "Vancouver":      {dx: 10,  dy: 4, anchor: "start"},
      "Toronto":        {dx: -13, dy: 4, anchor: "end"},
      "Montreal":       {dx: -11, dy: 4, anchor: "end"},
      "Waterloo Region":{dx: 9,   dy: 4, anchor: "start"},
      "Pittsburgh":     {dx: 9,   dy: 4, anchor: "start"},
      "Dallas-Ft. Worth":{dx: 11, dy: 12, anchor: "start"},
      "Edmonton":       {dx: -8,  dy: 13, anchor: "end"},
      "Washington, D.C.":{dx: 12, dy: -5, anchor: "start"}
    };

    const LABELS_FLIPPED = {
      "SF Bay Area":    {dx: -14, dy: 4, anchor: "end"},
      "Seattle":        {dx: 12,  dy: 4, anchor: "start"},
      "Boston":         {dx: 11,  dy: -6, anchor: "start"},
      "Austin":         {dx: -10, dy: -9, anchor: "end"},
      "San Diego":      {dx: 10,  dy: 4, anchor: "start"},
      "New York Metro": {dx: 14,  dy: 4, anchor: "start"},
      "Los Angeles-Orange Co.": {dx: 12, dy: 4, anchor: "start"},
      "Vancouver":      {dx: 11,  dy: 4, anchor: "start"},
      "Toronto":        {dx: 0,   dy: 18, anchor: "middle"},
      "Montreal":       {dx: 0,   dy: 16, anchor: "middle"},
      "Waterloo Region":{dx: 9,   dy: -8, anchor: "start"},
      "Pittsburgh":     {dx: -9,  dy: 4, anchor: "end"},
      "Dallas-Ft. Worth":{dx: -11, dy: 12, anchor: "end"},
      "Edmonton":       {dx: -8,  dy: 12, anchor: "end"},
      "Washington, D.C.":{dx: -12, dy: -5, anchor: "end"}
    };

    const state = {
      homeType: "detached",
      country: "ALL",
      largeOnly: false,
      showGuides: true,
      flipped: false,
      pinned: null,
      sortKey: "rank",
      sortAsc: true,
      query: ""
    };

    const svg = document.getElementById("plot");
    const tooltip = document.getElementById("tooltip");
    const wrap = document.getElementById("chartWrap");
    const tbody = document.getElementById("scoreTableBody");

    const fmtUSD = n => "$" + Math.round(n).toLocaleString("en-US");
    const fmtK = n => n >= 1e6 ? "$" + (n / 1e6).toFixed(2).replace(/\.00$/, "").replace(/0$/, "") + "M" : "$" + Math.round(n / 1000) + "k";

    const getHome = d => state.homeType === "condo" ? d.hc : d.hd;
    const getLocal = d => state.homeType === "condo" ? d.hcl : d.hdl;
    const getRatio = d => state.homeType === "condo" ? d.rc : d.rd;
    const homeLabel = () => state.homeType === "condo" ? "Condo / Apartment" : "Detached Home";

    function el(tag, attrs = {}, text = null) {
      const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
      if (text !== null) node.textContent = text;
      return node;
    }

    function showTip(d, evt) {
      const home = getHome(d);
      const local = getLocal(d);
      const ratio = getRatio(d);
      const tier = ratio < 3.5
        ? { label: "High value", color: "var(--success)" }
        : ratio <= 5.5
          ? { label: "Moderate", color: "var(--warning)" }
          : { label: "Stretched", color: "var(--error)" };

      const cadLabel = state.homeType === "condo" ? "Local (CREA Apt HPI)" : "Local (CREA SF HPI)";
      const cadLine = d.cur === "CAD"
        ? `<div class="flex justify-between text-[var(--muted-foreground)]"><span>${cadLabel}</span><span class="font-mono tab-nums">CA$${local.toLocaleString("en-US")}</span></div>`
        : "";

      tooltip.innerHTML = `
        <div class="flex items-baseline justify-between gap-2 mb-1">
          <span class="font-semibold text-[var(--foreground)] truncate">${d.market}</span>
          <span class="text-[var(--muted-foreground)] shrink-0">CBRE #${d.rank} · ${d.score.toFixed(1)}</span>
        </div>
        <div class="space-y-0.5">
          <div class="flex justify-between"><span class="text-[var(--muted-foreground)]">Avg. Tech Wage</span><span class="font-mono tab-nums font-medium">${fmtUSD(d.wage)}</span></div>
          <div class="flex justify-between"><span class="text-[var(--muted-foreground)]">${homeLabel()}</span><span class="font-mono tab-nums font-medium">${fmtUSD(home)}</span></div>
          ${cadLine}
          <div class="flex justify-between pt-1 mt-1 border-t border-[var(--card-border)]">
            <span class="text-[var(--muted-foreground)]">Price / Wage</span>
            <span class="font-mono tab-nums font-semibold" style="color:${tier.color}">${ratio.toFixed(2)}× (${tier.label})</span>
          </div>
          <div class="flex justify-between text-[var(--muted-foreground)]"><span>Tech Workforce</span><span class="font-mono tab-nums">${d.wf.toLocaleString("en-US")}</span></div>
        </div>
      `;
      tooltip.classList.remove("hidden");
      positionTip(evt);
    }

    function positionTip(evt) {
      const rect = wrap.getBoundingClientRect();
      const tw = tooltip.offsetWidth || 256;
      const th = tooltip.offsetHeight || 150;
      let left = (evt.clientX - rect.left) + 14;
      let top = (evt.clientY - rect.top) - th / 2;
      if (left + tw > rect.width - 6) left = (evt.clientX - rect.left) - tw - 14;
      if (left < 6) left = 6;
      if (top < 6) top = 6;
      if (top + th > rect.height - 6) top = rect.height - th - 6;
      tooltip.style.left = left + "px";
      tooltip.style.top = top + "px";
    }

    function hideTip() {
      if (!state.pinned) tooltip.classList.add("hidden");
    }

    function getFiltered() {
      return DATA.filter(d =>
        (state.country === "ALL" || d.country === state.country) &&
        (!state.largeOnly || d.size === "Large")
      );
    }

    function syncCopy() {
      const isCondo = state.homeType === "condo";
      document.getElementById("homeColHdr").textContent = isCondo ? "Condo / Apt (USD)" : "Detached Home (USD)";
      document.getElementById("legendUS").textContent = isCondo
        ? "U.S. (Zillow ZHVI Condo, Nov 2026)"
        : "U.S. (Zillow ZHVI SFR, Nov 2026)";
      document.getElementById("legendCA").textContent = isCondo
        ? "Canada (CREA Apartment HPI, 1.421 FX)"
        : "Canada (CREA Single-Family HPI, 1.421 FX)";
    }

    function renderPlot() {
      svg.innerHTML = "";
      const W = 920, H = 430;
      const ml = 68, mr = 22, mt = 18, mb = 46;
      const pw = W - ml - mr, ph = H - mt - mb;

      const filtered = getFiltered();
      const isCondo = state.homeType === "condo";

      const wageMin = state.country === "Canada" ? 65000 : 60000;
      const wageMax = state.country === "Canada" ? 95000 : 225000;
      const homeMin = isCondo
        ? 100000
        : (state.country === "Canada" ? 250000 : 150000);
      const homeMax = isCondo
        ? (state.country === "Canada" ? 540000 : 820000)
        : (state.country === "Canada" ? 1350000 : 1480000);

      const xMin = state.flipped ? homeMin : wageMin;
      const xMax = state.flipped ? homeMax : wageMax;
      const yMin = state.flipped ? wageMin : homeMin;
      const yMax = state.flipped ? wageMax : homeMax;

      const sx = v => ml + (v - xMin) / (xMax - xMin) * pw;
      const sy = v => mt + ph - (v - yMin) / (yMax - yMin) * ph;

      const homeStep = isCondo ? 100000 : 200000;
      const wageStep = state.country === "Canada" ? 5000 : 25000;
      const xStep = state.flipped ? homeStep : wageStep;
      const yStep = state.flipped ? wageStep : homeStep;

      for (let x = Math.ceil(xMin / xStep) * xStep; x <= xMax; x += xStep) {
        const gx = sx(x);
        svg.appendChild(el("line", { x1: gx, y1: mt, x2: gx, y2: mt + ph, stroke: "var(--card-border)", "stroke-width": 1 }));
        svg.appendChild(el("text", { x: gx, y: mt + ph + 18, "text-anchor": "middle", "font-size": 12, fill: "var(--muted-foreground)" }, fmtK(x)));
      }
      for (let y = Math.ceil(yMin / yStep) * yStep; y <= yMax; y += yStep) {
        const gy = sy(y);
        svg.appendChild(el("line", { x1: ml, y1: gy, x2: ml + pw, y2: gy, stroke: "var(--card-border)", "stroke-width": 1 }));
        svg.appendChild(el("text", { x: ml - 9, y: gy + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted-foreground)" }, fmtK(y)));
      }

      if (state.showGuides) {
        const guides = isCondo
          ? [
              { m: 2, label: "2×", color: "var(--success)" },
              { m: 3, label: "3×", color: "var(--success)" },
              { m: 5, label: "5×", color: "var(--warning)" },
              { m: 8, label: "8×", color: "var(--error)" }
            ]
          : [
              { m: 3, label: "3×", color: "var(--success)" },
              { m: 5, label: "5×", color: "var(--warning)" },
              { m: 8, label: "8×", color: "var(--error)" }
            ];
        for (const g of guides) {
          const w1 = Math.max(wageMin, homeMin / g.m);
          const w2 = Math.min(wageMax, homeMax / g.m);
          if (w1 < w2) {
            const p1x = state.flipped ? sx(w1 * g.m) : sx(w1);
            const p1y = state.flipped ? sy(w1) : sy(w1 * g.m);
            const p2x = state.flipped ? sx(w2 * g.m) : sx(w2);
            const p2y = state.flipped ? sy(w2) : sy(w2 * g.m);
            svg.appendChild(el("line", {
              x1: p1x, y1: p1y, x2: p2x, y2: p2y,
              stroke: g.color, "stroke-width": 1.3, "stroke-dasharray": "5,4", opacity: 0.7
            }));
            svg.appendChild(el("text", {
              x: p2x - 4, y: p2y + 14,
              "text-anchor": "end", "font-size": 12, "font-weight": 600, fill: g.color
            }, g.label));
          }
        }
      }

      const homeAxisTitle = `${homeLabel()} Price (USD)`;
      svg.appendChild(el("line", { x1: ml, y1: mt + ph, x2: ml + pw, y2: mt + ph, stroke: "var(--border)", "stroke-width": 1.2 }));
      svg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: mt + ph, stroke: "var(--border)", "stroke-width": 1.2 }));
      svg.appendChild(el("text", {
        x: ml + pw / 2, y: H - 8, "text-anchor": "middle", "font-size": 12, "font-weight": 600, fill: "var(--muted-foreground)"
      }, state.flipped ? homeAxisTitle : "Avg. Tech-Industry Wage (USD)"));
      svg.appendChild(el("text", {
        x: 16, y: mt + ph / 2, "text-anchor": "middle", "font-size": 12, "font-weight": 600,
        fill: "var(--muted-foreground)", transform: `rotate(-90 16 ${mt + ph / 2})`
      }, state.flipped ? "Avg. Tech-Industry Wage (USD)" : homeAxisTitle));

      const sorted = [...filtered].sort((a, b) => b.wf - a.wf);
      const rScale = wf => 4.5 + Math.sqrt(wf / 394300) * 14;
      const labelMap = state.flipped ? LABELS_FLIPPED : LABELS_UNFLIPPED;

      for (const d of sorted) {
        const home = getHome(d);
        const cx = sx(state.flipped ? home : d.wage);
        const cy = sy(state.flipped ? d.wage : home);
        const r = rScale(d.wf);
        const fill = d.country === "US" ? "var(--chart-1)" : "var(--chart-2)";
        const isPinned = state.pinned && state.pinned.market === d.market;
        const c = el("circle", {
          cx, cy, r, fill, "fill-opacity": 0.78,
          stroke: isPinned ? "var(--foreground)" : "var(--card)",
          "stroke-width": isPinned ? 2.2 : 1.1,
          class: "bubble" + (isPinned ? " active" : "")
        });
        c.addEventListener("mouseenter", e => { if (!state.pinned) showTip(d, e); });
        c.addEventListener("mousemove", e => { if (!state.pinned) positionTip(e); });
        c.addEventListener("mouseleave", hideTip);
        c.addEventListener("click", e => {
          e.stopPropagation();
          if (state.pinned && state.pinned.market === d.market) {
            state.pinned = null;
            tooltip.classList.add("hidden");
          } else {
            state.pinned = d;
            showTip(d, e);
          }
          renderPlot();
        });
        svg.appendChild(c);

        if (labelMap[d.market] || state.country === "Canada") {
          const cfg = labelMap[d.market] || { dx: 9, dy: 4, anchor: "start" };
          const labelTxt = d.market === "Los Angeles-Orange Co." ? "Los Angeles-OC" : d.market;
          svg.appendChild(el("text", {
            x: cx + cfg.dx, y: cy + cfg.dy,
            "text-anchor": cfg.anchor, "font-size": 11.5, "font-weight": 500,
            fill: "var(--foreground)", "pointer-events": "none"
          }, labelTxt));
        }
      }
    }

    function renderTable() {
      const q = state.query.trim().toLowerCase();
      let rows = getFiltered().filter(d => !q || d.market.toLowerCase().includes(q) || d.country.toLowerCase().includes(q));
      const key = state.sortKey;
      const dir = state.sortAsc ? 1 : -1;
      const valFor = (d) => key === "home" ? getHome(d) : (key === "ratio" ? getRatio(d) : d[key]);
      rows.sort((a, b) => {
        const av = valFor(a), bv = valFor(b);
        if (typeof av === "string") return av.localeCompare(bv) * dir;
        return (av - bv) * dir;
      });
      tbody.innerHTML = rows.map(d => {
        const home = getHome(d);
        const ratio = getRatio(d);
        const badgeColor = d.country === "US" ? "var(--chart-1)" : "var(--chart-2)";
        const ratioColor = ratio < 3.5 ? "var(--success)" : ratio <= 5.5 ? "var(--warning)" : "var(--error)";
        const gSign = d.growth > 0 ? "+" : "";
        return `
          <tr class="hover:bg-[var(--content)]/60 transition-colors">
            <td class="py-1.5 pr-2 text-[var(--muted-foreground)]">${d.rank}</td>
            <td class="py-1.5 pr-3 font-medium text-[var(--foreground)]">${d.market}</td>
            <td class="py-1.5 pr-3">
              <span class="inline-flex items-center gap-1.5 text-[var(--muted-foreground)]">
                <span class="w-2 h-2 rounded-full inline-block" style="background:${badgeColor}"></span>${d.country}
              </span>
            </td>
            <td class="py-1.5 pr-3 text-right font-semibold text-[var(--foreground)]">${d.score.toFixed(2)}</td>
            <td class="py-1.5 pr-3 text-right">${fmtUSD(d.wage)}</td>
            <td class="py-1.5 pr-3 text-right">${fmtUSD(home)}</td>
            <td class="py-1.5 pr-3 text-right font-semibold" style="color:${ratioColor}">${ratio.toFixed(2)}×</td>
            <td class="py-1.5 pr-3 text-right text-[var(--muted-foreground)]">${d.wf.toLocaleString("en-US")}</td>
            <td class="py-1.5 text-right text-[var(--muted-foreground)]">${gSign}${d.growth.toFixed(1)}%</td>
          </tr>`;
      }).join("");
    }

    function renderAll() {
      syncCopy();
      renderPlot();
      renderTable();
    }

    document.querySelectorAll("[data-hometype]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.homeType = btn.dataset.hometype;
        state.pinned = null;
        tooltip.classList.add("hidden");
        document.querySelectorAll("[data-hometype]").forEach(b => b.dataset.active = String(b === btn));
        renderAll();
      });
    });

    document.querySelectorAll("[data-country]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.country = btn.dataset.country;
        state.pinned = null;
        tooltip.classList.add("hidden");
        document.querySelectorAll("[data-country]").forEach(b => b.dataset.active = String(b === btn));
        renderAll();
      });
    });

    const flipBtn = document.getElementById("flipAxesBtn");
    flipBtn.addEventListener("click", () => {
      state.flipped = !state.flipped;
      flipBtn.dataset.active = String(state.flipped);
      renderPlot();
    });

    document.getElementById("largeOnly").addEventListener("change", e => {
      state.largeOnly = e.target.checked;
      state.pinned = null;
      tooltip.classList.add("hidden");
      renderAll();
    });

    document.getElementById("showGuides").addEventListener("change", e => {
      state.showGuides = e.target.checked;
      renderPlot();
    });

    document.getElementById("searchInput").addEventListener("input", e => {
      state.query = e.target.value;
      renderTable();
    });

    document.querySelectorAll("th.sortable").forEach(th => {
      th.addEventListener("click", () => {
        const k = th.dataset.sort;
        if (state.sortKey === k) {
          state.sortAsc = !state.sortAsc;
        } else {
          state.sortKey = k;
          state.sortAsc = (k === "rank" || k === "market" || k === "country");
        }
        renderTable();
      });
    });

    document.addEventListener("click", () => {
      if (state.pinned) {
        state.pinned = null;
        tooltip.classList.add("hidden");
        renderPlot();
      }
    });

    renderAll();
  </script>
  <script>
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
  </script>
</body>
</html>
"""


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    csv_path = base_dir / "data" / "north_america_tech_salaries_housing_2026.csv"

    records = []
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records.append(
                {
                    "rank": int(row["rank"]),
                    "market": row["market"],
                    "country": row["country"],
                    "size": row["market_size"],
                    "score": float(row["cbre_score"]),
                    "wf": int(float(row["tech_workforce_2025"])),
                    "growth": float(row["workforce_3yr_growth_pct"]),
                    "wage": int(round(float(row["avg_tech_industry_wage_usd"]))),
                    "hd": int(round(float(row["detached_price_usd"]))),
                    "hdl": int(round(float(row["detached_price_local"]))),
                    "rd": round(float(row["detached_ratio"]), 2),
                    "hc": int(round(float(row["condo_price_usd"]))),
                    "hcl": int(round(float(row["condo_price_local"]))),
                    "rc": round(float(row["condo_ratio"]), 2),
                    "cur": row["local_currency"],
                }
            )

    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(records, separators=(",", ":")))
    for target in (base_dir / "output" / "salaries_vs_home_prices.html", base_dir / "docs" / "baseline-2026.html"):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        print(f"Wrote {target} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
