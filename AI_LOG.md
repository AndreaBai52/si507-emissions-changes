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

-I use a 3-year rolling baseline because it reflects a facility's recent behavior. Older years may reflect equipment, ownership, or production levels that no longer apply. A shorter window also lets detection start in 2014 and excludes fewer facilities with missing years. The trade-off is that a 3-year average is more sensitive to a single unusual year than a 5-year average.
