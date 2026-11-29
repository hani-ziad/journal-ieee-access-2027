"""Cold start: how the velocity ratio, a borrowed model, a pooled model and a team's own model compare as the
team's history grows (PLAN.md section 18, part C; fixed 30 Nov 2026).

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.coldstart     TAWOS
    JR_TAWOS_DIR=data/raw/redhat    JR_EXCLUDE_UNRECORDED=1 python -m jr.coldstart     Red Hat

Writes results/<cohort>/coldstart_auc.csv, coldstart_diff.csv and coldstart_scores.csv.
"""
import zlib

import numpy as np
import pandas as pd

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_SETS, cluster_diff, fit_predict, safe_auc
from jr.timevalid import GB, MIN_TRAIN, known
from phase2.data import population

NUM = list(PLAN_SETS["strict+new"][0])
BINS, LABELS = [-1, 9, 19, 39, 79, 10 ** 6], ["0-9", "10-19", "20-39", "40-79", "80+"]
OWN_MIN = 30


def ok(tr, y, n):
    return len(tr) >= n and tr[y].nunique() == 2


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    S, A, D = [], [], []
    for o in ("spillover", "serious_spillover", "late_closure"):
        pop, y = OUTCOMES[o]
        fr = population(f, pop).dropna(subset=[y, "known"]).copy(); fr[y] = fr[y].astype(int)
        q, out = fr.start_date.dt.to_period("Q"), []
        for per in sorted(q.unique()):
            te, pool = fr[q == per], fr[fr.known < per.start_time]
            if not ok(pool, y, MIN_TRAIN):
                continue
            r = pd.DataFrame({"project": te.project, y: te[y], "ratio": te.scope_to_capacity.fillna(pool.scope_to_capacity.median()),
                              "pooled": fit_predict(GB, NUM, True, pool, te, y), "borrowed": np.nan, "own": np.nan}, index=te.index)
            r["k"] = [int(((pool.project == p) & (pool.known < s)).sum()) for p, s in zip(te.project, te.start_date)]
            for p, g in te.groupby("project"):
                oth, own = pool[pool.project != p], pool[pool.project == p]
                if ok(oth, y, MIN_TRAIN):
                    r.loc[g.index, "borrowed"] = fit_predict(GB, NUM, False, oth, g, y)
                if ok(own, y, OWN_MIN):
                    r.loc[g.index, "own"] = fit_predict(GB, NUM, False, own, g, y)
            out.append(r)
        r = pd.concat(out); r["bin"] = pd.cut(r.k, BINS, labels=LABELS); r["outcome"] = o
        S.append(r.rename(columns={y: "y"}))
        for b in LABELS + ["all"]:
            g = r if b == "all" else r[r.bin == b]
            g = g.dropna(subset=["borrowed"])
            if len(g) < 30 or g[y].nunique() < 2:
                continue
            go = g.dropna(subset=["own"])
            row = dict(outcome=o, k=b, n=len(g), projects=g.project.nunique(), prevalence=g[y].mean(),
                       **{c: safe_auc(g[y], g[c]) for c in ("ratio", "borrowed", "pooled")}, n_own=len(go),
                       own=safe_auc(go[y], go.own) if len(go) >= 30 and go[y].nunique() == 2 else np.nan,
                       borrowed_on_own=safe_auc(go[y], go.borrowed) if len(go) >= 30 and go[y].nunique() == 2 else np.nan)
            A.append(row)
            for a, c, gg in (("borrowed", "ratio", g), ("pooled", "borrowed", g), ("pooled", "ratio", g), ("own", "borrowed", go)):
                if len(gg) < 30 or gg[y].nunique() < 2 or gg.project.nunique() < 3:
                    continue
                d, lo, hi = cluster_diff(gg, y, gg[a], gg[c], np.random.default_rng(zlib.crc32(f"cs{o}{b}{a}{c}{jr.COHORT}".encode())))
                D.append(dict(outcome=o, k=b, comparison=f"{a} - {c}", n=len(gg), projects=gg.project.nunique(), delta=d, low=lo, high=hi))
        print(o, len(r), flush=True)
    pd.concat(S).drop(columns=[c for c in ("label_delay",) if c in S[0]]).to_csv(jr.RESULTS / "coldstart_scores.csv", index=False)
    a, d = pd.DataFrame(A), pd.DataFrame(D)
    a.to_csv(jr.RESULTS / "coldstart_auc.csv", index=False); d.to_csv(jr.RESULTS / "coldstart_diff.csv", index=False)
    print(a.round(3).to_string(index=False)); print(d.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
