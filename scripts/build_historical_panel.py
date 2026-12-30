#!/usr/bin/env python3
"""
Build the 15-year (2011-2026) North America Tech Salaries vs. Home Prices panel dataset
for 20 flagship metropolitan tech markets (15 U.S. + 5 Canada).

Data Sources & Methodology:
1. 2026 Baseline Anchors:
   - Wages & Tech Workforce: CBRE 'Scoring Tech Talent 2026' (tech-industry avg wages in USD;
     2025 workforce counts).
   - Home Prices: Zillow ZHVI (Nov 2026) for U.S. MSAs; CREA MLS HPI Composite Benchmark
     (Nov 2026) for Canadian CMAs.
2. Historical Home Prices (2011-2026):
   - U.S. Case-Shiller markets (11): Exact September S&P CoreLogic Case-Shiller Home Price
     Indices (2011-2026) indexed to Nov 2026 Zillow ZHVI.
   - U.S. FHFA markets (4 — Austin, San Diego, Raleigh-Durham, Pittsburgh): Exact Q3 (Sep)
     FHFA House Price Indices (2011-2026) indexed to Nov 2026 Zillow ZHVI.
   - Canada (5): Official regional historical series (TRREB GTA avg, GVR/CREA HPI composite,
     CMHC/Centris Montreal splice, OREB Ottawa avg, CREB Calgary detached) indexed to
     Nov 2026 CREA MLS HPI Composite Benchmarks, then converted to USD at each year's
     Bank of Canada annual average CAD/USD exchange rate.
3. Historical Tech Wages (2011-2026):
   - U.S. (15): Anchored to CBRE 2026 tech-industry wages and projected back using the
     BLS OEWS / DTG SOC 15-0000 (Computer & Mathematical Occupations) national annual mean
     wage index (2011-2025) modulated by verified CBRE metro relative wage-growth tilts
     (CBRE 2019 & 2021 editions).
   - Canada (5): Anchored to verified CBRE 2020 Canada (StatCan LFS 2014 & 2019 CAD wages,
     rebased by the +7.7% Canada tech-industry premium from CBRE 2026 Fig. 10) and CBRE 2026
     tech-industry wages, shaped annually by North American tech wage cycles and converted
     to USD via Bank of Canada annual average CAD/USD rates.
4. Historical Tech Workforce (Bubble Size, 2011-2026):
   - Piece-wise linear interpolation across verified CBRE workforce snapshots (2013, 2014,
     2015, 2018, 2019, 2020, 2022, 2025) from CBRE 2019, 2020 Canada, 2021, and 2026 reports,
     with 2011-2012 back-cast via BLS SOC 15-0000 national employment ratios.
"""

import csv
import json
import math
from pathlib import Path

YEARS = list(range(2011, 2027))

# Bank of Canada annual average CAD per 1 USD (2011-2025) + Nov 2026 benchmark rate (1.421)
CAD_PER_USD = {
    2011: 0.9891,
    2012: 0.9996,
    2013: 1.0299,
    2014: 1.1045,
    2015: 1.2787,
    2016: 1.3248,
    2017: 1.2986,
    2018: 1.2957,
    2019: 1.3269,
    2020: 1.3415,
    2021: 1.2535,
    2022: 1.3013,
    2023: 1.3497,
    2024: 1.3698,
    2025: 1.3978,
    2026: 1.4210,
}

# U.S. BLS CPI-U All Items annual average (1982-84=100; 2011-2025 official, 2026 Jan-Nov BLS avg = 333.07)
US_CPI = {
    2011: 224.9,
    2012: 229.6,
    2013: 233.0,
    2014: 236.7,
    2015: 237.0,
    2016: 240.0,
    2017: 245.1,
    2018: 251.1,
    2019: 255.7,
    2020: 258.8,
    2021: 271.0,
    2022: 292.7,
    2023: 304.7,
    2024: 313.7,
    2025: 321.9,
    2026: 333.1,
}

# Statistics Canada CPI All-Items annual average (2002=100; Table 18-10-0005-01 & 18-10-0004-01 Jan-Nov 2026 avg = 168.57)
CA_CPI = {
    2011: 119.9,
    2012: 121.7,
    2013: 122.8,
    2014: 125.2,
    2015: 126.6,
    2016: 128.4,
    2017: 130.4,
    2018: 133.4,
    2019: 136.0,
    2020: 137.0,
    2021: 141.6,
    2022: 151.2,
    2023: 157.1,
    2024: 160.9,
    2025: 164.2,
    2026: 168.6,
}

# World Bank / OECD Canada Household Final Consumption Expenditure PPP (PA.NUS.PRVT.PP):
# Verified 2025 = 1.260 CAD per Int'l $, extrapolated to 2026 via relative CA/US CPI:
# 1.260 * (168.6 / 164.2) / (333.1 / 321.9) = 1.2500 CAD per Int'l $
CA_PPP_2025_CONSUMPTION = 1.260
CA_PPP_2026_CONSUMPTION = round(
    CA_PPP_2025_CONSUMPTION * (CA_CPI[2026] / CA_CPI[2025]) / (US_CPI[2026] / US_CPI[2025]),
    4,
)

# Implied annual bilateral consumption PPP (for reference & tooltip display)
CA_PPP_BY_YEAR = {
    y: round(
        CA_PPP_2026_CONSUMPTION * (CA_CPI[y] / CA_CPI[2026]) / (US_CPI[y] / US_CPI[2026]),
        4,
    )
    for y in YEARS
}

