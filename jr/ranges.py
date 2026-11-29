"""Ranges for the completed share, and abstention (PLAN.md section 18, parts A and B; fixed 30 Nov 2026).

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.ranges     TAWOS
    JR_TAWOS_DIR=data/raw/redhat    JR_EXCLUDE_UNRECORDED=1 python -m jr.ranges     Red Hat

Writes results/<cohort>/ranges_summary.csv, ranges_sprints.csv and abstain.csv.
"""
import zlib

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGR

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_SETS
from jr.timevalid import GB, MIN_TRAIN, known, roll
from phase2.data import population

NUM = list(PLAN_SETS["strict+new"][0])
ALPHA, N_BOOT = 0.10, 2000


def _q(scores, a=ALPHA):
    n = len(scores)
    return float(np.quantile(scores, min(1.0, np.ceil((n + 1) * (1 - a)) / n), method="higher"))


def _boot(df, col, name):
    """Mean of col, pooled over sprints and as a mean of per-project means, resampling projects."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    g = df.groupby("project")[col].agg(["sum", "count", "mean"])
    P, W = [], []
    for _ in range(N_BOOT):
        i = rng.integers(0, len(g), len(g))
        P.append(g["sum"].to_numpy()[i].sum() / g["count"].to_numpy()[i].sum()); W.append(g["mean"].to_numpy()[i].mean())
    return (float(df[col].mean()), *np.percentile(P, [2.5, 97.5]), float(g["mean"].mean()), *np.percentile(W, [2.5, 97.5]))


def ranges(f):
    fr = population(f, "nonempty").copy()
    fr["share"] = fr.completed_issue_count / fr.committed_issue_count
    fr = fr.dropna(subset=["share"])
    tr_all, te_all = fr[fr.split_nonempty == "train"], fr[fr.split_nonempty == "test"]
    q, out = te_all.start_date.dt.to_period("Q"), []
    for per in sorted(q.unique()):
        te, tr = te_all[q == per], tr_all[tr_all.known < per.start_time].sort_values("known")
        if len(tr) < MIN_TRAIN:
            continue
        cut = int(len(tr) * 0.7); fit, cal = tr.iloc[:cut], tr.iloc[cut:]
        lo = HGR(loss="quantile", quantile=ALPHA / 2, max_depth=3, learning_rate=0.05, max_iter=200, random_state=jr.SEED).fit(fit[NUM], fit.share)
        hi = HGR(loss="quantile", quantile=1 - ALPHA / 2, max_depth=3, learning_rate=0.05, max_iter=200, random_state=jr.SEED).fit(fit[NUM], fit.share)
        e = _q(np.maximum(lo.predict(cal[NUM]) - cal.share, cal.share - hi.predict(cal[NUM])))
        m_lo, m_hi = np.clip(lo.predict(te[NUM]) - e, 0, 1), np.clip(hi.predict(te[NUM]) + e, 0, 1)
        fill = fit.share.mean()  # history baseline: last-three completion rate, training mean where there is none
        hc, ht = cal.hist_avg_completion_ratio_3.fillna(fill), te.hist_avg_completion_ratio_3.fillna(fill)
        eh = _q(np.abs(cal.share - hc))
        h_lo, h_hi = np.clip(ht - eh, 0, 1), np.clip(ht + eh, 0, 1)
        med = cal.share.median(); eu = _q(np.abs(cal.share - med))
        u_lo, u_hi = max(0.0, med - eu), min(1.0, med + eu)
        out.append(pd.DataFrame({"sprint_id": te.sprint_id, "project": te.project, "share": te.share, "n": te.committed_issue_count,
                                 "m_lo": m_lo, "m_hi": np.maximum(m_hi, m_lo), "h_lo": h_lo, "h_hi": h_hi, "u_lo": u_lo, "u_hi": u_hi}))
    d = pd.concat(out)
    rows = []
    for k in "mhu":
        d[f"{k}_cov"] = ((d.share >= d[f"{k}_lo"] - 1e-12) & (d.share <= d[f"{k}_hi"] + 1e-12)).astype(float)
        d[f"{k}_w"] = d[f"{k}_hi"] - d[f"{k}_lo"]
        c, w = _boot(d, f"{k}_cov", f"cov{k}{jr.COHORT}"), _boot(d, f"{k}_w", f"w{k}{jr.COHORT}")
        rows.append(dict(range={"m": "model", "h": "history", "u": "fixed"}[k], n=len(d), projects=d.project.nunique(),
                         coverage=c[0], cov_low=c[1], cov_high=c[2], coverage_within=c[3], mean_width=w[0], median_width=d[f"{k}_w"].median(),
                         mean_width_issues=(d[f"{k}_w"] * d.n).mean(), full_range_share=(d[f"{k}_w"] >= 0.999).mean()))
    for k in "hu":
        d[f"m_minus_{k}"] = d.m_w - d[f"{k}_w"]
        x = _boot(d, f"m_minus_{k}", f"d{k}{jr.COHORT}")
        rows.append(dict(range=f"model minus {'history' if k == 'h' else 'fixed'} (width)", n=len(d), mean_width=x[0], cov_low=x[1], cov_high=x[2],
                         coverage_within=x[3], w_low=x[4], w_high=x[5]))
    d.to_csv(jr.RESULTS / "ranges_sprints.csv", index=False)
    s = pd.DataFrame(rows); s.to_csv(jr.RESULTS / "ranges_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


def abstain(f):
    rows = []
    for o in ("spillover", "serious_spillover", "late_closure"):
        pop, y = OUTCOMES[o]
        fr = population(f, pop).dropna(subset=[y]).copy(); fr[y] = fr[y].astype(int)
        split = "split_full" if pop == "full" else "split_nonempty"
        te, _, _, tv = roll(fr, y, {"strict+new": PLAN_SETS["strict+new"]}, split)
        p = tv["strict+new"]; major = int(fr.loc[fr[split] == "train", y].mean() >= 0.5)
        d = pd.DataFrame({"project": te.project, "conf": (p - 0.5).abs(), "err_model": ((p >= 0.5).astype(int) != te[y]).astype(float),
                          "err_major": (te[y] != major).astype(float)})
        d["diff"] = d.err_model - d.err_major
        for cov in (1.0, 0.8, 0.5):
            k = d[d.conf >= d.conf.quantile(1 - cov)] if cov < 1 else d
            x = _boot(k, "diff", f"abs{o}{cov}{jr.COHORT}")
            rows.append(dict(outcome=o, answered=cov, n=len(k), projects=k.project.nunique(), err_model=k.err_model.mean(), err_major=k.err_major.mean(),
                             diff=x[0], low=x[1], high=x[2], diff_within=x[3], w_low=x[4], w_high=x[5]))
    s = pd.DataFrame(rows); s.to_csv(jr.RESULTS / "abstain.csv", index=False)
    print(s.round(3).to_string(index=False))


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    ranges(f); abstain(f)


if __name__ == "__main__":
    main()
