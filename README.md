# Spectral PINN — Detecting Illicit Crops from UAV Spectra

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23529573.svg)](https://doi.org/10.5281/zenodo.23529573)

## The field work behind it

This is field technology. UAV spectrometers flown over hidden cannabis and ephedra plantations in rough terrain with a United Nations agency. Published in 2025 (*UAV mounted spectrometry camera solution for detecting illicit cannabis and ephedra plantations*, Springer), patent application filed, deployed. This page explains how a spectrometer in the air picks out an illicit crop from everything growing around it.

## Problem

Narcotic crops grow inside legal fields, in places nobody can survey on foot. A 400–1000 nm spectrometer flown at 120 m separates them from the crops around them. The reflectance signature is a property of the leaf, not of the field boundary.

## Approach

Radiative transfer through the canopy. What a spectrometer measures is scattering and absorption by pigments, water and cell structure, integrated over the leaf stack and the soil behind it. Species separation then turns on two questions. Which absorption features survive that integration at flight altitude, and how far can an atmospheric correction be trusted between calibration flights?

### Related work in this line

- UAV mounted spectrometry camera solution for detecting illicit plantations — *Discover Applied Sciences*.
- Adaptive Calibration Cycle — keeping a hyperspectral system honest between laboratory calibrations.

## How far does 400–1000 nm separate species? A check on open data

*Added 30 September 2026.* The survey data behind this page is not public, so a reader could check nothing on it. This section puts numbers on the first question under "Approach" using open leaf spectra of seven ordinary crops: pumpkin, pepper, poplar, radish, sunflower, sorghum and foxtail millet (Burnett, Serbin, Davidson, Ely and Rogers, 2020, EcoSIS). That is 2 009 glasshouse leaves from 128 plants on 65 measurement dates, one spectroradiometer, 4 nm bands. None of the seven is a target of the field work. They stand in for "one species among others". `analysis/species_separation_vnir.py` computes everything below, `results/species_separation_vnir.json` holds it, and `tests/test_readme_numbers.py` pins this section to the file.

**Seven species, test plants never seen in training.** A linear discriminant on brightness-normalised spectra:

| window | bands | accuracy | errors of 2 009 | accuracy, whole dates held out |
|---|---|---|---|---|
| 400–1000 nm | 151 | 91.6% | 168 | 91.1% |
| 400–2400 nm | 501 | 98.9% | 23 | 98.6% |

Stopping at 1000 nm multiplies the errors by seven, 168 against 23. Holding out whole measurement dates changes little, so the model is not reading the day. The errors are not spread evenly. Of the 168, 55 are the two C4 grasses taken for each other (millet called sorghum 23 times in 96, sorghum called millet 32 times in 151) and 41 are poplar called pumpkin.

**As a detector at a 1% false-alarm rate.** Each species in turn against the other six, 400–1000 nm:

| target | AUC | detected at 1% false alarms | missed |
|---|---|---|---|
| pepper | 1.000 | 99.4% | 3 of 498 |
| radish | 0.999 | 96.7% | 7 of 214 |
| sunflower | 0.998 | 96.5% | 6 of 172 |
| poplar | 0.998 | 93.7% | 26 of 411 |
| pumpkin | 0.988 | 86.7% | 62 of 467 |
| sorghum | 0.991 | 74.8% | 38 of 151 |
| millet | 0.987 | 53.1% | 45 of 96 |

Every AUC is 0.987 or better. At the operating point a survey needs, the millet detector with that AUC misses 45 leaves of 96. An AUC near 1 is not a detection rate. With the range extended to 2400 nm every species is detected at 98.7% or better. *(Added 4 November 2026: the 1% column is one point on a steep curve — at 2% false alarms millet is at 82.3%, at 5% at 97.9% — and, drawn from 16 plants, it carries a plant-level interval of 32.4% to 90.7%. The whole curve is in "Operating points" below.)*

**A mixed pixel.** The field problem is a target crop planted among a host crop, so a pixel is part target. Here target and host leaf reflectance are mixed linearly by area fraction, the detector is trained on pure leaves of other plants, the threshold gives 1% false alarms on pure host, and all 42 ordered pairs of species are run, 400–1000 nm:

| target fraction of the pixel | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 1.0 |
|---|---|---|---|---|---|---|---|
| detected, median pair | 14% | 37% | 71% | 86% | 97% | 100% | 100% |
| detected, worst pair | 2% | 3% | 4% | 5% | 9% | 29% | 71% |
| detected, best pair | 52% | 94% | 100% | 100% | 100% | 100% | 100% |
| pairs at 90% or better, of 42 | 0 | 2 | 10 | 20 | 29 | 33 | 39 |

With a tenth of the pixel no pair reaches 90%. Ninety per cent detection takes a median fraction of 0.40 over the 39 pairs that get there, from 0.19 (sorghum among sunflower) to 0.87 (pumpkin among poplar). Three pairs never get there, even with a pure pixel: millet among sorghum (71%), sorghum among millet (86%) and poplar among pumpkin (89%). A close relative as the host is a different problem from an unrelated crop as the host.

**The same species somewhere else.** The glasshouse model, asked about pumpkin grown in a field:

| pumpkin spectra | called pumpkin | |
|---|---|---|
| glasshouse leaves, plants unseen | 94.6% | 442 of 467 |
| field leaves, same leaf clip | 58.5% | 196 of 335 |
| field, from above the canopy | 0.0% | 0 of 62 |

A library built on glasshouse leaves loses four pumpkin leaves in ten once the plant grows outdoors, and recognises none of the 62 spectra taken from above. Those are called pepper (31), radish (17), sunflower (13) and sorghum (1). The sentence under "Problem", that the signature is a property of the leaf, needs this qualification: a spectrometer in the air sees a canopy, and on these data a leaf library did not carry to it. The canopy needs its own calibration. *(Added 25 December 2026: the four in ten is an average over a season — the library loses nine in ten of the field leaves on the first two days of the record, seven in ten over the first fortnight and one in ten from day 19 on; one field plot's leaves added to it bring the other plots to 77%, four plots to 97%; and the canopy's calibration has to be a class of its own, not a wider pumpkin class — leaf calibration leaves the canopy at 0 of 62. See "The field pumpkin, day by day" below.)*

**What this does not show.**

- None of the seven species is cannabis or ephedra, and no survey spectrum is used. How separable the real targets are from their real hosts is not answered here.
- Linear mixing of leaf reflectance is the kindest mixing model there is. A real pixel adds soil, shadow, leaf angle and scattering between leaves, and all of them move the numbers the wrong way. The fractions in the table are the least a field pixel needs.
- One instrument on a leaf clip with its own lamp. No atmosphere, no flight. The second question under "Approach", how far an atmospheric correction can be trusted between calibration flights, is not touched.
- The species were not randomised across growing conditions. Each came from its own pots and its own schedule. Holding out dates guards against reading the day, not against reading the experiment, so the separation table is an upper bound for that reason too.
- The detector is a linear discriminant. It is a baseline, not the radiative-transfer model this page describes. *(Added 4 November 2026: a random forest on the same folds removes a fifth of its errors and none of the gap to 2400 nm — see below.)*

## Operating points, a threshold set without the test leaves, and two non-linear models

*Added 4 November 2026.* Three things the section above left open, on the same 2 009 leaves, the same quality gate and the same plant-grouped folds. `analysis/operating_points.py` computes them (it imports the script above, and its linear-discriminant rows reproduce that script's numbers to every digit), `results/operating_points.json` holds them, `tests/test_operating_points.py` pins this section to the file.

**The 1% column is one point on a steep curve.** Detection of each species against the other six, 400–1000 nm, at six false-alarm rates; the last column resamples the 128 plants 2 000 times and reads the 1% column again each time:

| target | 0.1% | 0.5% | 1% | 2% | 5% | 10% | 1% column, plants resampled |
|---|---|---|---|---|---|---|---|
| pepper | 98.8% | 99.4% | 99.4% | 99.6% | 99.8% | 99.8% | [98.7%, 100.0%] |
| radish | 93.5% | 95.8% | 96.7% | 98.6% | 99.5% | 100.0% | [93.0%, 99.6%] |
| sunflower | 62.2% | 94.2% | 96.5% | 98.8% | 100.0% | 100.0% | [92.8%, 99.5%] |
| poplar | 77.9% | 88.6% | 93.7% | 98.1% | 99.8% | 100.0% | [85.4%, 98.9%] |
| pumpkin | 69.4% | 81.2% | 86.7% | 90.8% | 94.4% | 98.1% | [80.1%, 93.3%] |
| sorghum | 43.7% | 64.9% | 74.8% | 82.1% | 97.4% | 100.0% | [44.1%, 90.4%] |
| millet | 13.5% | 39.6% | 53.1% | 82.3% | 97.9% | 100.0% | [32.4%, 90.7%] |

Doubling the false-alarm budget from 1% to 2% takes millet from 53.1% to 82.3%; at 5% every species is above 94%, at 10% above 98%. Going the other way is expensive: a survey that can afford one false alarm in a thousand pixels keeps 98.8% of pepper and 13.5% of millet, and sunflower falls from 94.2% to 62.2% between 0.5% and 0.1%. The interval column is the part the 30 September table did not say: 53.1% for millet is one draw from 16 plants, and resampling plants puts it anywhere from a third to nine in ten. Sorghum's 74.8% reads [44.1%, 90.4%] the same way. The intervals of the four easy species stay above 85%; pumpkin's, from 24 plants, is [80.1%, 93.3%].

**What a survey has to pay for a detection rate, and whether the threshold was honest.** The first three columns read the same curves the other way: the false-alarm rate at which 90%, 95% and 99% of the target leaves are caught. The last two columns repeat the 1% operating point with the threshold set on the training plants only (inner out-of-fold posteriors), so the held-out leaves are scored and never used to place it:

| target | false alarms for 90% | for 95% | for 99% | threshold from training plants: false alarms delivered | detected |
|---|---|---|---|---|---|
| pepper | 0.0% | 0.0% | 0.3% | 0.5% (7 of 1 511) | 99.4% |
| radish | 0.1% | 0.3% | 2.6% | 0.9% (16 of 1 795) | 96.3% |
| sunflower | 0.3% | 0.7% | 1.9% | 1.0% (18 of 1 837) | 96.5% |
| poplar | 0.6% | 1.2% | 2.5% | 0.9% (15 of 1 598) | 92.0% |
| pumpkin | 1.8% | 5.3% | 18.7% | 1.3% (20 of 1 542) | 86.7% |
| sorghum | 2.9% | 4.1% | 5.3% | 0.9% (17 of 1 858) | 73.5% |
| millet | 3.0% | 4.8% | 5.2% | 1.0% (19 of 1 913) | 57.3% |

Ninety per cent detection costs 3.0% false alarms on millet, 2.9% on sorghum, 1.8% on pumpkin and 0.6% or less on the other four; 99% costs 18.7% on pumpkin, 5.2–5.3% on the two grasses and 2.6% or less on the rest. The threshold in the 30 September table was placed on the same held-out leaves it was scored on. Placed on the training plants instead, it delivers 0.5–1.3% false alarms (pumpkin the highest, 20 leaves of 1 542) and moves detection by at most 4.2 points — millet 53.1% → 57.3%, poplar 93.7% → 92.0%, sorghum 74.8% → 73.5%, radish 96.7% → 96.3%, the other three unchanged. The in-sample threshold did not flatter the table. In 400–2400 nm the same honest threshold delivers 0.6–1.1% false alarms and 98.9–100% detection (millet 95 of 96).

**Two non-linear models on the same folds.** The last bullet above called the linear discriminant a baseline. A random forest (500 trees) and an RBF support-vector machine (C = 10), both untuned, on the same SNV spectra and the same five plant-grouped folds, 400–1000 nm:

| model | accuracy | errors of 2 009 | millet ↔ sorghum | poplar → pumpkin | millet at 1% | sorghum at 1% | pumpkin at 1% | poplar at 1% |
|---|---|---|---|---|---|---|---|---|
| linear discriminant | 91.6% | 168 | 55 | 41 | 53.1% | 74.8% | 86.7% | 93.7% |
| random forest | 93.2% | 136 | 42 | 15 | 78.1% | 76.2% | 82.2% | 86.9% |
| RBF SVM | 86.3% | 276 | 71 | 39 | 47.9% | 68.9% | 61.0% | 14.6% |

The forest removes 32 of the 168 errors, 26 of them poplar-called-pumpkin (41 → 15), and takes the millet detector at 1% false alarms from 53.1% to 78.1% — but it gives back detection on poplar (93.7% → 86.9%), pumpkin (86.7% → 82.2%) and radish (96.7% → 93.9%), and it leaves 42 of the 55 grass confusions in place. The support-vector machine at one untuned setting is behind the linear model on every species at 1% false alarms (poplar 14.6%) and makes 276 errors, 54 of them millet called sorghum. Against the full range the comparison that matters: the best model in 400–1000 nm leaves 136 errors where the linear one in 400–2400 nm leaves 23. The gap between the two windows is not a linear-model artefact; the information is not in the bands.

**What this does not show.**

- One setting per non-linear model. A tuned SVM would very likely do better than 86.3%, and a forest with tuned depth and features might do better than 93.2%; neither tuning was run, and either would need a nested split so that the tuning does not see the test plants.
- The plant resampling resamples the scoring, not the training: the folds and the models are those of the 30 September run, so the intervals say how much the 1% column depends on which plants are held out, not how much a retrained model would move.
- The honest threshold is honest about the glasshouse. The 1.0% it delivers on millet is on glasshouse leaves of unseen plants; what the same threshold delivers on field leaves is the subject of the pumpkin table above (58.5%), not of this one.
- False alarms here are leaves of the other six species. A survey's non-targets are soil, shadow, water and every plant not in the library, and the false-alarm rate against those is not measured by anything on this page.

## The field pumpkin, day by day, and what a calibration costs

*Added 25 December 2026.* The 30 September table said the glasshouse library calls 58.5% of the field pumpkin leaves pumpkin and none of the 62 above-canopy spectra, and closed with "the canopy needs its own calibration". Three questions on the same 335 field leaves (12 plots, 10 measurement days, from two days before to 32 days into the field drought treatment) and the same 62 canopy spectra: is 58.5% a rate; what does a calibration taken in the field buy, and cost; and the same for the canopy. `analysis/new_venue_by_date.py` computes it (it imports the September script and starts by reproducing its 196 of 335 and 0 of 62 exactly), `results/new_venue_by_date.json` holds it, `tests/test_new_venue_by_date.py` pins this section to the file. "Calibration" throughout means field spectra added to the pumpkin class of the glasshouse library and the discriminant refitted; a scored spectrum always comes from a plot, or a day, the calibration did not see.

**58.5% is an average over a season, not a rate.** Field leaves called pumpkin by the glasshouse model, by measurement day (growth stage is the data set's phenological code; NDVI and red-edge position are medians over the day's leaves):

| day into treatment | growth stage | leaves | called pumpkin | | called instead | NDVI | red edge, nm |
|---|---|---|---|---|---|---|---|
| -2 | 26 | 36 | 4 | 11% | poplar 28, radish 2, sunflower 2 | 0.68 | 714 |
| 4 | 32 | 35 | 2 | 6% | sunflower 16, radish 11, poplar 6 | 0.75 | 718 |
| 10 | 38 | 35 | 18 | 51% | radish 9, poplar 6, pepper 1, sunflower 1 | 0.77 | 718 |
| 11 | 39 | 34 | 12 | 35% | radish 13, poplar 7, sunflower 2 | 0.75 | 718 |
| 14 | 42 | 36 | 15 | 42% | poplar 16, radish 5 | 0.77 | 714 |
| 19 | 47 | 36 | 32 | 89% | poplar 3, radish 1 | 0.78 | 714 |
| 21 | 49 | 36 | 35 | 97% | poplar 1 | 0.82 | 710 |
| 25 | 53 | 33 | 29 | 88% | poplar 2, radish 2 | 0.82 | 710 |
| 28 | 56 | 33 | 31 | 94% | poplar 2 | 0.83 | 710 |
| 32 | 60 | 21 | 18 | 86% | poplar 3 | 0.79 | 706 |

The first two days lose 65 of 71 leaves (the day −2 leaves are called poplar, 28 of 36; the day 4 leaves sunflower and radish), days 10 to 14 are near a coin, and from day 19 every day is above 85%. Over the first fortnight the library finds 51 of 176 leaves (29.0%); from day 19 on, 145 of 159 (91.2%). It is not a library that has never seen a young plant: its 467 glasshouse pumpkin spectra span growth stages 22 to 61 and the field leaves 26 to 60. What the field leaf looks like is in the last two columns. The glasshouse pumpkin leaf has a median NDVI of 0.88 and its red edge at 710 nm; the field leaves sit at 0.68 to 0.83 on every day, with the red edge at 714 to 718 nm through the first fortnight and at 706 to 710 nm from day 21, where the library's own pumpkin sits. The late field leaf has moved towards the glasshouse leaf at the red edge; the young one has not. Drought (53.1% droughted, 63.6% watered) and plot (from 33% to 83%, plots of 21 to 30 leaves) move the rate far less than the day does; resampling the 12 plots puts the 58.5% at [52.6%, 64.6%], an interval that says nothing about the 6% and 97% it averages over.

**A calibration taken in the field: which day, and how many plots.** A survey would collect its calibration leaves on one day. Here the field leaves of one measurement day (all 12 plots) are added to the pumpkin class and the field leaves of every other day scored:

| calibration day | leaves added | other days up to 14, called pumpkin | other days from 19 | all other days |
|---|---|---|---|---|
| -2 | 36 | 75% | 98% | 87% |
| 4 | 35 | 82% | 95% | 89% |
| 10 | 35 | 65% | 93% | 80% |
| 11 | 34 | 71% | 94% | 83% |
| 14 | 36 | 71% | 96% | 85% |
| 19 | 36 | 60% | 95% | 74% |
| 21 | 36 | 45% | 93% | 65% |
| 25 | 33 | 43% | 94% | 65% |
| 28 | 33 | 41% | 95% | 64% |
| 32 | 21 | 34% | 94% | 60% |

The direction matters. Leaves from day −2 added to the library bring 98% of the leaves from day 19 on and 75% of the other early leaves; leaves from day 32 bring 94% of the late leaves and 34% of the leaves of the first fortnight. Every calibration from the first fortnight carries forward to 93% or better; the carry back falls from 60% for day 19 to 34% for day 32, and from day 21 on no calibration carries back above 45%. The young field leaf teaches the library the old one, not the reverse — a calibration taken late in the season is worth little for an early survey. Then by number of plots: the field leaves of k plots drawn at random (all ten days of those plots) added, the leaves of the other plots scored, 100 draws of the plots per k; the last four columns are means over the draws:

| plots in the calibration | held-out plots called pumpkin, mean (range over the draws) | day -2 | day 4 | day 14 | day 21 |
|---|---|---|---|---|---|
| 1 | 77% (71% to 82%) | 50% | 39% | 69% | 97% |
| 2 | 88% (82% to 93%) | 71% | 67% | 87% | 98% |
| 3 | 94% (90% to 98%) | 89% | 85% | 96% | 100% |
| 4 | 97% (94% to 100%) | 96% | 90% | 100% | 100% |
| 6 | 98% (95% to 100%) | 100% | 92% | 100% | 100% |
| 8 | 98% (95% to 100%) | 100% | 94% | 100% | 100% |
| 11 (every other plot) | 99% (331 of 335) | 100% | 97% | 100% | 100% |

One plot, 21 to 30 leaves across the season, takes the held-out plots from 58.5% to 77% (71% to 82% over the 100 draws); two plots 88%; four 97%; with every other plot in the library 331 of 335 and no day below 94%. The cost falls on the glasshouse: with the 335 field leaves in its pumpkin class the seven-way call on glasshouse leaves (test plants unseen) goes from 168 to 194 errors, and poplar called pumpkin from 41 to 50 — the pumpkin class widened to take the field leaf takes more poplar with it.

**The canopy needs its own class, not a wider pumpkin class.** The 62 above-canopy spectra (12 plots, 2 to 8 spectra each, five days) under five libraries; each canopy spectrum is scored by a library that saw no spectrum from its own plot:

| library | canopy spectra called pumpkin | errors on the 2 009 glasshouse leaves |
|---|---|---|
| glasshouse leaves only | 0 of 62 | 168 |
| + all 335 field leaves, in the pumpkin class | 0 of 62 | 194 |
| + the other plots' canopy spectra, in the pumpkin class | 45 of 62 | 164 |
| + the other plots' canopy spectra and all field leaves, in the pumpkin class | 42 of 62 | — |
| + the other plots' canopy spectra, as an eighth class | 62 of 62 (as that class) | 155 |

Leaf calibration does not carry up: with all 335 field leaves in the pumpkin class the canopy is still 0 of 62 (called pepper 41, radish 20, sunflower 1). The other plots' canopy spectra in the pumpkin class bring 45 of 62, and putting the field leaves in as well takes three of those back. As an eighth class of their own, the other plots' canopy spectra bring 62 of 62 — every held-out canopy spectrum is called pumpkin canopy, none a pumpkin leaf and none another species — and the glasshouse call does not pay for it (155 errors; the extra class changes the pooled covariance the discriminant shrinks towards, the seven leaf classes are untouched). What that eighth class separates is a canopy from a leaf: there is no other species' canopy in these data, so whether a pumpkin canopy is told from a sorghum canopy is not answered here. Within the canopy, one day is odd. With the other plots' canopy spectra in the pumpkin class, days 19, 25 and 35 are at 82% to 88% (and day 28's single spectrum is found) while day 21 is at 48%; a calibration taken on day 21 brings 88% of the other days' canopy spectra, one taken on day 19, 25 or 35 brings 22% to 28% — and 5% of day 21:

| calibration day | spectra added | other days | day 19 | day 21 | day 25 | day 28 | day 35 |
|---|---|---|---|---|---|---|---|
| 19 | 17 | 22% | 59% | 5% | 42% | 0% | 36% |
| 21 | 21 | 88% | 88% | 48% | 92% | 100% | 82% |
| 25 | 12 | 28% | 47% | 5% | 42% | 0% | 45% |
| 35 | 11 | 24% | 35% | 5% | 42% | 0% | 55% |

(Day 28 is one spectrum. The diagonal is the day scoring its own other plots.) Twenty-one spectra from one day span what the other 41 do not; 40 spectra from three days do not span day 21. A canopy library built from a few flights on a few days is what a survey would have, and on these data the day it was flown decides what it recognises.

**What this does not show.**

- Day and age are one variable here: the ten days are ten ages of one planting under one season's weather. "An early calibration carries forward" may be the young leaf spanning more of the spectral space, or the early days' conditions; the glasshouse library's own age range rules out only the third explanation, that the library lacked young leaves.
- Calibration means adding spectra to a class and refitting. No transfer method was run (no piecewise correction, no domain adaptation, no re-weighting), so these numbers are the floor such a method should beat, not what one would do.
- The plot draws resample which plots calibrate, with all ten days present in every draw; a calibration from one plot on one day — the cheapest a survey could do — is both tables at once and was not run.
- 62 canopy spectra from 12 plots in one field, five days, one of them odd for a reason the data set does not record (sky, sun angle, the instrument's own field of view). The eighth class is canopy against leaf, not canopy against canopy.
- As before, the non-targets are the six glasshouse species. None of this touches soil, shadow or an unknown plant.

## Where this stands

This is deployed work with a United Nations agency, and a patent has been filed. This page is the public description — the operational pipeline and the survey data are not public. The source is available under NDA where appropriate. What the repository does hold is the open-data reference calculation above (`analysis/`), its result file (`results/`) and the tests that pin this page to it (`tests/`); see `CHANGELOG.md`.

## Licence

Documentation, figures, result files and the reference calculation in `analysis/` in this repository: CC BY 4.0. Source code of the operational pipeline is held in a private repository, all rights reserved, and is available under NDA. The open spectra belong to their authors and are not redistributed here: A. C. Burnett, S. P. Serbin, K. J. Davidson, K. S. Ely, A. Rogers. 2020. *Hyperspectral leaf reflectance, biochemistry, and physiology of droughted and watered crops.* Data set, EcoSIS.