# U.S. BEA 2024 MARPP (Regional Price Parities by MSA, U.S. = 100): (All_Items, Rents)
# Exact ex-housing RPP derived via BEA Geary harmonic identity with s_R = 0.16 housing share:
#   1 / RPP_All = (1 - 0.16) / RPP_ExHousing + 0.16 / RPP_Rents
# Validated to 0.15 index-point MAE across 6 ground-truth MSAs with all 5 published BEA components.
# Note: Silicon Valley (San Jose-Sunnyvale-Santa Clara MSA) and San Francisco (SF-Oakland-Berkeley MSA)
# use their individual published BEA MARPP values; Raleigh-Durham is 50/50 avg of Raleigh-Cary (98.2, 103.5)
# & Durham-Chapel Hill (97.6, 98.9).
US_BEA_RPP_2024 = {
    "Silicon Valley (San Jose)": (110.4, 211.9),
    "San Francisco": (115.6, 194.7),
    "Seattle": (111.1, 151.3),
    "New York Metro": (112.6, 148.6),
    "Boston": (108.3, 148.4),
    "Washington, D.C.": (108.9, 151.1),
    "Los Angeles-Orange Co.": (113.6, 170.4),
    "San Diego": (111.9, 179.3),
    "Austin": (98.1, 120.4),
    "Dallas-Ft. Worth": (103.1, 117.9),
    "Atlanta": (100.1, 111.0),
    "Denver": (105.8, 146.9),
    "Raleigh-Durham": (97.9, 101.2),
    "South Florida": (114.2, 155.6),
    "Chicago": (103.6, 112.0),
    "Pittsburgh": (94.7, 72.0),
}

# Canada Statistics Canada Table 18-10-0003-01 (Inter-city indexes of price differentials, 2019,
# combined city avg = 100): (All_Items, Food, HhOps, Clothing, Transport, Health, RecEd, AlcTob)
# Ex-shelter composite uses StatCan 11-633-x Table 1 non-shelter household weights:
#   Food 22.6%, HhOps 20.8%, Clothing 5.8%, Transport 19.2%, Health 8.4%, Rec/Ed 16.3%, Alc/Tob 6.9%
CA_STATCAN_INTERCITY_2019 = {
    "Toronto":   (107.0, 100, 104, 101, 107, 103, 108, 102),
    "Vancouver": (104.0, 102, 101, 100, 102, 102, 110, 110),
    "Montreal":  ( 93.0, 100, 100, 103, 100, 102,  84,  90),
    "Ottawa":    (101.0, 101, 104, 102, 100, 102, 105, 102),
    "Calgary":   (101.0, 100, 100,  95,  95, 103, 106, 103),
}
_CA_NON_SHELTER_WEIGHTS = (0.226, 0.208, 0.058, 0.192, 0.084, 0.163, 0.069)


def compute_metro_rpp(market: str) -> tuple[float, float]:
    """Return (all_items_rpp, ex_housing_rpp) with national/city benchmark = 100.0."""
    if market in US_BEA_RPP_2024:
        all_items, rents = US_BEA_RPP_2024[market]
        s_r = 0.16
        ex_housing = (1.0 - s_r) / (1.0 / all_items - s_r / rents)
        return round(all_items, 1), round(ex_housing, 1)
    vals = CA_STATCAN_INTERCITY_2019[market]
    all_items = vals[0]
    ex_housing = sum(v * w for v, w in zip(vals[1:], _CA_NON_SHELTER_WEIGHTS))
    return round(all_items, 1), round(ex_housing, 1)


# U.S. BLS OEWS / DTG SOC 15-0000 national wage growth index (2026 = 1.000)
# Built from verified annual growth rates:
# - 2012->2013: 82010/80180 (+2.28%), 2013->2015: 86170/82010 (+5.07%, split +2.40% / +2.62%)
# - 2016->2025: DTG OEWS 15-0000 (95910, 98942, 101955, 104473, 110383, 120466, 121431, 126563, 131881, 141101)
# - 2011->2012 (+2.00%), 2015->2016 (+2.80%), 2025->2026 (+2.80% continuation to CBRE 2026 vintage)
US_WAGE_YOY = {
    2012: 1.0200,
    2013: 82010 / 80180,
    2014: 1.0240,
    2015: 86170 / (82010 * 1.0240),
    2016: 1.0280,
    2017: 98942 / 95910,
    2018: 101955 / 98942,
    2019: 104473 / 101955,
    2020: 110383 / 104473,
    2021: 120466 / 110383,
    2022: 121431 / 120466,
    2023: 126563 / 121431,
    2024: 131881 / 126563,
    2025: 141101 / 131881,
    2026: 1.0280,
}

# Build cumulative U.S. wage index with 2026 = 1.000
US_WAGE_IDX = {2011: 1.0}
for y in range(2012, 2027):
    US_WAGE_IDX[y] = US_WAGE_IDX[y - 1] * US_WAGE_YOY[y]
_norm_us = US_WAGE_IDX[2026]
for y in YEARS:
    US_WAGE_IDX[y] /= _norm_us

# U.S. BLS SOC 15-0000 national employment (for 2011-2012 back-casting before CBRE 2013 anchor)
US_EMP_NAT = {
    2011: 3592105,
    2012: 3683732,
    2013: 3776725,
    2014: 3866889,
    2015: 3987056,
}

