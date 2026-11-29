"""Tests of the planning-context features fixed in PLAN.md section 16 (fifth feature round, 29 Nov 2026).

Same model, splits, intervals and code paths as jr/timevalid.py: every comparison is scored under the paper's
per-project time split ("paper") and under the time-valid protocol ("time-valid"), pooled and within projects.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.context_tests     (after jr.context_features)

Writes results/tawos_all_clean/context_diff.csv (and context_auc.csv).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import jr
from jr.data import OUTCOMES
from jr.run import IN_SETS, PLAN_SETS
from jr.timevalid import known, report, roll
from jr.context_features import C as P
from phase2.data import population

BASE = PLAN_SETS["strict+new"][0]
STRICT = PLAN_SETS["strict"][0]


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    pf = pd.read_csv(jr.DATA / "context_frame.csv")
    f = f.merge(pf, on="sprint_id", how="left")
    f["known"] = known(f)
    sets = {"strict+new": (BASE, True), "context": (BASE + P, True)}
    sets.update({f"+{p}": (BASE + [p], True) for p in P})
    diffs = [("context", "strict+new")] + [(f"+{p}", "strict+new") for p in P]
    A, D = [], []
    for oname in ("spillover", "serious_spillover", "late_closure"):
        pop, y = OUTCOMES[oname]
        fr = population(f, pop).dropna(subset=[y]).copy(); fr[y] = fr[y].astype(int)
        te, n_all, pap, tv = roll(fr, y, sets, "split_full" if pop == "full" else "split_nonempty")
        report("planning", oname, np.nan, te, n_all, pap, tv, y, sets, diffs, A, D)
        print("planning", oname, len(te), flush=True)
    pd.DataFrame(A).to_csv(jr.RESULTS / "context_auc.csv", index=False)
    d = pd.DataFrame(D)
    # Holm over the three outcomes for the main test (time-valid, pooled p is not available: use interval rule only)
    d.to_csv(jr.RESULTS / "context_diff.csv", index=False)
    main_rows = d[(d.comparison == "context - strict+new") & (d.protocol == "time-valid")]
    print(main_rows[["outcome", "pooled_delta", "p_low", "p_high", "within_delta", "w_low", "w_high"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
