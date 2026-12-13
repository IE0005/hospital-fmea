# Process FMEA: Inpatient Admission-to-Discharge

A process Failure Mode and Effects Analysis (FMEA) of the inpatient journey (admission → assessment → treatment → discharge), focused on failures that cause prolonged hospital stays. Unlike a typical FMEA scored only by team opinion, **Severity and Occurrence here are calculated from 100,000 admissions** using written rating tables. Only Detection is a judgment rating, and the reasoning for each one is documented.

**Data:** [Microsoft Hospital Length of Stay dataset](https://github.com/microsoft/r-server-hospital-length-of-stay) with 100,000 inpatient admissions across 5 facilities, 2012. *This is synthetic data modeled on real hospital inpatient records.*
**Tools:** Python (pandas, NumPy, Matplotlib).

```bash
pip install pandas numpy matplotlib
python analysis.py
```

## Rating tables
| Rating | Severity: extra LOS days vs. other patients | Occurrence: share of admissions |
|---|---|---|
| 2 | < 0.5 | < 1% |
| 4 | 0.5–1.0 | 1–3% |
| 5 | 1.0–1.5 | 3–7% |
| 6 | 1.5–2.0 | 7–12% |
| 7 | 2.0–3.0 | 12–20% |
| 8 | 3.0–4.0 | > 20% |
| 9 | > 4.0 | – |

**Detection** (1 = almost certain to catch, 10 = no control): rated from the current control. For example, "the information is in the EHR but no alert fires" = 4–7, and "no risk score exists" = 8.

## FMEA results
| # | Process step | Failure mode | Extra LOS (days) | Occurrence | S | O | D | **RPN** | RPN after action |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Admission | Frequent-readmission patient not identified | 3.90 | 20.0% | 8 | 7 | 7 | **392** | 168 |
| 2 | Admission | Multi-morbidity patient not identified | 2.95 | 3.1% | 7 | 5 | 8 | **280** | 105 |
| 3 | Assessment | Malnutrition not screened / treated | 1.90 | 5.0% | 6 | 5 | 7 | 210 | 90 |
| 4 | Discharge | Psychiatric needs delay discharge | 2.09 | 4.9% | 7 | 5 | 6 | 210 | 105 |
| 5 | Treatment | Blood disorder complication | 1.89 | 8.0% | 6 | 6 | 5 | 180 | 108 |
| 6 | Treatment | Pneumonia recovery delayed | 1.64 | 3.9% | 6 | 5 | 6 | 180 | 90 |
| 7 | Assessment | Renal disease needs not coordinated | 2.14 | 3.6% | 7 | 5 | 5 | 175 | 105 |
| 8 | Discharge | Substance dependence delays discharge | 1.43 | 6.3% | 5 | 5 | 6 | 150 | 75 |
| 9 | Treatment | Low hematocrit (anemia) not managed | 1.56 | 9.8% | 6 | 6 | 4 | 144 | 72 |
| 10 | Treatment | Abnormal BUN not acted on | 1.62 | 9.3% | 6 | 6 | 4 | 144 | 72 |

The full table, with effects, causes, current controls, detection rationale and recommended actions, is in `outputs/fmea.csv`.

![rpn](figures/01_rpn.png)
![matrix](figures/02_risk_matrix.png)

## Recommended actions (top 4)
1. **EHR alert for ≥ 3 prior readmissions** plus a case-manager consult within 24 hours (RPN 392 → 168).
2. **Automatic comorbidity count** in the admission screen (280 → 105).
3. **Standard nutrition screening** at admission with automatic dietitian referral (210 → 90).
4. **Start behavioral-health placement search at admission**, not after medical clearance (210 → 105).

Taken together, the recommended actions cut the **total RPN from 2,065 to 990 (−52%)**. They do this mainly by improving *detection*, which is the lever a process improvement team controls. Four failure modes have Severity ≥ 7 and should be prioritized regardless of RPN.

*"RPN after action" is a projected re-score assuming the control is put in place; it is not a measured result.*

## Related projects
The top failure mode matches the main finding of the companion DMAIC project: patients with 3+ prior readmissions are 20% of admissions but use 77% of excess bed-days.