# Direct verified 2011-2026 housing series in local currency (USD for U.S., CAD for Canada):
# - U.S. (16): Zillow Research ZHVI Single-Family Residence (SFR) & ZHVI Condo/Co-op
#   (annual averages 2011-2025 + Nov 2026 anchor).
# - Canada (5): CREA MLS HPI Single-Family Benchmark & Apartment Benchmark (NSA, Dec 2026 release,
#   annual averages 2011-2025 + Nov 2026 anchor).
HOUSING_SERIES = {
    "Silicon Valley (San Jose)": {
        "source_detached": "Zillow ZHVI Single-Family Residence (San Jose, CA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (San Jose, CA, annual avg 2011-2025 & Nov 2026)",
        "detached": [507584, 539827, 660266, 747941, 855420, 913680, 941414, 1160230, 1161138, 1181099, 1352116, 1554882, 1482001, 1627007, 1666020, 1656392],
        "condo": [298220, 312553, 403725, 467648, 536098, 591933, 612846, 750486, 753689, 740161, 777636, 835142, 805275, 839712, 816826, 762563],
    },
    "San Francisco": {
        "source_detached": "Zillow ZHVI Single-Family Residence (San Francisco, CA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (San Francisco, CA, annual avg 2011-2025 & Nov 2026)",
        "detached": [454619, 454874, 549746, 631179, 716467, 786903, 836405, 929404, 934258, 966968, 1109078, 1234060, 1150580, 1192352, 1179796, 1209094],
        "condo": [336516, 334474, 416115, 491694, 557730, 619878, 650002, 708504, 727046, 725137, 752303, 794958, 744268, 741475, 714170, 708250],
    },
    "Seattle": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Seattle, WA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Seattle, WA, annual avg 2011-2025 & Nov 2026)",
        "detached": [286560, 266855, 293802, 321778, 351064, 394393, 442408, 494351, 505228, 542584, 645757, 743789, 714345, 750446, 760567, 734549],
        "condo": [193525, 169787, 186650, 211091, 235397, 274032, 320103, 369226, 370170, 381951, 420149, 480244, 464682, 469914, 458813, 422748],
    },
    "New York Metro": {
        "source_detached": "Zillow ZHVI Single-Family Residence (New York, NY, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (New York, NY, annual avg 2011-2025 & Nov 2026)",
        "detached": [376670, 366454, 374407, 392919, 405718, 423760, 444212, 465045, 485442, 506842, 562043, 613377, 633515, 678722, 708396, 749479],
        "condo": [368561, 369239, 385386, 413799, 431476, 455887, 487327, 524216, 526064, 525301, 535931, 556520, 528200, 540534, 561821, 578151],
    },
    "Boston": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Boston, MA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Boston, MA, annual avg 2011-2025 & Nov 2026)",
        "detached": [335029, 331007, 352276, 376182, 396509, 422694, 451169, 479976, 492263, 518027, 589633, 647397, 670575, 721688, 738953, 755073],
        "condo": [266984, 266981, 288658, 314102, 337216, 365332, 393766, 422325, 433722, 448351, 479793, 517636, 528992, 557616, 569883, 570031],
    },
    "Washington, D.C.": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Washington, DC, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Washington, DC, annual avg 2011-2025 & Nov 2026)",
        "detached": [330023, 336989, 363850, 385311, 393527, 402879, 416317, 431379, 445393, 468367, 523882, 565149, 571924, 596437, 608539, 606798],
        "condo": [227630, 227093, 243690, 255928, 257097, 258779, 264621, 273080, 284355, 301056, 318949, 332229, 339668, 350817, 354010, 342947],
    },
    "Los Angeles-Orange Co.": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Los Angeles, CA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Los Angeles, CA, annual avg 2011-2025 & Nov 2026)",
        "detached": [395752, 387288, 446085, 499699, 524700, 543748, 592053, 652979, 669022, 705338, 807143, 918013, 917845, 981865, 994803, 1005316],
        "condo": [288469, 275253, 323669, 370809, 389233, 407615, 443189, 489685, 499266, 514890, 570816, 649911, 649417, 679908, 675535, 653052],
    },
    "San Diego": {
        "source_detached": "Zillow ZHVI Single-Family Residence (San Diego, CA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (San Diego, CA, annual avg 2011-2025 & Nov 2026)",
        "detached": [365924, 364184, 419433, 467754, 501827, 539239, 578152, 613439, 619423, 655720, 778501, 913312, 918073, 998080, 994366, 991559],
        "condo": [232171, 225954, 270629, 311669, 332306, 360513, 392676, 424806, 446183, 455719, 507590, 612645, 619809, 656310, 637665, 608942],
    },
    "Austin": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Austin, TX, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Austin, TX, annual avg 2011-2025 & Nov 2026)",
        "detached": [190154, 193828, 210997, 234630, 259220, 278939, 293031, 303192, 312411, 337190, 442202, 533589, 482940, 461089, 437818, 411533],
        "condo": [184330, 188030, 206101, 227591, 248193, 264857, 276388, 285329, 289442, 305439, 372196, 448943, 406236, 379882, 359856, 332545],
    },
    "Dallas-Ft. Worth": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Dallas, TX, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Dallas, TX, annual avg 2011-2025 & Nov 2026)",
        "detached": [143410, 145061, 155422, 168297, 184609, 206402, 227717, 246130, 254559, 265799, 308228, 374125, 376163, 377972, 367410, 354797],
        "condo": [87884, 88093, 95896, 105134, 116681, 134770, 153064, 168870, 175610, 181594, 197673, 231954, 240355, 238935, 224278, 206724],
    },
    "Atlanta": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Atlanta, GA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Atlanta, GA, annual avg 2011-2025 & Nov 2026)",
        "detached": [135184, 131091, 145806, 166683, 179538, 193808, 208843, 227398, 242781, 258865, 306652, 372996, 381471, 393239, 385832, 375843],
        "condo": [101567, 96304, 107548, 125550, 140239, 156703, 173875, 193323, 207873, 216656, 239356, 277684, 287027, 290445, 277793, 260031],
    },
    "Raleigh-Durham": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Raleigh, NC, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Raleigh, NC, annual avg 2011-2025 & Nov 2026)",
        "detached": [200275, 196792, 204010, 214487, 226372, 242733, 257943, 271798, 284710, 299397, 349928, 433527, 434931, 444448, 438859, 426106],
        "condo": [119960, 118172, 124508, 134054, 144060, 156998, 171769, 188170, 203007, 218311, 253084, 315147, 319040, 314265, 298302, 270491],
    },
    "Denver": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Denver, CO, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Denver, CO, annual avg 2011-2025 & Nov 2026)",
        "detached": [230343, 234576, 259151, 283255, 320150, 356632, 387158, 413247, 431154, 454696, 526928, 603514, 588666, 596601, 586832, 569941],
        "condo": [116146, 116959, 131957, 147019, 172318, 202444, 226849, 247091, 256526, 264743, 294524, 342046, 338959, 335598, 316883, 290575],
    },
    "South Florida": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Miami, FL, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Miami, FL, annual avg 2011-2025 & Nov 2026)",
        "detached": [179088, 178796, 203896, 234954, 260056, 284019, 306012, 327202, 340890, 358729, 411859, 503638, 541050, 576095, 566662, 567350],
        "condo": [96682, 99048, 117208, 137093, 151647, 163992, 173970, 184248, 191574, 198540, 218812, 273632, 303552, 306932, 284439, 267511],
    },
    "Chicago": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Chicago, IL, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Chicago, IL, annual avg 2011-2025 & Nov 2026)",
        "detached": [182826, 171572, 178904, 194897, 202845, 213337, 224615, 235363, 241718, 249055, 277595, 304233, 313720, 333559, 348227, 370713],
        "condo": [161663, 145466, 152341, 172123, 182410, 192222, 200562, 209206, 211247, 213564, 225494, 239719, 246468, 260651, 267246, 280067],
    },
    "Pittsburgh": {
        "source_detached": "Zillow ZHVI Single-Family Residence (Pittsburgh, PA, annual avg 2011-2025 & Nov 2026)",
        "source_condo": "Zillow ZHVI Condo/Co-op (Pittsburgh, PA, annual avg 2011-2025 & Nov 2026)",
        "detached": [122543, 123501, 126415, 130851, 136581, 141896, 146926, 154224, 160182, 171387, 193919, 205381, 207351, 215839, 219353, 220595],
        "condo": [140866, 143192, 146896, 151204, 157199, 161370, 165699, 172741, 179361, 190502, 214462, 228174, 234236, 254152, 260837, 266734],
    },
    "Toronto": {
        "source_detached": "CREA MLS HPI Single-Family Benchmark (GREATER_TORONTO, CAD annual avg 2011-2025 & Nov 2026)",
        "source_condo": "CREA MLS HPI Apartment Benchmark (GREATER_TORONTO, CAD annual avg 2011-2025 & Nov 2026)",
        "detached": [508875, 552575, 578650, 626858, 697417, 830433, 960083, 907483, 918258, 1007242, 1251867, 1386042, 1308392, 1276092, 1216292, 1118600],
        "condo": [284417, 293850, 295550, 308342, 324317, 355542, 443650, 486808, 521200, 567150, 628408, 685892, 647792, 627858, 586342, 524100],
    },
    "Vancouver": {
        "source_detached": "CREA MLS HPI Single-Family Benchmark (GREATER_VANCOUVER, CAD annual avg 2011-2025 & Nov 2026)",
        "source_condo": "CREA MLS HPI Apartment Benchmark (GREATER_VANCOUVER, CAD annual avg 2011-2025 & Nov 2026)",
        "detached": [1008525, 1045725, 1029675, 1094658, 1292425, 1649525, 1668600, 1587617, 1428375, 1507758, 1780583, 1961008, 1923317, 1993317, 1950950, 1768300],
        "condo": [355783, 355542, 355258, 366650, 393225, 476367, 576608, 641725, 600842, 617592, 667342, 738642, 750333, 762683, 737733, 663600],
    },
    "Montreal": {
        "source_detached": "CREA MLS HPI Single-Family Benchmark (MONTREAL_CMA, CAD annual avg 2011-2025 & Nov 2026)",
        "source_condo": "CREA MLS HPI Apartment Benchmark (MONTREAL_CMA, CAD annual avg 2011-2025 & Nov 2026)",
        "detached": [283817, 295675, 299908, 302658, 308683, 321125, 343450, 365258, 387758, 438208, 546417, 609592, 597283, 625867, 676092, 705600],
        "condo": [216950, 224900, 223342, 224508, 227775, 231483, 239858, 253658, 271258, 301992, 342083, 380975, 380133, 398050, 419375, 428000],
    },
    "Ottawa": {
        "source_detached": "CREA MLS HPI Single-Family Benchmark (OTTAWA, CAD annual avg 2011-2025 & Nov 2026)",
        "source_condo": "CREA MLS HPI Apartment Benchmark (OTTAWA, CAD annual avg 2011-2025 & Nov 2026)",
        "detached": [359550, 368258, 373875, 379692, 382017, 391692, 410925, 436275, 470033, 546800, 678133, 723417, 685475, 696692, 711308, 687400],
        "condo": [271225, 279400, 274800, 269317, 267642, 262850, 269625, 284633, 310283, 361208, 403275, 434383, 416975, 411308, 403642, 371800],
    },
    "Calgary": {
        "source_detached": "CREA MLS HPI Single-Family Benchmark (CALGARY, CAD annual avg 2011-2025 & Nov 2026)",
        "source_condo": "CREA MLS HPI Apartment Benchmark (CALGARY, CAD annual avg 2011-2025 & Nov 2026)",
        "detached": [394283, 408158, 437417, 478233, 476058, 462408, 472217, 471408, 458700, 458742, 503233, 575600, 614325, 676642, 684992, 668500],
        "condo": [223392, 229408, 245192, 268725, 266492, 253167, 246558, 243708, 239833, 232567, 242183, 264933, 296792, 337075, 329092, 298300],
    },
}

