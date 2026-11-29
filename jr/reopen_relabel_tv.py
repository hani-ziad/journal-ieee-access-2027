"""Time-valid and transfer reruns of H1 with TAWOS labels from the replayed resolution history
(added 29 Nov 2026, AFTER the full run; follows jr/reopen_relabel_tawos.py).

Same code paths as jr/timevalid.py (main, planning stage; transfer), with the TAWOS spillover and
serious-spillover labels of the nonempty sprints replaced by results/tawos_all_clean/reopen_labels.csv.
Red Hat labels are not replayed (only a 300-issue sample has histories), so in the transfer only the
TAWOS training labels change. Features, team history included, stay as they were. Each run is also done
with the paper's labels, which must reproduce results/*/timevalid_diff.csv and timevalid_transfer.csv.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.reopen_relabel_tv   (about 5 minutes)

Writes results/tawos_all_clean/reopen_relabel_tv.csv.
"""
from __future__ import annotations

import zlib

import numpy as np
import pandas as pd

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_DIFFS, PLAN_SETS, fit_predict, safe_auc
from jr.timevalid import GB, known, report, roll
from phase2.data import population

OUTS = ("spillover", "serious_spillover")


def relabel(f):
    r = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "reopen_labels.csv")
    g = f.merge(r, on="sprint_id", how="left")
    for col in ("label_spillover", "label_serious_spillover"):
        m = g[col + "_h"].notna()
        g.loc[m, col] = g.loc[m, col + "_h"]
    return g.drop(columns=["label_spillover_h", "label_serious_spillover_h"])


def main():
    tw0 = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    rh = pd.read_csv(jr.ROOT / "data" / "redhat_clean" / "planning_frame.csv", parse_dates=["start_date"])
    rows = []
    for labels, tw in (("paper", tw0), ("replayed", relabel(tw0))):
        tw = tw.copy(); tw["known"] = known(tw)
        for oname in OUTS:
            pop, y = OUTCOMES[oname]
            fr = population(tw, pop).dropna(subset=[y]).copy(); fr[y] = fr[y].astype(int)
            te, n_all, pap, tv = roll(fr, y, PLAN_SETS, "split_nonempty")
            A, D = [], []
            report("planning", oname, np.nan, te, n_all, pap, tv, y, PLAN_SETS, PLAN_DIFFS, A, D)
            for d in D:
                if d["comparison"] == "strict+new - strict" and d["protocol"] == "time-valid":
                    rows.append(dict(labels=labels, test="time-valid TAWOS", outcome=oname, delta=d["pooled_delta"],
                                     lo=d["p_low"], hi=d["p_high"], w_delta=d["within_delta"], w_lo=d["w_low"],
                                     w_hi=d["w_high"], n=d["n"]))
            # transfer: TAWOS-trained, scored within Red Hat projects that start after the last TAWOS outcome
            cut = known(tw0).max()
            tr = fr
            al = population(rh, pop).dropna(subset=[y]).copy(); al[y] = al[y].astype(int)
            te2 = al[al.start_date > cut]
            per = {}
            for name in ("strict", "strict+new"):
                num = PLAN_SETS[name][0]
                s = pd.Series(fit_predict(GB, num, False, tr, te2, y), index=te2.index)
                per[name] = {p: safe_auc(g[y], s.loc[g.index]) for p, g in te2.groupby("project")
                             if g[y].sum() >= 5 and (1 - g[y]).sum() >= 5}
            ps = sorted(set(per["strict+new"]) & set(per["strict"]))
            dd = np.array([per["strict+new"][p] - per["strict"][p] for p in ps])
            rng = np.random.default_rng(zlib.crc32(f"tv_transfer_{oname}_strict+new_strict".encode()))
            bs = [dd[rng.integers(0, len(dd), len(dd))].mean() for _ in range(2000)]
            rows.append(dict(labels=labels, test="time-valid transfer", outcome=oname, w_delta=float(dd.mean()),
                             w_lo=float(np.percentile(bs, 2.5)), w_hi=float(np.percentile(bs, 97.5)), n=len(te2), projects=len(ps)))
            print(rows[-2], rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(jr.ROOT / "results" / "tawos_all_clean" / "reopen_relabel_tv.csv", index=False)


if __name__ == "__main__":
    main()
