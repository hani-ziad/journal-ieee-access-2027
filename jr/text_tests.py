"""Text baseline against the four new features (PLAN.md section 19, fixed 30 Nov 2026 before any result).

For each quarter of the time-valid protocol, TF-IDF and a 50-component SVD are fitted on the committed issues of the
training sprints known before the quarter only; a sprint's text vector is the mean over its committed issues.

    JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1 python -m jr.text_tests    (after jr.text_features)

Writes results/tawos_all_clean/text_diff.csv and text_auc.csv.
"""
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

import jr
from jr.data import OUTCOMES
from jr.run import PLAN_SETS, fit_predict
from jr.timevalid import GB, MIN_TRAIN, known, report
from phase2.data import population

K = 50
TX = [f"tx{i}" for i in range(K)]
STRICT, NEW = list(PLAN_SETS["strict"][0]), list(PLAN_SETS["strict+new"][0])
SETS = {"strict": (STRICT, True), "strict+new": (NEW, True), "strict+text": (STRICT + TX, True), "strict+new+text": (NEW + TX, True)}
DIFFS = [("strict+new+text", "strict+new"), ("strict+new+text", "strict+text"), ("strict+text", "strict"), ("strict+new", "strict")]


def vectors(it, tr_ids, all_ids):
    """Fit on the issues of the training sprints, return one mean vector per sprint in all_ids."""
    fit = it[it.sprint_id.isin(tr_ids)]
    vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=5, max_features=20000, stop_words="english", sublinear_tf=True)
    svd = TruncatedSVD(n_components=K, random_state=jr.SEED)
    svd.fit(vec.fit_transform(fit.text))
    use = it[it.sprint_id.isin(all_ids)]
    z = pd.DataFrame(svd.transform(vec.transform(use.text)), columns=TX, index=use.index)
    z["sprint_id"] = use.sprint_id.values
    return z.groupby("sprint_id")[TX].mean()


def main():
    f = pd.read_csv(jr.DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["known"] = known(f)
    it = pd.read_csv(jr.DATA / "issue_text_frame.csv", keep_default_na=False)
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
            z = vectors(it, set(tr.sprint_id), set(tr.sprint_id) | set(te.sprint_id))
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
    a.to_csv(jr.RESULTS / "text_auc.csv", index=False); d.to_csv(jr.RESULTS / "text_diff.csv", index=False)
    print(a[["outcome", "features", "pooled", "within"]].round(3).to_string(index=False))
    print(d[["outcome", "comparison", "pooled_delta", "p_low", "p_high", "within_delta", "w_low", "w_high"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