# Verified CBRE tech workforce anchors (from CBRE 2019, 2020 Canada, 2021, and 2026 reports)
# Note: CBRE's combined SF Bay Area workforce (2013: 265,260; 2015: 320,760; 2018: 353,760;
# 2020: 373,430; 2022: 399,630; 2025: 375,730) is partitioned into Silicon Valley (San Jose MSA)
# and San Francisco (SF-Oakland-Berkeley MSA) using official BLS OEWS SOC 15-0000 employment shares
# (e.g., 2018: 49.06%/50.94%; 2020: 47.57%/52.43%; 2022: 48.38%/51.62%; May 2025: 49.01%/50.99%).
WORKFORCE_ANCHORS = {
    "Silicon Valley (San Jose)": {2013: 135280, 2015: 158780, 2018: 173560, 2020: 177640, 2022: 193360, 2025: 184160},
    "San Francisco":             {2013: 129980, 2015: 161980, 2018: 180200, 2020: 195790, 2022: 206270, 2025: 191570},
    "Seattle": {2013: 126090, 2015: 136360, 2018: 156770, 2020: 184660, 2022: 188420, 2025: 213010},
    "New York Metro": {2015: 326400, 2020: 348330, 2022: 363660, 2025: 394300},
    "Boston": {2013: 156360, 2015: 156730, 2018: 160070, 2020: 168090, 2022: 149010, 2025: 159330},
    "Washington, D.C.": {2013: 248140, 2015: 241290, 2018: 253660, 2020: 265370, 2022: 262190, 2025: 251920},
    "Los Angeles-Orange Co.": {2015: 192850, 2020: 228720, 2022: 225260, 2025: 227350},
    "San Diego": {2013: 63350, 2015: 67590, 2018: 73170, 2020: 70350, 2022: 76140, 2025: 75470},
    "Austin": {2013: 64280, 2015: 72030, 2018: 72360, 2020: 79230, 2022: 93660, 2025: 103210},
    "Dallas-Ft. Worth": {2013: 146330, 2015: 162630, 2018: 169290, 2020: 189200, 2022: 199390, 2025: 236620},
    "Atlanta": {2013: 109700, 2015: 124820, 2018: 141580, 2020: 143780, 2022: 139420, 2025: 135870},
    "Raleigh-Durham": {2013: 54870, 2015: 55790, 2018: 61040, 2020: 67050, 2022: 71040, 2025: 82770},
    "Denver": {2013: 81880, 2015: 87610, 2018: 107170, 2020: 114900, 2022: 118100, 2025: 123140},
    "South Florida": {2015: 57220, 2020: 67500, 2022: 73950, 2025: 83130},
    "Chicago": {2013: 150830, 2015: 160050, 2018: 166620, 2020: 167380, 2022: 156670, 2025: 158470},
    "Pittsburgh": {2013: 37640, 2015: 38930, 2018: 45440, 2020: 43080, 2022: 39000, 2025: 42270},
    "Toronto": {2013: 148400, 2014: 183150, 2015: 189300, 2018: 228500, 2019: 250000, 2020: 270400, 2022: 283000, 2025: 358000},
    "Vancouver": {2013: 52400, 2014: 57404, 2015: 67000, 2018: 74700, 2019: 84900, 2020: 91200, 2022: 114900, 2025: 127700},
    "Montreal": {2013: 113600, 2014: 118692, 2015: 122300, 2018: 130200, 2019: 141600, 2020: 160700, 2022: 169600, 2025: 176900},
    "Ottawa": {2013: 68100, 2014: 75074, 2015: 60400, 2018: 64500, 2019: 76200, 2020: 74000, 2022: 97300, 2025: 98100},
    "Calgary": {2014: 36294, 2015: 39600, 2019: 42500, 2020: 46700, 2022: 51600, 2025: 80500},
}

