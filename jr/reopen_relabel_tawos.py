"""Re-score the planned H1 comparison on TAWOS with labels from the replayed resolution history
(added 29 Nov 2026, AFTER the full run; robustness check for the reopened-issue audit).

jr/reopen_audit_tawos.py rebuilds the spillover and serious-spillover labels of the 2,409 nonempty TAWOS
sprints from the replayed resolution state at the planned end (results/tawos_all_clean/reopen_labels.csv).
This module reruns the group comparison of jr/perfeature.py (strict + the four new features minus strict;
same model, per-project time split and 2,000 project-cluster resamples seeded 42) with the paper's labels
and with the replayed ones. Features, team history included, are left as they were.

    python -m jr.reopen_relabel_tawos      (after python -m jr.reopen_audit_tawos; about 1 minute)

Writes results/tawos_all_clean/reopen_relabel.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
# copied from jr/perfeature.py, which runs at import
STRICT = ["committed_issue_count", "committed_story_points", "sprint_length_days", "n_concurrent_sprints",
          "hist_avg_completion_ratio_3", "hist_last_carryover", "hist_avg_delivered_sp_3", "hist_n_available",
          "hist_avg_completed_issues_3", "hist_avg_committed_issues_3", "scope_to_capacity", "hist_avg_late_days_3",
          "hist_late_rate_3"]
NEW = ["carried_in_share", "log_median_issue_age", "unestimated_share", "reestimated_share"]
NB = 2000


def model(num):
    prep = ColumnTransformer([("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), ["project"])])
    return Pipeline([("prep", prep), ("model", HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=42))])


def score(tr, te, y, num):
    m = model(num); m.fit(tr[num + ["project"]], tr[y].astype(int))
    return pd.Series(m.predict_proba(te[num + ["project"]])[:, 1], index=te.index)


def cdiff(te, y, a, b, rng):
    ps = te["project"].unique(); by = {p: te.index[te["project"] == p] for p in ps}; v = []
    for _ in range(NB):
        idx = np.concatenate([by[p] for p in rng.choice(ps, len(ps), replace=True)]); yy = te.loc[idx, y]
        if yy.nunique() < 2: continue
        v.append(roc_auc_score(yy, a.loc[idx]) - roc_auc_score(yy, b.loc[idx]))
    return roc_auc_score(te[y], a) - roc_auc_score(te[y], b), np.percentile(v, 2.5), np.percentile(v, 97.5)


def main():
    f = pd.read_csv(ROOT / "data" / "tawos_all_clean" / "planning_frame.csv")
    d = f[f["nonempty"] == True].merge(pd.read_csv(ROOT / "results" / "tawos_all_clean" / "reopen_labels.csv"), on="sprint_id")
    tr, te = d[d["split_nonempty"] == "train"], d[d["split_nonempty"] == "test"]
    rows = []
    for out, y in (("spillover", "label_spillover"), ("serious_spillover", "label_serious_spillover")):
        for lab, col in (("paper", y), ("replayed", y + "_h")):
            dd = cdiff(te, col, score(tr, te, col, STRICT + NEW), score(tr, te, col, STRICT), np.random.default_rng(42))
            rows.append(dict(outcome=out, labels=lab, test_rate=te[col].mean(), delta=dd[0], lo=dd[1], hi=dd[2]))
            print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "results" / "tawos_all_clean" / "reopen_relabel.csv", index=False)


if __name__ == "__main__":
    main()
