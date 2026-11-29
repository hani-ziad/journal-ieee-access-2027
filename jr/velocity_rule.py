"""Velocity rule against the learned model (PLAN.md section 17, added 30 Nov 2026 after the main results).

The rule needs no training: committed issues divided by the team's mean completed issues over its last three
finished sprints (scope_to_capacity), and its over-commit flag (ratio > 1). Both are scored on the same test sprints
as the time-valid strict+new model, pooled and within projects, with the paper's intervals.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.velocity_rule
"""
import zlib

import numpy as np
import pandas as pd

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_SETS, cluster_diff, safe_auc
from jr.timevalid import known, roll
from jr.within import boot_diff, per_project, within
from phase2.data import population


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    rows = []
    for o in ("spillover", "serious_spillover", "late_closure"):
        pop, y = OUTCOMES[o]
        fr = population(f, pop).dropna(subset=[y]).copy(); fr[y] = fr[y].astype(int)
        te, _, pap, tv = roll(fr, y, {"strict+new": PLAN_SETS["strict+new"]}, "split_full" if pop == "full" else "split_nonempty")
        ratio = te.scope_to_capacity.fillna(te.scope_to_capacity.median())
        s = {"model (time-valid)": tv["strict+new"], "model (paper split)": pap["strict+new"],
             "velocity ratio": ratio, "over-commit flag": (ratio > 1).astype(float)}
        pp = {k: per_project(te, y, v) for k, v in s.items()}
        for k in s:
            row = dict(outcome=o, scorer=k, n=len(te), prevalence=te[y].mean(), pooled=safe_auc(te[y], s[k]), within=within(pp[k]))
            if k != "velocity ratio":
                name = f"vel_{o}_{k}"
                d, lo, hi = cluster_diff(te, y, s[k], s["velocity ratio"], np.random.default_rng(zlib.crc32(name.encode())))
                wd, wlo, whi, kk = boot_diff(pp[k], pp["velocity ratio"], name)
                row.update(minus_ratio=d, p_low=lo, p_high=hi, within_minus_ratio=wd, w_low=wlo, w_high=whi, projects=kk)
            rows.append(row)
    d = pd.DataFrame(rows)
    d.to_csv(jr.RESULTS / "velocity_rule.csv", index=False)
    print(d.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