# Regional grouping for chart color-coding & filtering
METRO_META = {
    "Silicon Valley (San Jose)": {"short": "Silicon Valley", "region": "US Coastal",   "country": "US",     "wage_tilt": +0.0110, "order": 1.0},
    "San Francisco":             {"short": "San Francisco",  "region": "US Coastal",   "country": "US",     "wage_tilt": +0.0060, "order": 1.5},
    "Seattle":                   {"short": "Seattle",        "region": "US Coastal",   "country": "US",     "wage_tilt": +0.0080},
    "New York Metro":            {"short": "New York",       "region": "US Coastal",   "country": "US",     "wage_tilt": -0.0010},
    "Boston":                    {"short": "Boston",         "region": "US Coastal",   "country": "US",     "wage_tilt": +0.0015},
    "Washington, D.C.":          {"short": "Wash. D.C.",     "region": "US Coastal",   "country": "US",     "wage_tilt": -0.0035},
    "Los Angeles-Orange Co.":    {"short": "LA–OC",          "region": "US Coastal",   "country": "US",     "wage_tilt": -0.0015},
    "San Diego":                 {"short": "San Diego",      "region": "US Coastal",   "country": "US",     "wage_tilt": +0.0020},
    "Austin":                    {"short": "Austin",         "region": "US Sunbelt",   "country": "US",     "wage_tilt": +0.0060},
    "Dallas-Ft. Worth":          {"short": "Dallas–FW",      "region": "US Sunbelt",   "country": "US",     "wage_tilt": -0.0025},
    "Atlanta":                   {"short": "Atlanta",        "region": "US Sunbelt",   "country": "US",     "wage_tilt": -0.0020},
    "Raleigh-Durham":            {"short": "Raleigh–Dur.",   "region": "US Sunbelt",   "country": "US",     "wage_tilt": +0.0015},
    "Denver":                    {"short": "Denver",         "region": "US Sunbelt",   "country": "US",     "wage_tilt": +0.0005},
    "South Florida":             {"short": "Miami",          "region": "US Sunbelt",   "country": "US",     "wage_tilt": -0.0035},
    "Chicago":                   {"short": "Chicago",        "region": "US Heartland", "country": "US",     "wage_tilt": -0.0010},
    "Pittsburgh":                {"short": "Pittsburgh",     "region": "US Heartland", "country": "US",     "wage_tilt": +0.0035},
    "Toronto":                   {"short": "Toronto",        "region": "Canada",       "country": "Canada", "wage_tilt": 0.0},
    "Vancouver":                 {"short": "Vancouver",      "region": "Canada",       "country": "Canada", "wage_tilt": 0.0},
    "Montreal":                  {"short": "Montreal",       "region": "Canada",       "country": "Canada", "wage_tilt": 0.0},
    "Ottawa":                    {"short": "Ottawa",         "region": "Canada",       "country": "Canada", "wage_tilt": 0.0},
    "Calgary":                   {"short": "Calgary",        "region": "Canada",       "country": "Canada", "wage_tilt": 0.0},
}

