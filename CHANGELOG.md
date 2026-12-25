# Changelog

## 2026-12-25

- The field pumpkin read day by day (`analysis/new_venue_by_date.py`,
  imports the September script and reproduces its 196 of 335 and 0 of 62
  exactly; `results/new_venue_by_date.json`;
  `tests/test_new_venue_by_date.py`). The 58.5% is an average over a
  season: the glasshouse library finds 51 of 176 field leaves in the first
  fortnight of the record (29.0%; 6 of 71 on the first two days, most called
  poplar) and 145 of 159 from day 19 on (91.2%). Not for want of young
  leaves in the library (growth stages 22–61 against the field's 26–60):
  the field leaf has NDVI 0.68–0.83 against the glasshouse pumpkin's 0.88
  on every day, and its red edge moves from 714–718 nm in the first
  fortnight to 706–710 nm from day 21, where the glasshouse pumpkin sits.
  Drought (53.1% vs 63.6%) and plot (33–83%) move it far less than the day;
  plot bootstrap of the overall rate [52.6%, 64.6%].
- What a field calibration buys and costs. One measurement day's leaves
  added to the pumpkin class: a day −2 calibration brings 98% of the leaves
  from day 19 on, a day 32 calibration 34% of the first fortnight's — early
  carries forward, late does not carry back. By plots (100 random draws per
  k): one plot 77% (71–82%) of the held-out plots, two 88%, four 97%, every
  other plot 331 of 335. Cost on the glasshouse seven-way call: 168 → 194
  errors, poplar called pumpkin 41 → 50.
- The canopy needs a class of its own. All 335 field leaves in the pumpkin
  class leave the canopy at 0 of 62; the other plots' canopy spectra in the
  pumpkin class bring 45 of 62 (42 with the leaves added too); as an eighth
  class they bring 62 of 62 at 155 glasshouse errors. One canopy day is odd:
  day 21 calibrates the other days to 88%, days 19 / 25 / 35 calibrate to
  22–28% and reach 5% of day 21.
- README: new section "The field pumpkin, day by day, and what a
  calibration costs"; the September "four pumpkin leaves in ten" and "the
  canopy needs its own calibration" qualified in place.

## 2026-11-04

- The detector table's 1% false-alarm point read as a whole curve
  (`analysis/operating_points.py`, imports the September script; its linear
  rows reproduce `species_separation_vnir.json` to every digit). Millet goes
  53.1% → 82.3% → 97.9% at 1 / 2 / 5% false alarms and 13.5% at 0.1%; 90%
  detection costs 3.0% false alarms on millet and 0.6% or less on the four
  easy species; 99% costs 18.7% on pumpkin. A plant-level bootstrap (2 000
  resamples of the 128 plants) puts millet's 53.1% at [32.4%, 90.7%] and
  sorghum's 74.8% at [44.1%, 90.4%] — the two grass rows are one draw from
  16 plants each.
- The September threshold was placed on the same held-out leaves it was
  scored on. Placed on the training plants (inner out-of-fold posteriors) it
  delivers 0.5–1.3% false alarms and moves detection by at most 4.2 points
  (millet 57.3%); the in-sample threshold did not flatter the table.
- Two untuned non-linear models on the same plant-grouped folds, 400–1000 nm:
  a random forest makes 136 errors against the linear discriminant's 168
  (poplar → pumpkin 41 → 15; millet at 1% false alarms 53.1% → 78.1%, poplar
  93.7% → 86.9%) and leaves 42 of the 55 grass confusions; an RBF SVM makes
  276 and is behind the linear model on every species. The linear model in
  400–2400 nm leaves 23 — the gap between the windows is not a linear-model
  artefact. Two sentences of the September section qualified in place.
  `results/operating_points.json`, `tests/test_operating_points.py` (7
  tests, no dataset needed).

## 2026-10-19

- LICENSE now holds the standard CC BY 4.0 legal text, so GitHub recognises the licence (it showed "Other" before). The terms are unchanged; the note on what each licence covers moved to `NOTICE.md`.

## 2026-09-30

- First content beyond the description: a check on open leaf spectra of how far
  the 400–1000 nm window separates crop species (`analysis/species_separation_vnir.py`,
  numpy + scikit-learn; seven crops, 2 009 glasshouse leaves, EcoSIS data of
  Burnett et al. 2020, not redistributed). With test plants unseen the
  seven-way call is 91.6% right in 400–1000 nm against 98.9% in 400–2400 nm,
  168 errors against 23. At a 1% false-alarm rate detection runs from 99.4%
  (pepper) down to 53.1% (millet, whose AUC is still 0.987). In a linearly
  mixed pixel 90% detection takes a median target fraction of 0.40; at a tenth
  of the pixel no species pair reaches 90%, and three closely related pairs
  never reach it at all. A glasshouse leaf library calls field-grown pumpkin
  leaves correctly 58.5% of the time and above-canopy spectra 0 times in 62.
- New README section with a "what this does not show" list (none of the seven
  species is a target of the field work; linear mixing is the kindest model;
  no atmosphere, no flight), `results/species_separation_vnir.json`,
  `tests/test_readme_numbers.py` (5 tests, no dataset needed).
