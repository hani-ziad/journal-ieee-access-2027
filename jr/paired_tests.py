"""Paired tests across projects for the four new features (PLAN.md section 20; added 3 Dec 2026, AFTER the results).

Asked for by the supervisor as a classical null-hypothesis check next to the planned project-level bootstrap.
For every project with both classes among its test sprints, the AUC of strict and of strict plus the new
feature(s) is computed on that project's test sprints only. The per-project differences are then tested
against zero with a two-sided paired t-test and a Wilcoxon signed-rank test (zeros dropped). Every project
counts once, whatever its size. Holm adjustment over the six group tests (three outcomes, two sources).

Same model, features and per-project time split as jr/perfeature.py (gradient boosting, depth 3, learning
rate 0.05, 200 iterations, seed 42, project one-hot). The four single-feature rows are exploratory.

    python -m jr.paired_tests        (reads data/tawos_all_clean and data/redhat_clean; a few minutes)

Writes results/paired_tests/per_project_auc.csv and tests.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = str(Path(__file__).resolve().parents[1] / "data") + "/"
# feature lists, outcomes and model copied from jr/perfeature.py (that module runs on import, so it is not imported)
STRICT = ["committed_issue_count", "committed_story_points", "sprint_length_days", "n_concurrent_sprints",
          "hist_avg_completion_ratio_3", "hist_last_carryover", "hist_avg_delivered_sp_3", "hist_n_available",
          "hist_avg_completed_issues_3", "hist_avg_committed_issues_3", "scope_to_capacity", "hist_avg_late_days_3",
          "hist_late_rate_3"]
NEW = ["carried_in_share", "log_median_issue_age", "unestimated_share", "reestimated_share"]
OUT = {"spillover": ("nonempty", "label_spillover"), "serious_spillover": ("nonempty", "label_serious_spillover"),
       "late_closure": ("full", "label_delay")}


def score(tr, te, y, num):
    prep = ColumnTransformer([("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), ["project"])])
    m = Pipeline([("prep", prep), ("model", HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=42))])
    m.fit(tr[num + ["project"]], tr[y].astype(int))
    return pd.Series(m.predict_proba(te[num + ["project"]])[:, 1], index=te.index)

OUTDIR = Path(__file__).resolve().parents[1] / "results" / "paired_tests"


def holm(p):
    p = np.asarray(p, float); order = np.argsort(p); adj = np.empty(len(p)); run = 0.0
    for i, j in enumerate(order):
        run = max(run, (len(p) - i) * p[j]); adj[j] = min(1.0, run)
    return adj


def main():
    pp = []
    for src, folder in (("TAWOS", "tawos_all_clean"), ("Red Hat", "redhat_clean")):
        f = pd.read_csv(ROOT + folder + "/planning_frame.csv")
        for out, (pop, y) in OUT.items():
            d = f[f["nonempty"] == True] if pop == "nonempty" else f  # noqa: E712
            d = d[d[y].notna()].copy(); col = "split_" + pop
            tr, te = d[d[col] == "train"], d[d[col] == "test"]
            S = {"strict": score(tr, te, y, STRICT), "all four": score(tr, te, y, STRICT + NEW)}
            for ft in NEW:
                S[ft] = score(tr, te, y, STRICT + [ft])
            for p, g in te.groupby("project"):
                yy = g[y].astype(int); npos, nneg = int(yy.sum()), int((1 - yy).sum())
                if npos and nneg:
                    r = dict(source=src, outcome=out, project=p, test_sprints=len(g), positives=npos, negatives=nneg)
                    r.update({"auc_" + k: roc_auc_score(yy, s.loc[g.index]) for k, s in S.items()})
                    pp.append(r)
            print(src, out, len(te), flush=True)
    pp = pd.DataFrame(pp)
    rows = []
    for (src, out), g in pp.groupby(["source", "outcome"], sort=False):
        for k in ["all four"] + NEW:
            a, b = g["auc_" + k].to_numpy(), g["auc_strict"].to_numpy()
            d = np.round(a - b, 9); n = len(d); t = stats.ttest_1samp(d, 0.0)
            lo, hi = stats.t.interval(0.95, n - 1, loc=d.mean(), scale=d.std(ddof=1) / np.sqrt(n))
            rows.append(dict(source=src, outcome=out, features=k, projects=n, mean_strict=b.mean(), mean_with=a.mean(),
                             mean_diff=d.mean(), ci_low=lo, ci_high=hi, t=t.statistic, df=n - 1, p_t=t.pvalue,
                             p_wilcoxon=stats.wilcoxon(d, zero_method="wilcox").pvalue, cohen_dz=d.mean() / d.std(ddof=1),
                             improved=int((d > 0).sum()), worse=int((d < 0).sum()), shapiro_p=stats.shapiro(d).pvalue))
    R = pd.DataFrame(rows); grp = R.features == "all four"
    R.loc[grp, "p_t_holm"] = holm(R.loc[grp, "p_t"]); R.loc[grp, "p_wilcoxon_holm"] = holm(R.loc[grp, "p_wilcoxon"])
    OUTDIR.mkdir(parents=True, exist_ok=True)
    pp.to_csv(OUTDIR / "per_project_auc.csv", index=False); R.to_csv(OUTDIR / "tests.csv", index=False)
    print(R[grp][["source", "outcome", "projects", "mean_diff", "p_t", "p_wilcoxon", "improved", "worse", "p_t_holm", "p_wilcoxon_holm"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
