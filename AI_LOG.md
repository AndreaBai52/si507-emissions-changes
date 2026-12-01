## 2026-12-01 
**What I asked the model to do:**

- Compare my two pre-proposal ideas and recommend one.
- Find the official EPA GHGRP download link.
- Inspect the data file.
- Help me install pandas and set up this GitHub repository.

**What I kept:**
- I chose idea #1 (changes in industrial emissions) because i think it more useful for us to know more about carbon emmision.
- `load_data.py`, which reads the "Direct Point Emitters" sheet of
  `ghgp_data_by_year_2023.xlsx` and prints how many records it loaded.

**What I changed and why:**
- My pre-proposal said 2010–2023, but the multi-year file only covers
  2011–2023, so I changed my project range to 2011–2023.
- I renamed my folder from `data source` to `data` so the script's default
  path works.
- I use a 3-year rolling baseline because it reflects a facility's recent behavior. Older years may reflect equipment, ownership, or production levels that no longer apply. A shorter window also lets detection start in 2014 and excludes fewer facilities with missing years. The trade-off is that a 3-year average is more sensitive to a single unusual year than a 5-year average.

2026-12-01 (afternoon) 
**What I asked the model to do:**
- Check my design against the Capstone Specification rubric (Section 6.1).
- Inspect the full project: the `emissions` package, the pytest suite,
  the Streamlit app (`app.py`), `SPEC.md`, `README.md` and `requirements.txt`.

**Decisions I made:**
- 3-year baseline instead of 5 years, because recent years show how a facility operates now. Older years may reflect old equipment or production levels.
- Report both absolute and percent change; percent is undefined when the baseline is 0.
- Drop the one negative value as invalid data.
- Keep combined sectors such as "Other,Waste" as their own group.
- Skip a facility-year if any baseline year is missing (strict rule).
- Integrate the 14 yearly files to get the gas breakdown and the 2010 data,
  so my range is back to 2010–2023.

**What I kept:** The code, tests and SPEC improved by Claude. I ran pytest
(115 passed) and the Streamlit app on my own computer.

**What I changed and why:**
- In the Facility lookup tab I noticed that Scherer's flat years (2012–2014)
  were marked as "rebounds". 
  Claude changed the definition so a rebound needs the previous year to be more
  than 10% away, and added tests for it.
- The chart showed years as "2,010"; this was fixed.
