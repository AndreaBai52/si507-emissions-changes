# SPEC: Unusual Changes in U.S. Facility Emissions

## 1. What the system claims to do

**Purpose.** For U.S. industrial facilities that report to the EPA, find the ones
whose greenhouse gas emissions changed the most in a given year, and show which gas
drove each change. A "change" compares a year with the facility's **recent normal**
(the mean of the previous 3 years), not just with the year before.

**Inputs.** 15 Excel files from the EPA Greenhouse Gas Reporting Program (GHGRP):
one file per year for 2010-2023, plus the multi-year summary file.

**Outputs.** A Streamlit app with three ways to explore the data:

1. **Biggest changes.** For a chosen year, method, metric (tons or percent) and
   direction, the k facilities with the largest change, with the main gas behind
   each one. This mode uses the decisions in Section 3.
2. **Facility lookup.** Search a facility by name and see its emissions by gas for
   every year, with its year-over-year and 3-year-baseline change.
3. **Sector comparison.** For a chosen year, each sector's number of facilities,
   net change in tons, median percent change, and how many rose or fell.

## 2. Data contract

**Source.** EPA GHGRP, "2023 Data Summary Spreadsheets",
<https://www.epa.gov/ghgreporting/data-sets>. Files are stored in `data/raw/`.
All values are metric tons of CO2 equivalent (CO2e), using IPCC AR4 global warming
potentials, as published by the EPA.

| File | Sheet | Fields used |
|---|---|---|
| `ghgp_data_2010.xlsx` ... `ghgp_data_2023.xlsx` | "Direct Emitters" (2010-2017) or "Direct Point Emitters" (2018-2023) | Facility Id, Total reported direct emissions, and the 11 gas columns |
| `ghgp_data_by_year_2023.xlsx` | "Direct Point Emitters" | Facility Id, Facility Name, State, Latest Reported Industry Type (sectors), and the 2011-2023 totals (cross-check only) |

**Cleaning and transformation** (`emissions/build.py`, run once):

- The header is on the 4th row of every sheet; the first 3 rows are notes.
- Column names are stripped of trailing spaces (the EPA files have them).
- Gases are grouped into four: `co2` (non-biogenic CO2), `ch4`, `n2o`, and
  `fluorinated` = HFC + PFC + SF6 + NF3 + other fully fluorinated + HFE +
  very short-lived compounds + other GHGs. Biogenic CO2 is not in the EPA total
  and is not used.
- A blank gas cell means the facility reported but not that gas: it becomes 0.
- A gas column missing from a file becomes 0 (the 2010 file has fewer columns).
- A row with any negative value is dropped. **1 row** is dropped
  (facility 1002560, 2015: -1,196 t).
- Facility name, state and sector come from the multi-year summary (the latest
  values). **41 facilities** are not in the summary; for them we use the most
  recent yearly file that lists them.
- A combined sector such as "Other,Waste" is kept as its own group. It is not
  split, so no facility is counted twice.
- Output: `data/processed/facilities.csv` (8,778 facilities) and
  `data/processed/emissions.csv` (94,377 facility-year records).

**Assumptions about format and completeness.**

- Facility Id is unique within each yearly file and stable across years.
- The four gas groups add up to the total within 1 ton. This is true for every
  row in all 14 files, and the `AnnualEmissions` class rejects any row where it is not.
- **A year a facility did not report is missing, not 0.** Facilities can stop
  reporting when they fall below the EPA threshold or close, so "no report" does
  not mean "no emissions". A missing year is never filled in.
- The yearly files and the multi-year summary agree on every total except
  **38 facility-years** (18 in 2015, 20 in 2016), probably because reports were
  revised. We use the yearly files, because only they have the gas breakdown.
- Sector is the facility's latest reported sector, used for every year.

## 3. DS&A decisions

### Decision 1 (correctness): 3-year baseline vs. year-over-year

**Chosen: 3-year baseline.** The change in year Y is the year-Y total minus the
mean of Y-3, Y-2 and Y-1. If any of those four years is missing, no change is
computed for that facility and year.

**Alternative: year-over-year (YoY).** Year Y minus year Y-1.