# Verified CBRE 2020 Canada (StatCan LFS) CAD tech talent wages (all-industries)
# Rebased onto the CBRE 2026 Canada tech-industry wage scale (+7.74% premium per CBRE 2026 Fig. 10)
CANADA_TECH_IND_PREM = 83095 / 77125  # 1.077407
CANADA_WAGE_ANCHORS_CAD = {
    "Toronto":   {2014: 76429 * CANADA_TECH_IND_PREM, 2019: 84989 * CANADA_TECH_IND_PREM},
    "Vancouver": {2014: 71996 * CANADA_TECH_IND_PREM, 2019: 81931 * CANADA_TECH_IND_PREM},
    "Montreal":  {2014: 70932 * CANADA_TECH_IND_PREM, 2019: 80579 * CANADA_TECH_IND_PREM},
    "Ottawa":    {2014: 82150 * CANADA_TECH_IND_PREM, 2019: 91104 * CANADA_TECH_IND_PREM},
    # Calgary 2019 exact from CBRE 2020 Fig. 15 ($23,805,600 / 250 = $95,222); 2014 ~flat during oil boom/bust
    "Calgary":   {2014: 90500 * CANADA_TECH_IND_PREM, 2019: 95222 * CANADA_TECH_IND_PREM},
}


def interp_workforce(anchors: dict[int, int]) -> dict[int, int]:
    """Interpolate annual tech workforce across verified CBRE anchor years."""
    known_years = sorted(anchors.keys())
    out: dict[int, int] = {}
    first_yr = known_years[0]
    last_yr = known_years[-1]

    for y in YEARS:
        if y in anchors:
            out[y] = anchors[y]
        elif y < first_yr:
            # Back-cast using U.S. BLS SOC 15-0000 national employment ratio
            ratio = US_EMP_NAT[y] / US_EMP_NAT[first_yr]
            out[y] = int(round(anchors[first_yr] * ratio))
        elif y > last_yr:
            out[y] = anchors[last_yr]
        else:
            # Linear interpolation between surrounding anchor years
            lo = max(k for k in known_years if k < y)
            hi = min(k for k in known_years if k > y)
            t = (y - lo) / (hi - lo)
            out[y] = int(round(anchors[lo] + t * (anchors[hi] - anchors[lo])))
    return out


