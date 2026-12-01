"""Detect unusual changes in U.S. facility-level greenhouse gas emissions.

Data: EPA Greenhouse Gas Reporting Program (GHGRP), 2010-2023.

Modules:
    facility -- AnnualEmissions and Facility: one facility and its yearly totals
    build    -- read the 15 raw EPA Excel files and write two clean CSV files
    dataset  -- EmissionsDataset: load the clean CSVs and answer queries
    changes  -- EmissionChange plus year-over-year and 3-year-baseline detection
    ranking  -- find the k largest changes with a heap (and a sorting baseline)
"""
