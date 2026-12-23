# What changed in the thesis, and the panel question each change answers

Status: 23 December 2026, sampling weeks 1 to 3 of 8. All results are preliminary. The title and the objectives are unchanged.

## 1. Results checked against the raw data

| Change | Panel question it answers |
|---|---|
| Every Chapter 4 table was recomputed from `data/`. The tables match. Four numbers in the prose did not and were corrected: the turbidity share of the index (about 85% overall, 71% in week 1), the week 1 to 2 rise (about 12 to 28 NTU), the S1 to S3 gap (3.6 points) and the effect of the EC standard (less than 0.3 point). | Can you show where this number came from? |

## 2. How sure the ranking is (`analysis/robustness.py`, Figure 16, Table 15)

| Result | Panel question it answers |
|---|---|
| S2 stays last in all 5,000 bootstrap and 5,000 Monte Carlo draws. S3 is first in 66% and S1 in 34%, so the order of S1 and S3 is not settled. The draws cover meter error and weights **within the sampled weeks**; they do not cover how the river changes from week to week. In week 1 the three stations were practically equal. | Would S2 still be last if your turbidimeter is off by 8%? |
| Without week 3, the mean of S2 falls from 325.0 to 207.9. | Is your conclusion based on one day? |

Turbidity error is the ±8% stated in Chapter 3. The errors for pH (±0.02), DO (±0.2 mg/L), TDS and EC (±1%) are **assumed** typical values. Replace them with the specifications of the actual meters.

## 3. Honest tests of the stations (`analysis/stats_visit.py`, Table 21)

| Result | Panel question it answers |
|---|---|
| Readings of one visit share the same water. Tested on the nine station-visits, the WQI difference is not significant (p = 0.21 mixed model, 0.32 on visit means), against p = 0.006 on the 36 readings. Only pH may still differ (p < 0.001 and 0.045), by less than 0.1 unit, so the text calls it possible, not confirmed. | Are your readings independent? Is this pseudo-replication? |

## 4. What the machine learning can and cannot say (`analysis/ml_checks.py`, Figure 20, Table 25)

| Result | Panel question it answers |
|---|---|
| Decision Tree 0.92 against 0.34 with shuffled labels (p = 0.005). | Is 92% just luck with 36 samples? |
| Without turbidity, no better than shuffled labels (p = 0.79 and 0.56). The other probes have not been shown to replace the turbidimeter; 36 readings cannot prove that they never could. | Can cheap probes replace the turbidimeter? |
| Holding out a whole week instead of a day reverses the order: Decision Tree 0.11, Random Forest 0.69. The better model is still open. | Which model is better, and will it hold next month? |
| Limits solved from the WQI formula get 34 of 36 right with no learning. | Why use machine learning if the WQI is a formula? |

Good answer to the last one: the models were an objective of the study, and their value here is showing which parameter decides the class. They do not improve on the formula.

## 5. Figures

All 20 figures were redrawn in the style of Q1 journal figures: white ground, Arial, thin black frames, small bold panel letters, and the same colour and marker for each station everywhere. The workflow figures use the real maps and readings of the study. Files are in `figures/thesis/` at 300 dpi; the code is in `analysis/figstyle.py`, `analysis/maps.py`, `analysis/schematics.py` and `analysis/result_figures.py`.

## 6. Formulas

All equations now show in the PDF, and the mean sign (x̄) is a proper equation accent in the Word file.

## 7. Corrections from an independent read of Chapter 4

| Change | Why |
|---|---|
| Station order and time of each visit are now stated. On December 14, S1 and S3 were read at 09:00 and S2 at 10:00. | A passing pulse of muddy water could explain part of the S2 value. |
| The change of turbidity method in week 1 is stated as a limit. | Part of the week 1 to 2 rise could come from the instrument. |
| The week 3 interval is called a range, since it rests on two readings. | Two readings cannot support a 95% interval. |
| Treatment advice now says that jar tests must confirm it. | The study did not test treatment. |

## Before you submit: things only you can settle

1. **AI Disclosure Statement (USM-EDR-F25).** It is still blank. This revision used Claude for code, interpretation, wording and graphics, so those boxes apply. The form also asks for each AI-made figure to be listed, with a caption that says "Generated using ___, [date]". Draft entries:

   | Figure number or location | Prompt used | Caption |
   |---|---|---|
   | Figures 1 to 20 (drawn by Python code that Claude wrote, from the study data and maps) | "Can you improve my research... like the figures how my study works" and "take a look to the figures of q1 journal just like that" | [existing caption]. Generated using Claude, December 23, 2026 |

   Ask your adviser whether code-drawn charts and maps need the caption line.
2. **Be ready to explain sections 2 to 4 without notes.** The AI Checklist asks whether you can explain how the data were analyzed.
3. **References to fix.** Ahmed et al. (2021) and Shams et al. (2023) still say "[Complete the author list…]". Dagli (2022) is about agrifood systems but is cited for lake eutrophication.
4. **Tense.** Chapter 3 still says "will be" in about 160 places. The USM template wants past tense in the manuscript. Change it when sampling ends, since weeks 4 to 8 are still ahead.
5. **Week 3.** The text says three readings per station (December 15 to 16) were still to be taken. Update it if they were.
6. **Instruments.** Fill in which turbidity meter was used in week 1, and the models of the other meters.
