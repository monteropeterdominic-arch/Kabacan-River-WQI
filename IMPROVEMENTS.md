# What changed in the thesis, and the panel question each change answers

Status: 25 December 2026, sampling weeks 1 to 4 of 8 (60 of 120 readings). All results are preliminary. The title and the objectives are unchanged.

## 1. Results checked against the raw data

| Change | Panel question it answers |
|---|---|
| Every Chapter 4 table is now built from `data/` by `analysis/thesis_tables.py`. Run on the three-week data, it gave the tables of the 23 December manuscript (1,308 of 1,309 cells; one p-value differs by 0.001). | Can you show where this number came from? |
| Nine digits that had been misread from the photographed sheets were corrected in weeks 1 to 3. The largest: DO at S3 on December 14 is 6.1 mg/L, not 4.1, so DO is above the 5 mg/L minimum in all 60 readings. | How did you check the data entry? |

## 2. How sure the ranking is (`analysis/robustness.py`, Figure 16, Table 15)

| Result | Panel question it answers |
|---|---|
| S2 stays last in all 5,000 bootstrap and 5,000 Monte Carlo draws. S3 is first in 87% and S1 in 13%, but without week 3 the two are equal (175.3 and 175.0), so their order is not settled. The draws cover meter error and weights **within the sampled weeks**; they do not cover how the river changes from week to week. In week 1 the three stations were practically equal. | Would S2 still be last if your turbidimeter is off by 8%? |
| Without week 3, the mean of S2 falls from 255.8 to 209.5. It is still the highest of the three. | Is your conclusion based on one week? |

Turbidity error is the ±8% stated in Chapter 3. The errors for pH (±0.02), DO (±0.2 mg/L), TDS and EC (±1%) are **assumed** typical values. Replace them with the specifications of the actual meters.

## 3. Honest tests of the stations (`analysis/stats_visit.py`, Table 21)

| Result | Panel question it answers |
|---|---|
| Readings of one station-week share much of the same water. Tested on the twelve station-weeks, the WQI difference is not significant (p = 0.059 mixed model, 0.136 on the means), against p < 0.001 on the 60 readings. No single parameter is confirmed either; pH, which looked possible with three weeks, no longer holds. | Are your readings independent? Is this pseudo-replication? |
| S2 had the highest WQI on eight of the nine sampling days. With the day as the block the difference is significant (p = 0.009), but days of one week are not independent, so this supports the pattern and does not prove it. | So is S2 really worse, or not? |

## 4. What the machine learning can and cannot say (`analysis/ml_review.py`, `analysis/ml_checks.py`, `analysis/weekly_analysis.py`, Table 25)

| Result | Panel question it answers |
|---|---|
| With turbidity the Decision Tree gets 60 of 60 right. The class is calculated from the same parameters, mostly from turbidity, and the tree found the two cut points of the formula (21.7 and 34.2 NTU; the formula gives about 21 and 34). It restates the index. It is not proof of a strong model. | Is 100% too good to be true? |
| Without turbidity: Decision Tree 0.38, Random Forest 0.50. Guessing gives 0.46, and always answering "Poor" gives 0.57. The other probes have not been shown to replace the turbidimeter; 60 readings cannot prove that they never could. | Can cheap probes replace the turbidimeter? |
| The split matters. For the probes alone, the Random Forest scores 0.68 when every reading is treated as independent, 0.48 when station-weeks are kept together, and 0.42 when a whole week is held out. | Did you split the data at random? |
| The two models do not differ significantly with all five parameters (60 against 57 right, p = 0.25). On a held-out week the tree gets 0.98 and the forest 0.70. | Which model is better, and will it hold next month? |
| Limits solved from the WQI formula get 58 of 60 right with no learning. | Why use machine learning if the WQI is a formula? |

Good answer to the last one: the models were an objective of the study, and their value here is showing which parameter decides the class. They add little to the formula.

**Correction.** The 23 December version said that holding out a week reverses the order of the models (tree 0.11, forest 0.69). That was misleading. With only two weeks left to tune on, all eight settings tied and the code took the first one, a tree with a single split. With four weeks this no longer happens.

## 5. Figures

All 20 figures follow the style of Q1 journal figures: white ground, Arial, thin black frames, small bold panel letters, and the same colour and marker for each station everywhere. Figures 7, 10, 11, 13 to 17 and 19 were redrawn with weeks 1 to 4; Figure 20 still shows weeks 1 to 3 while its long test is rerun. The scripts now take the weeks, dates and values from the data. Files are in `figures/thesis/` at 300 dpi; the code is in `analysis/figstyle.py`, `analysis/maps.py`, `analysis/schematics.py` and `analysis/result_figures.py`.

## 6. Formulas

All equations now show in the PDF, and the mean sign (x̄) is a proper equation accent in the Word file.

## 7. Corrections from an independent read of Chapter 4

| Change | Why |
|---|---|
| The stations were not read at the same hour, and the planned order (S1, S2, S3) was not followed in five of the ten rounds of weeks 3 and 4. The text says so. | A passing pulse of muddy water could explain part of the S2 value. |
| The change of turbidity method in week 1 is stated as a limit. | Part of the week 1 to 2 rise could come from the instrument. |
| The afternoon water temperatures (37 °C on average, against 31 °C in the morning) are described as readings of warmed water. | That is a larger daily change than expected for a river of this size, and a warmed sample also changes the DO reading. |
| Treatment advice now says that jar tests must confirm it. | The study did not test treatment. |

## Before you submit: things only you can settle

1. **AI Disclosure Statement (USM-EDR-F25).** It is still blank. This revision used Claude for code, interpretation, wording and graphics, so those boxes apply. The form also asks for each AI-made figure to be listed, with a caption that says "Generated using ___, [date]". Draft entries:

   | Figure number or location | Prompt used | Caption |
   |---|---|---|
   | Figures 1 to 20 (drawn by Python code that Claude wrote, from the study data and maps) | "Can you improve my research... like the figures how my study works" and "take a look to the figures of q1 journal just like that" | [existing caption]. Generated using Claude, December 23, 2026 |

   Ask your adviser whether code-drawn charts and maps need the caption line.
2. **Be ready to explain sections 2 to 4 without notes.** The AI Checklist asks whether you can explain how the data were analyzed.
3. **References to fix.** Ahmed et al. (2021) and Shams et al. (2023) still say "[Complete the author list…]". Dagli (2022) is about agrifood systems but is cited for lake eutrophication.
4. **Tense.** Chapter 3 still says "will be" in about 160 places. The USM template wants past tense in the manuscript. Change it when sampling ends, since weeks 5 to 8 are still ahead.
5. **Field sheets.** Seven readings of week 3 still carry a `flag` in `data/field_readings.csv`. Confirm them on the sheets or the meter photos, and keep the original sheets of every week, since a panel can ask for them. The visit times in the thesis must match them.
6. **Instruments.** Fill in which turbidity meter was used in week 1, and the models of the other meters.
