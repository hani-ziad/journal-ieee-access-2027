"""Spillover measured in story points (PLAN.md section 23b, fixed 4 Dec 2026 before any result).

For nonempty sprints where at least 80% of committed issues carry story points at the sprint start, the points carry
ratio is unfinished committed points over committed points. Serious spillover in points uses the same 0.30 threshold.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.points_label

Writes results/tawos_all_clean/points_label.json and points_label_diff.csv.
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import cohen_kappa_score

import jr
from jr.run import PLAN_SETS
from jr.timevalid import known, report, roll
from phase2.data import population

MIN_SHARE, THR = 0.80, 0.30
SETS = {k: PLAN_SETS[k] for k in ("scope", "strict", "strict+new")}
DIFFS = [("strict+new", "strict"), ("strict", "scope")]


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    i = pd.read_csv(jr.DATA / "issue_frame.csv")
    i["has"] = i.sp.notna() & (i.unest == 0)
    i["sp0"] = i.sp.where(i.has, 0.0)
    g = i.assign(left=i.sp0 * (1 - i.done)).groupby("sprint_id").agg(share=("has", "mean"), pts=("sp0", "sum"), left=("left", "sum"))
    g["points_carry"] = g.left / g.pts
    ne = population(f, "nonempty").join(g, on="sprint_id")
    ok = ne[(ne.share >= MIN_SHARE) & (ne.pts > 0)].copy()
    ok["label_points"] = (ok.points_carry >= THR).astype(int)
    ok["label_count"] = ok.label_serious_spillover.astype(int)
    rho = spearmanr(ok.carry_ratio, ok.points_carry).statistic
    out = dict(nonempty=len(ne), qualify=len(ok), projects=int(ok.project.nunique()), spearman=float(rho),
               kappa=float(cohen_kappa_score(ok.label_count, ok.label_points)),
               agree=float((ok.label_count == ok.label_points).mean()),
               positive_count=float(ok.label_count.mean()), positive_points=float(ok.label_points.mean()))
    A, D = [], []
    for name, y in (("serious_spillover_points", "label_points"), ("serious_spillover_count_same_sprints", "label_count")):
        te, n_all, pap, tv = roll(ok, y, SETS, "split_nonempty")
        report("planning", name, np.nan, te, n_all, pap, tv, y, SETS, DIFFS, A, D)
        out[name + "_test"] = len(te)
    d = pd.DataFrame(D); a = pd.DataFrame(A)
    d.to_csv(jr.RESULTS / "points_label_diff.csv", index=False); a.to_csv(jr.RESULTS / "points_label_auc.csv", index=False)
    (jr.RESULTS / "points_label.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    print(a[["outcome", "protocol", "features", "pooled", "within"]].round(3).to_string(index=False))
    print(d[["outcome", "protocol", "comparison", "pooled_delta", "p_low", "p_high", "within_delta", "w_low", "w_high", "projects"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
