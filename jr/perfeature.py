"""Which of the four new features carries the gain (added 17 Nov 2026, AFTER the full run; exploratory).

The planned H1 comparison adds the four new planning-time features as a group (strict+new minus strict).
This module adds each feature alone to strict ("strict + this one - strict") and removes each one from
strict+new ("all four - all but this one"), for spillover, serious spillover and late closure in both
sources, and records the direction of each feature (label rate above vs at or below the project median,
and the mean within-project Spearman correlation).

Same model, split and bootstrap as jr/run.py: gradient boosting (HistGradientBoosting, depth 3, learning
rate 0.05, 200 iterations, seed 42), strict features plus the project one-hot, per-project time split,
2,000 project-cluster resamples (one generator seeded 42 per comparison). The group comparison reproduces
the paper exactly (+0.0373 TAWOS spillover, +0.0700 Red Hat serious spillover); its interval differs from
the paper's in the third decimal because the resamples differ, so the paper quotes the planned interval.

    python -m jr.perfeature        (reads data/tawos_all_clean and data/redhat_clean; about 5 minutes)

Writes results/perfeature/perfeature.csv. The numbers are typed into the paper (tab:perfeature) and
checked by jr/paper_checks.py.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
ROOT = str(Path(__file__).resolve().parents[1] / 'data') + '/'
OUTDIR = Path(__file__).resolve().parents[1] / 'results' / 'perfeature'
STRICT = ["committed_issue_count","committed_story_points","sprint_length_days","n_concurrent_sprints",
          "hist_avg_completion_ratio_3","hist_last_carryover","hist_avg_delivered_sp_3","hist_n_available",
          "hist_avg_completed_issues_3","hist_avg_committed_issues_3","scope_to_capacity","hist_avg_late_days_3","hist_late_rate_3"]
NEW = ["carried_in_share","log_median_issue_age","unestimated_share","reestimated_share"]
OUT = {"spillover":("nonempty","label_spillover"),"serious_spillover":("nonempty","label_serious_spillover"),
       "late_closure":("full","label_delay")}
NB = 2000
def model(num):
    prep = ColumnTransformer([("num", Pipeline([("impute", SimpleImputer(strategy="median")),("scale", StandardScaler())]), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), ["project"])])
    return Pipeline([("prep", prep), ("model", HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=42))])
def score(tr, te, y, num):
    m = model(num); m.fit(tr[num+["project"]], tr[y].astype(int)); return pd.Series(m.predict_proba(te[num+["project"]])[:,1], index=te.index)
def cdiff(te, y, a, b, rng):
    ps = te["project"].unique(); by = {p: te.index[te["project"]==p] for p in ps}; v=[]
    for _ in range(NB):
        idx = np.concatenate([by[p] for p in rng.choice(ps, len(ps), replace=True)]); yy = te.loc[idx, y]
        if yy.nunique()<2: continue
        v.append(roc_auc_score(yy, a.loc[idx]) - roc_auc_score(yy, b.loc[idx]))
    return roc_auc_score(te[y], a)-roc_auc_score(te[y], b), np.percentile(v,2.5), np.percentile(v,97.5)
rows=[]
for src, folder in (("TAWOS","tawos_all_clean"),("Red Hat","redhat_clean")):
    f = pd.read_csv(ROOT+folder+"/planning_frame.csv")
    for out,(pop,y) in OUT.items():
        d = f[f["nonempty"]==True] if pop=="nonempty" else f
        d = d[d[y].notna()].copy(); col = "split_"+pop
        tr, te = d[d[col]=="train"], d[d[col]=="test"]
        base = score(tr, te, y, STRICT); full = score(tr, te, y, STRICT+NEW)
        rng = np.random.default_rng(42)
        dd = cdiff(te, y, full, base, rng)
        rows.append(dict(source=src, outcome=out, comparison="all four new - strict", feature="all four", delta=dd[0], lo=dd[1], hi=dd[2]))
        for ft in NEW:
            add = score(tr, te, y, STRICT+[ft]); drop = score(tr, te, y, STRICT+[x for x in NEW if x!=ft])
            a = cdiff(te, y, add, base, np.random.default_rng(42)); b = cdiff(te, y, full, drop, np.random.default_rng(42))
            rows.append(dict(source=src, outcome=out, comparison="strict + this one - strict", feature=ft, delta=a[0], lo=a[1], hi=a[2]))
            rows.append(dict(source=src, outcome=out, comparison="all four - all but this one", feature=ft, delta=b[0], lo=b[1], hi=b[2]))
        # direction: label rate in sprints above vs at/below their project's median, all sprints of the population
        for ft in NEW:
            med = d.groupby("project")[ft].transform("median")
            hi_, lo_ = d.loc[d[ft]>med, y].mean(), d.loc[d[ft]<=med, y].mean()
            within = []
            for p,g in d.groupby("project"):
                if g[y].nunique()==2 and g[ft].nunique()>1: within.append(g[[ft,y]].corr(method="spearman").iloc[0,1])
            rows.append(dict(source=src, outcome=out, comparison="direction", feature=ft, rate_above_median=hi_, rate_at_or_below=lo_,
                             mean_within_project_spearman=np.nanmean(within), n_projects=len(within)))
        print(src, out, "all four:", round(dd[0],4), flush=True)
OUTDIR.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(OUTDIR / "perfeature.csv", index=False)
print("wrote", OUTDIR / "perfeature.csv")