**Why it matters for correctness.** YoY cannot tell a new change from a return to
normal. If a facility has one unusual year, YoY flags the following year too,
because the facility's emissions went back to normal. The 3-year baseline gives the
unusual year only a third of the weight, and it uses only recent years, which still
reflect the facility's current equipment and output.

**Evidence** (`python -m emissions.evaluate`, 2013-2023). We call a flag a
*rebound* when year Y-1 was more than 10% away from year Y-2, and year Y is back
within 10% of year Y-2. That means year Y-1 was the unusual year. The table shows
how often a rebound appears in the top-50 list:

| Rank by | Year-over-year | 3-year baseline |
|---|---|---|
| Tons | 81 / 527 = 15.4% | 18 / 550 = 3.3% |
| Percent | 50 / 469 = 10.7% | 3 / 550 = 0.5% |

**A specific input where they differ:** 2021. Many coal plants dropped sharply in
2020 and recovered in 2021. With YoY, 6 of the top 10 facilities by tons in 2021
are rebounds; with the 3-year baseline, 1 of 10. For example, Comanche (470), CO:
8.23 Mt (2019), 4.45 Mt (2020), 7.96 Mt (2021). Only 22 of the YoY top 50 for 2021 are also in the baseline top 50.

**Cost.** The baseline needs 4 consecutive reported years, so it cannot be computed
before 2013, and it skips facilities with a gap. In 2020 it compares 6,086
facilities; YoY compares 6,439.

### Decision 2 (performance): heap vs. full sort for the top k

**Chosen: a min-heap of size k** (`ranking.top_k_heap`). We scan all n changes
once, and the root holds the weakest of the current top k.

**Alternative: sort all n changes and take the first k** (`ranking.top_k_sorted`).

Both return exactly the same list, in the same order. Ties go to the smaller
Facility Id. So this decision affects only speed. **Honestly, at our size the
difference is small:** for n = 8,778 both take a few milliseconds. The gap grows
with n (best of 3 runs, k = 10, `python -m emissions.evaluate`):

| n | heap | sort | sort / heap |
|---|---|---|---|
| 8,778 | 0.0017 s | 0.0038 s | 2.2x |
| 100,000 | 0.020 s | 0.072 s | 3.6x |
| 1,000,000 | 0.156 s | 1.106 s | 7.1x |

(Timings come from one run on the development machine; they vary between machines.)

### Expected time complexity

n = facilities (8,778), R = facility-year records (94,377), k = list length,
w = baseline window (3).

| Operation | Chosen | Alternative |
|---|---|---|
| Find a facility by id | O(1) (dict) | O(n) (scan a list) |
| Change for one facility-year | baseline: O(w) | YoY: O(1) |
| Changes for all facilities in a year | O(n·w) | O(n) |
| Top k changes | heap: O(n log k) | sort: O(n log n) |
| Sector summary for a year | O(n·w + n log n) worst case (medians) | same |
| Search by name | O(n·L), L = name length | same |
| Load the clean CSVs | O(R) | same |

## 4. Falsification line

If `top_k_heap` ever returns a different list of facilities, or the same facilities
in a different order, than sorting all changes and taking the first k, the system
does not meet its spec. (Checked by
`tests/test_ranking.py::test_falsification_heap_matches_exhaustive_sort`.)

## 5. What the system does not guarantee

- A large change is not proof of a real increase or reduction. It can come from a
  revised report, a change in EPA reporting rules, or a change in what the
  facility counts.
- A facility that **stops reporting** is never flagged, because its missing year
  is not treated as 0. So closures and drops below the threshold are not detected.
- The rebound check uses a fixed 10% tolerance. That number is a judgment call,
  not something taken from the EPA.
- Ranking by percent favors small facilities: a rise from 1,000 t to 5,000 t is
  +400%. Ranking by tons favors large ones. The app offers both.
- The 3-year baseline does not predict whether a change will last. In our data,
  17-28% of top-50 changes (2014-2022) move back toward the baseline the next
  year, under either method.
- Sector is the latest reported sector, not the sector in each year.
