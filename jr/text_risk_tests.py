"""Supervised text baseline (PLAN.md section 23a, fixed 4 Dec 2026 before any result).

A logistic regression on TF-IDF words and word pairs predicts, per committed issue, whether the issue was unfinished at
the planned end. For each quarter of the time-valid protocol it sees only issues of training sprints whose outcome was
known before the quarter. Training sprints get out-of-fold scores (five folds by sprint); test sprints get scores from
the model fitted on all those issues. Sprint features: mean, upper quartile and maximum of the issues' text risk.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.text_risk_tests    (after jr.text_features)

Writes results/tawos_all_clean/text_risk_diff.csv and text_risk_auc.csv.
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_SETS, fit_predict
from jr.timevalid import GB, MIN_TRAIN, known, report
from phase2.data import population

TX = ["txr_mean", "txr_q75", "txr_max"]
STRICT, NEW = list(PLAN_SETS["strict"][0]), list(PLAN_SETS["strict+new"][0])
SETS = {"strict": (STRICT, True), "strict+new": (NEW, True), "strict+textrisk": (STRICT + TX, True),
        "strict+new+textrisk": (NEW + TX, True)}
DIFFS = [("strict+new+textrisk", "strict+new"), ("strict+new+textrisk", "strict+textrisk"), ("strict+textrisk", "strict"),
         ("strict+new", "strict")]


def model():
    return make_pipeline(TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=5, max_features=20000,
                                         stop_words="english", sublinear_tf=True),
                         LogisticRegression(C=1.0, solver="liblinear"))


def sprint_features(it, tr_ids, te_ids):
    """Issue text risk, out-of-fold for training sprints, then mean, upper quartile and maximum per sprint."""
    tr, te = it[it.sprint_id.isin(tr_ids)], it[it.sprint_id.isin(te_ids)]
    risk = pd.Series(np.nan, index=pd.concat([tr, te]).index)
    y = 1 - tr.done.values
    for a, b in GroupKFold(n_splits=5).split(tr, y, groups=tr.sprint_id):
        if len(np.unique(y[a])) == 2:
            risk.loc[tr.index[b]] = model().fit(tr.text.iloc[a], y[a]).predict_proba(tr.text.iloc[b])[:, 1]
    if len(te):
        risk.loc[te.index] = model().fit(tr.text, y).predict_proba(te.text)[:, 1]
    g = pd.concat([tr, te]).assign(risk=risk).groupby("sprint_id").risk
    return pd.DataFrame({"txr_mean": g.mean(), "txr_q75": g.quantile(0.75), "txr_max": g.max()})


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    it = pd.read_csv(jr.DATA / "issue_text_frame.csv", keep_default_na=False)
    it = it.merge(pd.read_csv(jr.DATA / "issue_frame.csv")[["sprint_id", "issue", "done"]], on=["sprint_id", "issue"])
    A, D = [], []
    for oname in ("spillover", "serious_spillover", "late_closure"):
        pop, y = OUTCOMES[oname]
        fr = population(f, pop).dropna(subset=[y]).copy(); fr[y] = fr[y].astype(int)
        split = "split_full" if pop == "full" else "split_nonempty"
        tr_all, te_all = fr[fr[split] == "train"], fr[fr[split] == "test"]
        q = te_all.start_date.dt.to_period("Q")
        tv, kept = {k: [] for k in SETS}, []
        for per in sorted(q.unique()):
            te, tr = te_all[q == per], tr_all[tr_all.known < per.start_time]
            if len(tr) < MIN_TRAIN or tr[y].nunique() < 2:
                continue
            z = sprint_features(it, set(tr.sprint_id), set(te.sprint_id))
            tr2 = tr.join(z, on="sprint_id"); te2 = te.join(z, on="sprint_id")  # sprints with no committed issue keep missing text
            kept.append(te.index)
            for k, (num, proj) in SETS.items():
                tv[k].append(pd.Series(fit_predict(GB, num, proj, tr2, te2, y), index=te.index))
        te = te_all.loc[np.concatenate(kept)]
        tv = {k: pd.concat(v) for k, v in tv.items()}
        report("planning", oname, np.nan, te, len(te_all), tv, tv, y, SETS, DIFFS, A, D)
        print(oname, len(te), flush=True)
    a, d = pd.DataFrame(A), pd.DataFrame(D)
    a, d = a[a.protocol == "time-valid"], d[d.protocol == "time-valid"]
    a.to_csv(jr.RESULTS / "text_risk_auc.csv", index=False); d.to_csv(jr.RESULTS / "text_risk_diff.csv", index=False)
    print(a[["outcome", "features", "pooled", "within"]].round(3).to_string(index=False))
    print(d[["outcome", "comparison", "pooled_delta", "p_low", "p_high", "within_delta", "w_low", "w_high"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
