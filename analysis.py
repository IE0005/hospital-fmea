"""
Process FMEA: Inpatient Admission-to-Discharge (risk of prolonged stay)
Severity and Occurrence are scored from 100,000 admissions using explicit rating tables;
Detection is an engineering-judgment rating of the current control (documented per row).
Run: python analysis.py
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common_data import load, RISK

ROOT = Path(__file__).parent; FIG, OUT = ROOT / "figures", ROOT / "outputs"
FIG.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})
R = {}
d = load(); d = d[d.vdate < "2013-01-01"].copy()
d["nrisk"] = d[RISK].sum(axis=1)

# Rating tables (documented so anyone can re-score)
S_BINS = [(-np.inf, .5, 2), (.5, 1, 4), (1, 1.5, 5), (1.5, 2, 6), (2, 3, 7), (3, 4, 8), (4, np.inf, 9)]   # extra LOS days
O_BINS = [(0, .01, 2), (.01, .03, 4), (.03, .07, 5), (.07, .12, 6), (.12, .20, 7), (.20, 1.01, 8)]         # share of admissions
def rate(x, bins): return next(r for lo, hi, r in bins if lo <= x < hi)

bun90, hct10 = d.bloodureanitro.quantile(.9), d.hematocrit.quantile(.1)
# step, failure mode, condition in data, effect, cause, current control, D (1-10), D rationale, recommended action, D after action
FM = [
 ("1. Admission", "Frequent-readmission patient not identified", d.readmits >= 3, "Late discharge planning, prolonged stay",
  "No readmission-history alert at admission", "Clinician reviews chart manually", 7, "History is in the EHR but not surfaced",
  "EHR flag for >= 3 prior readmissions; case-manager consult within 24 h", 3),
 ("1. Admission", "Multi-morbidity patient not identified", d.nrisk >= 4, "Uncoordinated care across specialties",
  "Comorbidities documented, not aggregated into a risk score", "None", 8, "No aggregate risk score exists",
  "Automatic comorbidity count in admission screen", 3),
 ("2. Assessment", "Malnutrition not screened / treated", d.malnutrition == 1, "Slower recovery, longer stay",
  "Nutrition screening not standardized", "Ad-hoc dietitian referral", 7, "Depends on individual clinician",
  "Standard nutrition screen at admission for all patients; auto dietitian referral", 3),
 ("2. Assessment", "Renal disease needs not coordinated", d.dialysisrenalendstage == 1, "Dialysis scheduling delays",
  "Dialysis slots booked reactively", "Nephrology consult on request", 5, "Usually known, but scheduling is manual",
  "Reserve dialysis slots at admission for ESRD patients", 3),
 ("3. Treatment", "Abnormal BUN not acted on", d.bloodureanitro > bun90, "Delayed treatment of renal/hydration issue",
  "No critical-value escalation for BUN", "Lab result in EHR", 4, "Visible, but no alert", "Lab alert + standard order set", 2),
 ("3. Treatment", "Low hematocrit (anemia) not managed", d.hematocrit < hct10, "Weakness, delayed mobilization",
  "No anemia protocol", "Lab result in EHR", 4, "Visible, but no alert", "Anemia management protocol", 2),
 ("3. Treatment", "Blood disorder complication", d.hemo == 1, "Extra monitoring days", "Specialist availability",
  "Hematology consult on request", 5, "Consult timing varies", "Hematology consult standard work (< 24 h)", 3),
 ("3. Treatment", "Pneumonia recovery delayed", d.pneum == 1, "Extended IV therapy", "IV-to-oral switch not timely",
  "Physician judgment", 6, "No standard switch criteria", "IV-to-oral antibiotic switch protocol", 3),
 ("4. Discharge", "Psychiatric needs delay discharge", d.psychother == 1, "Awaiting behavioral-health placement",
  "Placement search starts late", "Social work referral", 6, "Referral usually after medical clearance",
  "Start placement search at admission", 3),
 ("4. Discharge", "Substance dependence delays discharge", d.substancedependence == 1, "Withdrawal management, placement",
  "No early addiction consult", "Consult on request", 6, "Inconsistent", "Addiction-medicine consult standard work", 3),
]
rows = []
for step, fm, mask, eff, cause, ctrl, D, drat, act, D2 in FM:
    uplift = d.loc[mask, "lengthofstay"].mean() - d.loc[~mask, "lengthofstay"].mean()
    occ = mask.mean()
    S, O = rate(uplift, S_BINS), rate(occ, O_BINS)
    rows.append(dict(process_step=step, failure_mode=fm, effect=eff, cause=cause, current_control=ctrl,
                     extra_los_days=round(uplift, 2), occurrence_pct=round(occ * 100, 1),
                     prolonged_rate_pct=round((d.loc[mask, "lengthofstay"] > 7).mean() * 100, 1),
                     excess_bed_days_per_yr=int((d.loc[mask, "lengthofstay"] - d.loc[~mask, "lengthofstay"].mean()).clip(lower=0).sum()),
                     S=S, O=O, D=D, RPN=S * O * D, detection_rationale=drat, recommended_action=act,
                     D_after=D2, RPN_after=S * O * D2))
fm = pd.DataFrame(rows).sort_values("RPN", ascending=False).reset_index(drop=True)
fm.to_csv(OUT / "fmea.csv", index=False)
R["fmea"] = fm[["failure_mode", "extra_los_days", "occurrence_pct", "S", "O", "D", "RPN", "RPN_after"]].to_dict(orient="records")
R["total_rpn_before"], R["total_rpn_after"] = int(fm.RPN.sum()), int(fm.RPN_after.sum())
R["action_priority_S_ge_7"] = fm.loc[fm.S >= 7, "failure_mode"].tolist()

# RPN before/after
fig, ax = plt.subplots(figsize=(8, 4.2)); y = np.arange(len(fm))[::-1]
ax.barh(y + .2, fm.RPN, .4, color="#c0392b", label="RPN current"); ax.barh(y - .2, fm.RPN_after, .4, color="#27ae60", label="RPN after actions")
ax.set_yticks(y, fm.failure_mode); ax.set_xlabel("Risk Priority Number (S x O x D)"); ax.legend(fontsize=7)
ax.set_title("FMEA: risk priority before and after recommended actions"); ax.grid(axis="x", alpha=.3)
fig.tight_layout(); fig.savefig(FIG / "01_rpn.png"); plt.close()

# Severity x Occurrence risk matrix (numbered markers; key on the right)
fig, ax = plt.subplots(figsize=(9, 4.4), gridspec_kw={"right": .55})
grid = np.add.outer(np.arange(1, 11), np.arange(1, 11))
ax.imshow(grid, origin="lower", cmap="RdYlGn_r", alpha=.35, extent=[.5, 10.5, .5, 10.5])
for (o, sv), grp in fm.groupby(["O", "S"]):
    ax.scatter(o, sv, s=260, color="#1f5fa8", edgecolor="k", zorder=5)
    ax.annotate(",".join(str(i + 1) for i in grp.index), (o, sv), color="white", fontsize=7, ha="center", va="center", zorder=6)
ax.set(xlim=(.5, 10.5), ylim=(.5, 10.5), xlabel="Occurrence (from data)", ylabel="Severity (from data)",
       title="Severity x Occurrence risk matrix")
key = "\n".join(f"{i + 1}. {r.failure_mode} (RPN {r.RPN})" for i, r in fm.iterrows())
fig.text(.58, .5, key, fontsize=7.5, va="center")
fig.savefig(FIG / "02_risk_matrix.png"); plt.close()

conv = lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)
(OUT / "results.json").write_text(json.dumps(R, indent=2, default=conv))
print(fm[["process_step", "failure_mode", "extra_los_days", "occurrence_pct", "prolonged_rate_pct", "S", "O", "D", "RPN", "RPN_after"]].to_string())
print(R["total_rpn_before"], R["total_rpn_after"], R["action_priority_S_ge_7"])