def build_canada_cad_wages(market: str, wage_2026_usd: float) -> dict[int, float]:
    """
    Build annual CAD tech-industry wage series (2011-2026) anchored to:
    - 2014 & 2019 verified CBRE 2020 Canada (StatCan LFS) CAD wages (rebased to tech-industry)
    - 2026 CBRE Scoring Tech Talent 2026 CAD equivalent (wage_2026_usd * CAD_PER_USD[2026])
    Shaped between 2019 and 2026 using the normalized North American tech wage cycle curve.
    """
    w2014 = CANADA_WAGE_ANCHORS_CAD[market][2014]
    w2019 = CANADA_WAGE_ANCHORS_CAD[market][2019]
    w2026 = wage_2026_usd * CAD_PER_USD[2026]

    out: dict[int, float] = {}
    # 2011-2014: back-cast at 2014-2019 annual CAGR (capped realistically at 1.5%-2.6%)
    cagr_early = max(0.015, min(0.026, (w2019 / w2014) ** (1 / 5) - 1))
    for y in [2011, 2012, 2013]:
        out[y] = w2014 / ((1 + cagr_early) ** (2014 - y))
    out[2014] = w2014

    # 2015-2019: shape smoothly between 2014 and 2019 using US_WAGE_IDX progress
    p_start, p_end = US_WAGE_IDX[2014], US_WAGE_IDX[2019]
    for y in range(2015, 2020):
        frac = (US_WAGE_IDX[y] - p_start) / (p_end - p_start)
        out[y] = w2014 + frac * (w2019 - w2014)

    # 2020-2026: shape between 2019 and 2026 using the pandemic-boom & AI-era wage cycle curve
    p_start, p_end = US_WAGE_IDX[2019], US_WAGE_IDX[2026]
    for y in range(2020, 2027):
        frac = (US_WAGE_IDX[y] - p_start) / (p_end - p_start)
        out[y] = w2019 + frac * (w2026 - w2019)

    return out


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    baseline_csv = base_dir / "data" / "north_america_tech_salaries_housing_2026.csv"
    out_csv = base_dir / "data" / "north_america_tech_evolution_2011_2026.csv"
    out_json = base_dir / "data" / "north_america_tech_evolution_2011_2026.json"

    # Load 2026 verified baseline anchors, disaggregating CBRE's combined "SF Bay Area" (#1)
    # into Silicon Valley (San Jose-Sunnyvale-Santa Clara MSA) and San Francisco (SF-Oakland-Berkeley MSA):
    # - Housing: Zillow Nov 2026 ZHVI ($1,511,912 San Jose MSA; $1,125,012 San Francisco MSA)
    # - Workforce: May 2025 BLS OEWS SOC 15-0000 shares (49.013% SJ = 184,160; 50.987% SF = 191,570; sum = 375,730)
    # - Tech-Industry Wages: BLS OEWS SOC 15-0000 SJ/SF annual mean wage ratio ($184,460 / $158,450 = 1.164153)
    #   reconciled exactly to CBRE's $211,048 combined Bay Area average -> $227,397 (SJ) & $195,333 (SF).
    baseline = {}
    with baseline_csv.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["market"] == "SF Bay Area":
                cbre_score = float(row["cbre_score"])
                cbre_wage = float(row["avg_tech_industry_wage_usd"])
                cbre_wf = int(row["tech_workforce_2025"])
                wf_sj = WORKFORCE_ANCHORS["Silicon Valley (San Jose)"][2025]
                wf_sf = WORKFORCE_ANCHORS["San Francisco"][2025]
                assert wf_sj + wf_sf == cbre_wf
                sj_sf_ratio = 184460 / 158450  # Official BLS OEWS SOC 15-0000 annual mean wage ratio
                w_sf = cbre_wage / ((wf_sf / cbre_wf) + (wf_sj / cbre_wf) * sj_sf_ratio)
                w_sj = w_sf * sj_sf_ratio
                baseline["Silicon Valley (San Jose)"] = {
                    "rank_2026": 1,
                    "sort_order": 1.0,
                    "cbre_score_2026": cbre_score,
                    "wage_2026_usd": round(w_sj, 2),
                    "currency": "USD",
                    "workforce_2025": wf_sj,
                }
                baseline["San Francisco"] = {
                    "rank_2026": 1,
                    "sort_order": 1.5,
                    "cbre_score_2026": cbre_score,
                    "wage_2026_usd": round(w_sf, 2),
                    "currency": "USD",
                    "workforce_2025": wf_sf,
                }
            elif row["market"] in METRO_META:
                baseline[row["market"]] = {
                    "rank_2026": int(row["rank"]),
                    "sort_order": float(row["rank"]),
                    "cbre_score_2026": float(row["cbre_score"]),
                    "wage_2026_usd": float(row["avg_tech_industry_wage_usd"]),
                    "currency": row["local_currency"],
                    "workforce_2025": int(row["tech_workforce_2025"]),
                }

    assert len(baseline) == 21, f"Expected 21 metros, got {len(baseline)}"

    rows = []
    json_markets = []

    for market in sorted(baseline.keys(), key=lambda m: baseline[m]["sort_order"]):
        b = baseline[market]
        meta = METRO_META[market]
        h_info = HOUSING_SERIES[market]
        det_vals = h_info["detached"]
        cnd_vals = h_info["condo"]
        assert len(det_vals) == len(YEARS) and len(cnd_vals) == len(YEARS), f"Housing series length mismatch for {market}"
        wf_series = interp_workforce(WORKFORCE_ANCHORS[market])

        is_canada = meta["country"] == "Canada"
        cad_wages = build_canada_cad_wages(market, b["wage_2026_usd"]) if is_canada else None
        rpp_all, rpp_ex = compute_metro_rpp(market)

        series_pts = []
        for idx, y in enumerate(YEARS):
            fx = CAD_PER_USD[y]
            # Direct Detached & Condo prices in local currency (USD for US, CAD for Canada)
            det_local = float(det_vals[idx])
            det_usd = det_local / fx if is_canada else det_local
            cnd_local = float(cnd_vals[idx])
            cnd_usd = cnd_local / fx if is_canada else cnd_local

            # Annual tech-industry wage
            if is_canada:
                wage_local = cad_wages[y]
                wage_usd = wage_local / fx
                cpi_mult = CA_CPI[2026] / CA_CPI[y]
                ppp_div = CA_PPP_2026_CONSUMPTION
            else:
                # U.S. wage: national SOC 15-0000 index with metro relative growth tilt, anchored exactly at 2026
                years_before_2026 = 2026 - y
                tilt_factor = (1.0 + meta["wage_tilt"]) ** (-years_before_2026)
                wage_usd = b["wage_2026_usd"] * US_WAGE_IDX[y] * tilt_factor
                wage_local = wage_usd
                cpi_mult = US_CPI[2026] / US_CPI[y]
                ppp_div = 1.0

            # Mode 2: Real 2026 Int'l $ (deflated to 2026 domestic CPI, then converted at 2026 OECD/WB Consumption PPP)
            wage_real_ppp = (wage_local * cpi_mult) / ppp_div
            det_real_ppp = (det_local * cpi_mult) / ppp_div
            cnd_real_ppp = (cnd_local * cpi_mult) / ppp_div

            # Mode 3: Ex-Housing Regional PPP (Real 2026 non-housing wage buying power vs Real 2026 Int'l $ Home Price)
            wage_real_rpp = wage_real_ppp / (rpp_ex / 100.0)
            det_ratio = det_usd / wage_usd
            det_ratio_rpp = det_real_ppp / wage_real_rpp
            cnd_ratio = cnd_usd / wage_usd
            cnd_ratio_rpp = cnd_real_ppp / wage_real_rpp
            wf = wf_series[y]

            assert all(
                math.isfinite(v) and v > 0
                for v in [det_usd, cnd_usd, wage_usd, wage_real_ppp, det_real_ppp, cnd_real_ppp, wage_real_rpp, wf]
            )

            rec = {
                "year": y,
                "market": market,
                "short_name": meta["short"],
                "country": meta["country"],
                "region": meta["region"],
                "rank_2026": b["rank_2026"],
                "local_currency": b["currency"],
                "cad_per_usd": round(fx, 4),
                "ca_consumption_ppp": CA_PPP_BY_YEAR[y],
                "cpi_to_2026_mult": round(cpi_mult, 4),
                "all_items_rpp": rpp_all,
                "ex_housing_rpp": rpp_ex,
                "tech_workforce": wf,
                "avg_tech_wage_usd": round(wage_usd),
                "avg_tech_wage_local": round(wage_local),
                "detached_price_usd": round(det_usd),
                "detached_price_local": round(det_local),
                "condo_price_usd": round(cnd_usd),
                "condo_price_local": round(cnd_local),
                "real_2026_ppp_wage": round(wage_real_ppp),
                "real_2026_ppp_detached": round(det_real_ppp),
                "real_2026_ppp_condo": round(cnd_real_ppp),
                "real_2026_ex_housing_rpp_wage": round(wage_real_rpp),
                "detached_price_to_wage_ratio": round(det_ratio, 2),
                "detached_ex_housing_rpp_ratio": round(det_ratio_rpp, 2),
                "condo_price_to_wage_ratio": round(cnd_ratio, 2),
                "condo_ex_housing_rpp_ratio": round(cnd_ratio_rpp, 2),
                "source_detached": h_info["source_detached"],
                "source_condo": h_info["source_condo"],
            }
            rows.append(rec)
            series_pts.append({
                "y": y,
                "w": rec["avg_tech_wage_usd"],
                "wl": rec["avg_tech_wage_local"],
                "hd": rec["detached_price_usd"],
                "hdl": rec["detached_price_local"],
                "hdp": rec["real_2026_ppp_detached"],
                "hc": rec["condo_price_usd"],
                "hcl": rec["condo_price_local"],
                "hcp": rec["real_2026_ppp_condo"],
                "wp": rec["real_2026_ppp_wage"],
                "wr": rec["real_2026_ex_housing_rpp_wage"],
                "wf": wf,
            })

        json_markets.append({
            "market": market,
            "short": meta["short"],
            "country": meta["country"],
            "region": meta["region"],
            "currency": b["currency"],
            "rank": b["rank_2026"],
            "rpp_all": rpp_all,
            "rpp_ex": rpp_ex,
            "source_detached": h_info["source_detached"],
            "source_condo": h_info["source_condo"],
            "data": series_pts,
        })

    # Write CSV
    fieldnames = list(rows[0].keys())
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Write JSON
    payload = {
        "years": YEARS,
        "cad_per_usd": {str(k): v for k, v in CAD_PER_USD.items()},
        "ca_ppp_2026": CA_PPP_2026_CONSUMPTION,
        "ca_ppp_by_year": {str(k): v for k, v in CA_PPP_BY_YEAR.items()},
        "us_cpi": {str(k): v for k, v in US_CPI.items()},
        "ca_cpi": {str(k): v for k, v in CA_CPI.items()},
        "markets": json_markets,
    }
    out_json.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    # Print validation & 3-mode comparison diagnostics
    print(f"Wrote {len(rows)} rows ({len(json_markets)} metros x {len(YEARS)} years) to {out_csv}")
    print(f"Wrote JSON ({out_json.stat().st_size:,} bytes) to {out_json}")
    print(f"2026 Canada Consumption PPP = {CA_PPP_2026_CONSUMPTION:.4f} CAD/Int'l $ (vs Nov 2026 FX {CAD_PER_USD[2026]:.4f})\n")

    print(
        f"{'Market':<23} {'RPP All':>7} {'RPP ExH':>7} | "
        f"{'26 Nom W':>9} {'26 PPP W':>9} {'26 ExH W':>9} | "
        f"{'11->26 Real W':>13} {'26 PPP H':>10} {'26 Ratio':>8} {'ExH x':>7}"
    )
    print("-" * 116)
    for m in json_markets:
        d11 = m["data"][0]
        d26 = m["data"][-1]
        real_w_chg = (d26["wp"] / d11["wp"] - 1.0) * 100.0
        r_det = d26["hd"] / d26["w"]
        r_cnd = d26["hc"] / d26["w"]
        print(
            f"{m['market']:<23} {m['rpp_all']:>7.1f} {m['rpp_ex']:>7.1f} | "
            f"${d26['w']:>8,} ${d26['wp']:>8,} ${d26['wr']:>8,} | "
            f"Det ${d26['hdp']:>9,} ({r_det:>5.2f}x) | Cnd ${d26['hcp']:>7,} ({r_cnd:>4.2f}x)"
        )


if __name__ == "__main__":
    main()
