# si507-emissions-changes

Detecting unusual changes in U.S. facility-level greenhouse gas emissions
(EPA GHGRP, 2010-2023). See [SPEC.md](SPEC.md) for what the system claims and how
it is checked, and [AI_LOG.md](AI_LOG.md) for how AI tools were used.

## Requirements

Python 3.11 or newer (developed and tested with Python 3.13).

## 1. Install

```
python -m pip install -r requirements.txt
```

On Windows, if `python` is not found, use `py` instead of `python` in every command.

## 2. Get the data

The raw EPA files are already in `data/raw/`, and the clean files built from them
are already in `data/processed/`, so **no download is needed**.

To rebuild the clean files from the raw ones (takes about 30 seconds):

```
python -m emissions.build
```

To download the raw files yourself: go to <https://www.epa.gov/ghgreporting/data-sets>,
download "2023 Data Summary Spreadsheets", unzip it, and put the 15 `.xlsx` files
in `data/raw/`.

## 3. Run the tests

```
python -m pytest
```

## 4. Start the interface

```
python -m streamlit run app.py
```

A browser tab opens with three tabs: **Biggest changes**, **Facility lookup**,
and **Sector comparison**.

## Optional: reproduce the evidence in SPEC.md

```
python -m emissions.evaluate
```

## Project layout

```
app.py               Streamlit interface
emissions/
  facility.py        AnnualEmissions and Facility classes
  build.py           raw Excel files -> data/processed/*.csv
  dataset.py         EmissionsDataset: loading and queries
  changes.py         EmissionChange; year-over-year and 3-year-baseline detection
  ranking.py         top-k with a heap (and a sorting version for comparison)
  evaluate.py        rebound rates and timing used in SPEC.md
tests/               pytest suite
load_data.py         first loading script, from the project check-in
data/raw/            EPA Excel files
data/processed/      clean CSV files
```
