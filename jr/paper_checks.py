"""Check the verbal claims of paper/main_body.tex against the result files.

    python -m jr.paper_checks        (JR_TAWOS_DIR=data/raw/tawos_all JR_EXCLUDE_UNRECORDED=1)

Plain numbers in the paper are macros written by jr/macros.py and jr/tables.py, so they cannot drift.
What remains are statements such as "holds", "about zero", "none of these intervals clears zero" or
"0.13 to 0.19". Each check names the text as it appears in the paper; a check also fails if that text
is no longer in the paper, so the checks cannot silently go stale.
"""
from __future__ import annotations

import re

import pandas as pd

import jr
from jr.data import recording_check
from jr.robust import nothing_finished_projects

TEXT = re.sub(r"\s+", " ", (jr.ROOT / "paper" / "main_body.tex").read_text() + "\n" + (jr.ROOT / "paper" / "supplement_body.tex").read_text())  # paper and supplementary material
R = jr.RESULTS
GB = "Gradient boosting"
pall = pd.read_csv(R / "planning_differences.csv")
pdf = pall[pall.model == GB]
idf = pd.read_csv(R / "insprint_differences.csv"); idf = idf[idf.model == GB]
cf = pd.read_csv(R / "confirm_differences.csv")
hyp = pd.read_csv(R / "hypotheses.csv")
fails, n = [], 0


def check(text, ok):
    global n
    n += 1
    found = text in TEXT
    good = bool(ok) and found
    print(("PASS " if good else "FAIL ") + text + ("" if found else "  [text not in paper]"))
    if not good:
        fails.append(text)


def P(o, comp, prot="time", col="delta", model=GB):
    q = pall[(pall.outcome == o) & (pall.comparison == comp) & (pall.protocol == prot) & (pall.model == model)]
    return float(q[col].iloc[0])


def I(o, comp, cp, prot="time", col="delta"):
    return float(idf[(idf.outcome == o) & (idf.comparison == comp) & (idf.checkpoint == cp) & (idf.protocol == prot)][col].iloc[0])


def C(stage, o, comp, cp=None, col="delta"):
    q = cf[(cf.stage == stage) & (cf.outcome == o) & (cf.comparison == comp)]
    if cp is not None:
        q = q[q.checkpoint == cp]
    return float(q[col].iloc[0])


SPILL = ("spillover", "serious_spillover")
LATE = ("late_closure", "seriously_late")
ALL4 = SPILL + LATE
CPS = (0.25, 0.5)

# measurability check
rc = pd.read_csv(jr.DATA / "recording_check.csv")
check("Three projects stand out", rc.excluded.sum() == 3)
check("so any cut-off between 1\\% and 56\\% picks the same three projects",
      rc[~rc.excluded].share.max() < 0.01 and rc[rc.excluded].share.min() >= 0.56)
ext = pd.concat([recording_check(jr.EXTERNAL_RAW / inst) for inst in ("mariadb", "mongodb")])
check("All ten pass the measurability check", (~ext.excluded).all() and len(ext) == 10)
f = pd.read_csv(jr.DATA / "planning_frame.csv")
nf = nothing_finished_projects(f)
check("Two other projects, Appcelerator Daemon and Hyperledger Indy Node, also show sprints that finish nothing",
      nf == ["Appcelerator Daemon", "Hyperledger Indy Node"])
check("but their unfinished issues are genuinely open in the export", rc.set_index("project").loc[nf, "share"].max() < 0.01)

# hypotheses
check("which survives the Holm adjustment", hyp[(hyp.h == "H1") & (hyp.outcome == "spillover")].p_holm.iloc[0] < 0.05)
h2 = [I(o, "ours - worki", cp) for o in SPILL for cp in CPS]
h3 = [I(o, "ours - choet", cp) for o in ALL4 for cp in CPS]
los = {(o, cp): I(o, "ours - choet", cp, col="ci_low") for o in ALL4 for cp in CPS}
check("the project-level interval clears zero clearly only for seriously late at 50\\%; for the spillover labels it sits on zero",
      [k for k, v in los.items() if v > 0.005] == [("seriously_late", 0.5)] and all(abs(los[(o, cp)]) < 0.005 for o in SPILL for cp in CPS))
fine = pd.read_csv(R / "hypotheses_fine.csv")
fl = lambda o, cp: float(fine[(fine.h == "H3") & (fine.outcome == o) & (fine.checkpoint == cp)].lo.iloc[0])
check("with the 10,000 resamples used for the $p$-values it no longer does, while the one for serious spillover at 50\\% then just clears it",
      I("spillover", "ours - choet", 0.5, col="ci_low") > 0 and fl("spillover", 0.5) < 0
      and I("serious_spillover", "ours - choet", 0.5, col="ci_low") < 0 and fl("serious_spillover", 0.5) > 0)
check("all for H3, end within 0.001 of zero", set(hyp[hyp.lo.abs() < 0.001].h) == {"H3"})

h4 = hyp[(hyp.h == "H4") & (hyp.outcome == "serious_spillover")].iloc[0]
rdv = pd.read_csv(R / "robust_differences.csv")
rrs = pd.read_csv(R / "robust_restricted.csv")
rhs = pd.read_csv(R / "robust_history.csv")
unc = pd.read_csv(jr.ROOT / "results" / "tawos_all" / "planning_differences.csv")
pick = lambda d: d[(d.outcome == "serious_spillover") & (d.comparison == "strict+new - scope")]
variants_lo = ([float(x) for x in pick(rdv).ci_low] + [float(x) for x in pick(rrs[rrs.model == GB] if "model" in rrs else rrs).ci_low]
               + [float(x) for x in pick(rhs[rhs.stage == "planning"]).ci_low]
               + [float(pick(unc[(unc.model == GB) & (unc.protocol == "time")]).ci_low.iloc[0])])

# within-project analysis (jr/within.py)
wd = pd.read_csv(R / "within_differences.csv")
W = lambda st, o, comp, cp=None, col="delta": float(wd[(wd.stage == st) & (wd.outcome == o) & (wd.comparison == comp)
                                                       & ((wd.checkpoint == cp) if cp is not None else wd.checkpoint.isna())][col].iloc[0])
wk_ok = all(W("in-sprint", o, "ours - worki", cp, "ci_low") > 0 for o in SPILL for cp in CPS)
add_w = max(W("in-sprint", o, "ours+worki - ours", cp) for o in ALL4 for cp in CPS)

# Red Hat replication (jr/replicate.py)
RHR = jr.ROOT / "results" / "redhat_clean"
xd = pd.read_csv(RHR / "replicate_differences.csv")
X = lambda st, o, comp, cp=None, col="delta": float(xd[(xd.stage == st) & (xd.outcome == o) & (xd.comparison == comp)
                                                       & ((xd.checkpoint == cp) if cp is not None else xd.checkpoint.isna())][col].iloc[0])
yd = pd.read_csv(RHR / "within_differences.csv")
Y = lambda st, o, comp, cp=None, col="delta": float(yd[(yd.stage == st) & (yd.outcome == o) & (yd.comparison == comp)
                                                       & ((yd.checkpoint == cp) if cp is not None else yd.checkpoint.isna())][col].iloc[0])
zd = pd.read_csv(RHR / "transfer_differences.csv").set_index(["outcome", "comparison"])
Z = lambda o, comp, col="delta": float(zd.loc[(o, comp), col])
h2all = [I(o, "ours - worki", cp) for o in SPILL for cp in CPS] + [X("in-sprint", o, "ours - worki", cp) for o in SPILL for cp in CPS]
check("Ours beats worki by 0.09 to 0.22 AUC", round(min(h2all), 2) == 0.09 and round(max(h2all), 2) == 0.22)
check("on TAWOS, on the held-out subset and on Red Hat",
      all(I(o, "ours - worki", cp, col="ci_low") > 0 and C("in-sprint", o, "ours - worki", cp, "ci_low") > 0
          and X("in-sprint", o, "ours - worki", cp, "ci_low") > 0 for o in SPILL for cp in CPS))
check("eleven burndown-chart indicators from an earlier study add no clear gain to counts of issues done and still open",
      all(W("in-sprint", o, "ours - worki", cp, "ci_low") > 0 and Y("in-sprint", o, "ours - worki", cp, "ci_low") > 0 for o in SPILL for cp in CPS)
      and max(max(W("in-sprint", o, "ours+worki - ours", cp), Y("in-sprint", o, "ours+worki - ours", cp)) for o in ALL4 for cp in CPS) < 0.01)
check("burndown-shape indicators add no clear gain to simple progress counts in either source",
      all(W("in-sprint", o, "ours - worki", cp, "ci_low") > 0 and Y("in-sprint", o, "ours - worki", cp, "ci_low") > 0 for o in SPILL for cp in CPS)
      and max(max(W("in-sprint", o, "ours+worki - ours", cp), Y("in-sprint", o, "ours+worki - ours", cp)) for o in ALL4 for cp in CPS) < 0.01)
check("Within projects the spillover gain keeps its size on TAWOS",
      W("planning", "spillover", "strict+new - strict", col="ci_low") > 0 and Y("planning", "serious_spillover", "strict+new - strict", col="ci_low") > 0)
check("They add to committed scope and team history for spillover on TAWOS and for serious spillover on Red Hat, within projects too",
      P("spillover", "strict+new - strict", col="ci_low") > 0 and X("planning", "spillover", "strict+new - strict", col="ci_low") > 0
      and W("planning", "spillover", "strict+new - strict", col="ci_low") > 0 and Z("serious_spillover", "strict+new - strict", "ci_low") > 0)
# model ageing (jr/decay.py)
gR = pd.read_csv(RHR / "decay_differences.csv"); gT = pd.read_csv(jr.RESULTS / "decay_differences.csv")
gaR = pd.read_csv(RHR / "decay_auc.csv"); gaT = pd.read_csv(jr.RESULTS / "decay_auc.csv")
G = lambda df, o, k, feat="strict+new", col="delta": float(df[(df.outcome == o) & (df.features == feat) & (df.age == k)][col].iloc[0])
AGED3 = ("spillover", "serious_spillover", "late_closure")
check("On Red Hat a three-year-old model ranks every outcome worse", all(G(gR, o, 3, col="ci_high") < 0 for o in AGED3))
check("and the loss grows with age", all(G(gR, o, 1) > G(gR, o, 2) > G(gR, o, 3) for o in AGED3))
check("It shows on Red Hat only", G(gT, "serious_spillover", 3, col="ci_high") > 0
      and all(G(gR, o, 3, col="ci_high") < 0 for o in ("spillover", "serious_spillover")))
check("On TAWOS the estimates point the same way but no interval excludes zero",
      all(G(gT, o, 3) < 0 for o in ("serious_spillover", "late_closure"))
      and all(G(gT, o, k, col="ci_low") < 0 < G(gT, o, k, col="ci_high") for o in ("serious_spillover", "late_closure") for k in (1, 2, 3)))
check("plain spillover cannot be scored there",
      int(gaT[(gaT.outcome == "spillover") & (gaT.features == "strict+new") & (gaT.age == 0)].project_years.iloc[0]) < 5)
check("as few as", int(gaR[(gaR.features == "strict+new") & (gaR.age == 3)].n_train_min.min()) == 209
      and int(gaR[(gaR.features == "strict+new") & (gaR.age == 0)].n_train_min.min()) == 905)
MS = "strict+new (size-matched)"
check("Against that model the three-year-old one still loses", G(gR, "spillover", 3, MS, "ci_high") < 0 and G(gR, "late_closure", 3, MS, "ci_high") < 0)
check("while for serious spillover the loss is no longer clear", G(gR, "serious_spillover", 3, MS, "ci_high") > 0)
check("about half of the loss for late closure and most of it for spillover",
      0.4 < G(gR, "late_closure", 3, MS) / G(gR, "late_closure", 3) < 0.6 and G(gR, "spillover", 3, MS) / G(gR, "spillover", 3) > 0.7)
check("The gain of the new features survives ageing", G(gR, "serious_spillover", 3, "new gain", "ci_low") > 0)
check("a three-year-old model lost 0.06 to 0.10 AUC",
      round(min(-G(gR, o, 3) for o in AGED3), 2) == 0.06 and round(max(-G(gR, o, 3) for o in AGED3), 2) == 0.10)
check("On Red Hat, a three-year-old model scores 0.06 to 0.10 AUC lower",
      round(min(-G(gR, o, 3) for o in AGED3), 2) == 0.06 and round(max(-G(gR, o, 3) for o in AGED3), 2) == 0.10)
check("on Red Hat a three-year-old one ranked every outcome worse than a fresh one", all(G(gR, o, 3, col="ci_high") < 0 for o in AGED3))
check("at least half of that difference remained when the fresh model was given no more training data",
      all(G(gR, o, 3, MS) / G(gR, o, 3) >= 0.5 for o in ("spillover", "late_closure")))
check("the features that carry across are the new ones",
      Z("serious_spillover", "strict+new - strict", "ci_low") > 0 and Z("serious_spillover", "strict - scope", "ci_low") < 0)
# second feature round (jr/round2.py)
qT = pd.read_csv(jr.RESULTS / "round2_diff.csv").set_index(["outcome", "set"]); qR = pd.read_csv(RHR / "round2_diff.csv").set_index(["outcome", "set"])
def passes(q, o, st): return q.loc[(o, st), "p_lo"] > 0 and q.loc[(o, st), "w_lo"] > 0
R2 = [(o, st) for o in ("spillover", "serious_spillover", "late_closure") for st in ("+calendar", "+depth", "+issue model", "+all")]
check("No idea met the rule", not any(passes(qT, o, st) and passes(qR, o, st) for o, st in R2))
check("raise late closure on TAWOS when pooled", qT.loc[("late_closure", "+calendar"), "p_lo"] > 0)
check("but not within projects", qT.loc[("late_closure", "+calendar"), "w_lo"] < 0)
check("and not on Red Hat", qR.loc[("late_closure", "+calendar"), "p_lo"] < 0)
check("help serious spillover on Red Hat", passes(qR, "serious_spillover", "+depth"))
check("but not on TAWOS", qT.loc[("serious_spillover", "+depth"), "p_lo"] < 0)
check("clear in neither", qT.loc[("serious_spillover", "+issue model"), "p_lo"] < 0 and qR.loc[("serious_spillover", "+issue model"), "p_lo"] < 0)
rkT = pd.read_csv(jr.RESULTS / "round2_issue_rank.csv").set_index("ranker").auc; rkR = pd.read_csv(RHR / "round2_issue_rank.csv").set_index("ranker").auc
check("little better than issue age alone", 0 < rkT["model"] - rkT["age"] < 0.05 and 0 < rkR["model"] - rkR["age"] < 0.05)
check("None of the three changes plain spillover",
      all(q.loc[("spillover", st), "p_lo"] <= 0 <= q.loc[("spillover", st), "p_hi"] for q in (qT, qR) for st in ("+calendar", "+depth", "+issue model")))
check("met none of their success rules", not any(passes(qT, o, st) and passes(qR, o, st) for o, st in R2))
check(r"mean within-project gain \dPZNewSs{} over \ZKSs{} testable projects, positive in \ZPosSs{}", Z("serious_spillover", "strict+new - strict", "ci_low") > 0
      and (lambda q: int(((q["strict+new"] - q["strict"]) > 0).sum()) == 14 and int(q.dropna().shape[0]) == 16)(pd.read_csv(RHR / "transfer_per_project.csv").query("outcome == 'serious_spillover'").pivot_table(index="project", columns="features", values="auc").dropna())
      and int(pd.read_csv(RHR / "transfer_differences.csv").set_index(["outcome", "comparison"]).loc[("serious_spillover", "strict+new - strict"), "projects"]) == 16)
check(r"Within projects, history alone adds \dPWStrSs{} \cPWStrSs{} for serious spillover on TAWOS and \dPYStrSs{} \cPYStrSs{} on Red Hat",
      W("planning", "serious_spillover", "strict - scope", col="ci_low") < 0 and Y("planning", "serious_spillover", "strict - scope", col="ci_low") < 0
      and W("planning", "spillover", "strict - scope", col="ci_low") < 0 and Y("planning", "spillover", "strict - scope", col="ci_low") < 0)
check("no feature family we tried moves it much",
      max(P("late_closure", "strict+new - scope"), X("planning", "late_closure", "strict+new - scope")) < 0.05)
check("The hypotheses fare better on the source that played no part in writing them",
      (hyp.r_lo > 0).sum() > (hyp.lo > 0).sum())
check("holds for spillover in both sources, and for serious spillover and scope churn on Red Hat",
      P("spillover", "strict+new - strict", col="ci_low") > 0 and all(X("planning", o, "strict+new - strict", col="ci_low") > 0
                                                                      for o in ("spillover", "serious_spillover", "scope_churn")))
check("For the two late labels it is about zero in both sources, as predicted",
      all(abs(P(o, "strict+new - strict")) < 0.01 and abs(X("planning", o, "strict+new - strict")) < 0.01 for o in LATE))
check("on TAWOS the interval for seriously late ends just below zero", -0.002 < P("seriously_late", "strict+new - strict", col="ci_high") < 0)
check("Within projects the spillover gain keeps its size on TAWOS",
      abs(W("planning", "spillover", "strict+new - strict") - P("spillover", "strict+new - strict")) < 0.01)
h3all = [I(o, "ours - choet", cp) for o in ALL4 for cp in CPS] + [X("in-sprint", o, "ours - choet", cp) for o in ALL4 for cp in CPS]
check("Ours beats choet for every outcome in both sources, by 0.02 to 0.09",
      min(h3all) > 0 and round(min(h3all), 2) == 0.02 and round(max(h3all), 2) == 0.09)
check("On the held-out subset and on Red Hat the gain holds for both spillover labels, and on Red Hat for late closure too",
      all(C("in-sprint", o, "ours - choet", cp, "ci_low") > 0 and X("in-sprint", o, "ours - choet", cp, "ci_low") > 0 for o in SPILL for cp in CPS)
      and all(X("in-sprint", "late_closure", "ours - choet", cp, "ci_low") > 0 for cp in CPS))
check("wrong for serious spillover, where we predicted about zero and found a gain in both sources",
      P("serious_spillover", "strict+new - scope", col="ci_low") > 0 and X("planning", "serious_spillover", "strict+new - scope", col="ci_low") > 0)
check("On TAWOS it is team history",
      P("serious_spillover", "strict - scope") > P("serious_spillover", "strict+new - strict")
      and X("planning", "serious_spillover", "strict+new - strict") > X("planning", "serious_spillover", "strict - scope"))
check("Seriously late does not hold in either source, and scope churn holds only on Red Hat",
      P("seriously_late", "strict+new - scope", col="ci_low") < 0 and X("planning", "seriously_late", "strict+new - scope", col="ci_low") < 0
      and P("scope_churn", "strict+new - scope", col="ci_low") < 0 and X("planning", "scope_churn", "strict+new - scope", col="ci_low") > 0)
check("On Red Hat this prediction fails", X("planning", "serious_spillover", "strict - scope") < X("planning", "spillover", "strict - scope"))
check("and burndown shape again gives no clear gain", max(X("in-sprint", o, "ours+worki - ours", cp) for o in ALL4 for cp in CPS) < 0.01)
check("helps serious spillover at 25\\%", X("in-sprint", "serious_spillover", "choet+ctx - choet", 0.25, "ci_low") > 0
      and X("in-sprint", "late_closure", "choet+ctx - choet", 0.25, "ci_low") > 0)
check("on Red Hat (", X("in-sprint", "serious_spillover", "ours - choet+ctx", 0.5, "ci_low") > 0)
check("The in-sprint findings hold in both sources",
      all(W("in-sprint", o, "ours - worki", cp, "ci_low") > 0 and Y("in-sprint", o, "ours - worki", cp, "ci_low") > 0 for o in SPILL for cp in CPS))
check("The new features keep one gain in each source",
      W("planning", "spillover", "strict+new - strict", col="ci_low") > 0 and Y("planning", "serious_spillover", "strict+new - strict", col="ci_low") > 0)
check("Team history keeps none. Within projects",
      W("planning", "serious_spillover", "strict - scope", col="ci_low") < 0 and Y("planning", "serious_spillover", "strict - scope", col="ci_low") < 0)
check("for late closure on TAWOS it ranks a team's own sprints worse than scope", W("planning", "late_closure", "strict - scope", col="ci_high") < 0)
check("history alone helps late closure when pooled",
      X("planning", "late_closure", "strict - scope", col="ci_low") > 0 and Y("planning", "late_closure", "strict - scope", col="ci_low") < 0)
check("so the MariaDB and MongoDB test asked history for a gain it does not show at home either",
      W("planning", "serious_spillover", "strict+new - scope", col="ci_low") < 0)
check("Here the models do transfer", Z("serious_spillover", "strict+new - scope", "ci_low") > 0)
check("The gain comes from the new features", Z("serious_spillover", "strict+new - strict", "ci_low") > 0 and Z("serious_spillover", "strict - scope", "ci_low") < 0)
check("The new features also help spillover", Z("spillover", "strict+new - strict", "ci_low") > 0 and Z("seriously_late", "strict+new - strict", "ci_low") > 0)
check("Scope churn does not transfer", Z("scope_churn", "strict+new - scope", "ci_low") < 0 and Z("scope_churn", "strict+new - strict", "ci_low") < 0)
check("Of the three new labels, only serious spillover can be ranked beyond scope in both sources",
      (P("serious_spillover", "strict+new - scope", col="ci_low") > 0 and X("planning", "serious_spillover", "strict+new - scope", col="ci_low") > 0
      and not (P("seriously_late", "strict+new - scope", col="ci_low") > 0 and X("planning", "seriously_late", "strict+new - scope", col="ci_low") > 0)
      and not (P("scope_churn", "strict+new - scope", col="ci_low") > 0 and X("planning", "scope_churn", "strict+new - scope", col="ci_low") > 0)))
check("only serious spillover can be ranked beyond scope in both sources",
      (P("serious_spillover", "strict+new - scope", col="ci_low") > 0 and X("planning", "serious_spillover", "strict+new - scope", col="ci_low") > 0
      and not (P("seriously_late", "strict+new - scope", col="ci_low") > 0 and X("planning", "seriously_late", "strict+new - scope", col="ci_low") > 0)
      and not (P("scope_churn", "strict+new - scope", col="ci_low") > 0 and X("planning", "scope_churn", "strict+new - scope", col="ci_low") > 0)))
check("As a group they help spillover on TAWOS and serious spillover on Red Hat, inside single projects too, and in a model trained on TAWOS and used on Red Hat",
      P("spillover", "strict+new - strict", col="ci_low") > 0 and X("planning", "spillover", "strict+new - strict", col="ci_low") > 0
      and W("planning", "spillover", "strict+new - strict", col="ci_low") > 0 and Y("planning", "serious_spillover", "strict+new - strict", col="ci_low") > 0
      and Z("serious_spillover", "strict+new - strict", "ci_low") > 0)
check("For a single team we found no clear gain from its own history beyond the size of the sprint",
      all(W("planning", o, "strict - scope", col="ci_low") < 0 and Y("planning", o, "strict - scope", col="ci_low") < 0
          for o in ("spillover", "serious_spillover", "late_closure")))
rh_rc = pd.read_csv(jr.ROOT / "data" / "redhat_clean" / "recording_check.csv")
check("all \\RHProj{} projects pass the measurability check", (~rh_rc.excluded).all() and len(rh_rc) == 17)

check("within a team as well as across teams", wk_ok)
check("and burndown shape still gives no clear gain", add_w < 0.01)
check("within projects too", W("planning", "spillover", "strict+new - strict", col="ci_low") > 0)

# planning time
check("Plain spillover is mostly a matter of how many issues were committed",
      P("serious_spillover", "strict - scope") > P("spillover", "strict - scope")
      and P("serious_spillover", "strict - scope", "lopo") > P("spillover", "strict - scope", "lopo"))
a = pd.read_csv(R / "planning_auc.csv"); a = a[(a.model == GB) & (a.protocol == "time")]
t = a[a.outcome.isin(SPILL)].set_index(["outcome", "features"])
check("is several times the base rate but well below one",
      all(2 * (1 - t.loc[(o, fs), "positives"] / t.loc[(o, fs), "n"]) < t.loc[(o, fs), "ap_negative"] < 0.6
          for o in SPILL for fs in ("scope", "strict", "strict+new")))

# in-sprint fair comparisons
add = idf[(idf.protocol == "time") & (idf.comparison == "ours+worki - ours")].delta.abs().max()
check("changes AUC by at most", add <= 0.0125)
for o, cp in (("late_closure", 0.25), ("seriously_late", 0.25), ("seriously_late", 0.5), ("spillover", 0.5)):
    check("ranks worse than committed scope, with intervals below zero", I(o, "worki - scope", cp, col="ci_high") < 0)
check("none of these intervals clears zero", all(I(o, "choet+ctx - choet", cp, col="ci_low") < 0 for o in SPILL for cp in CPS))
check("Under leave-one-project-out testing it helps serious spillover", I("serious_spillover", "choet+ctx - choet", 0.25, "lopo", "ci_low") > 0)
check("For seriously late at 50\\% it adds", I("seriously_late", "choet+ctx - choet", 0.5, col="ci_low") > 0)
check("Our progress counts add a little beyond theirs for serious spillover", I("serious_spillover", "ours - choet+ctx", 0.5, col="ci_low") > 0)
check("on the held-out subset at both checkpoints", all(C("in-sprint", "serious_spillover", "ours - choet+ctx", cp, "ci_low") > 0 for cp in CPS))

# binomial
bd = pd.read_csv(R / "binomial_differences.csv")
gb_bin = lambda d, o: d[(d.outcome == o) & (d.comparison == "strict+new - binomial")]
check("The two cannot be told apart", all(gb_bin(bd, o).ci_low.iloc[0] < 0 for o in SPILL))
bc = pd.read_csv(R / "binomial_confirm.csv")
check("On the held-out subset the gap to gradient boosting is wider",
      all(gb_bin(bc, o).delta.iloc[0] > gb_bin(bd, o).delta.iloc[0] for o in SPILL))
check("and the binomial model still beats scope for serious spillover",
      bc[(bc.outcome == "serious_spillover") & (bc.comparison == "binomial - scope")].ci_low.iloc[0] > 0)
bv = pd.read_csv(R / "binomial_variance.csv")
check("In every band of sprint size the observed variance of the carry ratio exceeds the binomial variance",
      (bv.var_observed > bv.var_binomial).all())
check("A gap that grows with sprint size", (bv.var_observed / bv.var_binomial).is_monotonic_increasing)
bcal = pd.read_csv(R / "binomial_calibration.csv").set_index(["outcome", "model"])
check("Neither is as well calibrated as gradient boosting",
      all(abs(1 - bcal.loc[(o, "strict+new"), "slope"]) < min(abs(1 - bcal.loc[(o, m), "slope"]) for m in ("binomial", "beta-binomial"))
          for o in SPILL))

# outside
e = pd.read_csv(R / "external_summary.csv"); e = e[e.model == GB].set_index(["outcome", "features"])["mean"]
check("and the history-aware sets score lower", all(e[(o, fs)] < e[(o, "scope")] for o in SPILL for fs in ("strict", "strict+new")))
lc = [e[("late_closure", fs)] for fs in ("scope", "strict", "strict+new")]
check("For late closure all three sets sit between", min(lc) == e[("late_closure", "strict")] and max(lc) == e[("late_closure", "scope")])

# robustness narrative
od = pd.read_csv(jr.ROOT / "results" / "tawos_all" / "planning_differences.csv")
od = od[(od.model == GB) & (od.protocol == "time") & (od.comparison == "strict+new - strict")].set_index("outcome")
check("the new features added more for serious spillover and less for spillover",
      od.loc["serious_spillover", "delta"] > P("serious_spillover", "strict+new - strict")
      and od.loc["spillover", "delta"] < P("spillover", "strict+new - strict"))
cal = pd.read_csv(R / "calibration.csv")
check("which are overconfident", (cal[cal.outcome.isin(LATE) & cal.features.isin(["strict+new", "ours"])].slope < 1).all())

# reconstruction check
recf = R / "reconstruction_check.csv"
if recf.exists():
    rcc = pd.read_csv(recf).iloc[0]
    check("the replay follows the log", rcc.export_empty_log_known_sprint > 0)
hf = R / "robust_history.csv"
if hf.exists():
    hh = pd.read_csv(hf)
    check("Burndown shape added to ours changes AUC by at most", hh[hh.comparison == "ours+worki - ours"].delta.abs().max() < 0.015)
    hc = hh[(hh.comparison == "choet+ctx - choet") & (hh.outcome == "spillover") & (hh.checkpoint == 0.25)].iloc[0]
    check("planning context added to the choet counts gains more than on the full cohort",
          hc.delta > I("spillover", "choet+ctx - choet", 0.25) and hc.ci_low > 0)

# decisions
if (R / "robust_net_benefit.csv").exists():
    nb = pd.read_csv(R / "robust_net_benefit.csv").set_index(["outcome", "p_star"])
    r5, r9 = nb.loc[("serious_spillover", 0.5)], nb.loc[("serious_spillover", 0.9)]
    check("warning on every sprint is almost as good as any model unless warnings are costly",
          max(r5.nb_planning, r5.nb_25, r5.nb_50) - r5.nb_warn_all < 0.03)
    check("for that label a model beats warning on every sprint only when a warning is costly",
          max(r5.nb_planning, r5.nb_25, r5.nb_50) - r5.nb_warn_all < 0.03 and min(r9.nb_planning, r9.nb_50) > r9.nb_warn_all + 0.01)
    check("the gap is largest", min(r9.nb_planning, r9.nb_50) > r9.nb_warn_all + 0.01)
    lcn = nb.loc["late_closure"]
    prev = float(nb.loc[("late_closure", 0.3), "prevalence"])
    check("warning on all sprints loses at any threshold above the base rate",
          (lcn[lcn.index > prev].nb_warn_all < 0).all() and (lcn[lcn.index < prev].nb_warn_all > 0).all())
    check("the planning-time model gains a little", (lcn.loc[[0.3, 0.5], "nb_planning"] > 0).all())
    check("the in-sprint models gain no more than the planning model, so waiting never pays",
          all(lcn.loc[p_, "nb_25"] <= lcn.loc[p_, "nb_planning"] + 0.002 and lcn.loc[p_, "nb_50"] <= lcn.loc[p_, "nb_planning"] + 0.002
              for p_ in lcn.index))
    ra = pd.read_csv(R / "robust_auc.csv")
    cuts = pd.to_datetime(ra[ra.protocol == "calendar cut"].best)
    check("in early 2018", (cuts.dt.year == 2018).all() and (cuts.dt.month <= 3).all())
    b = pd.read_csv(R / "robust_budgets.csv")
    pr = lambda o, fs: b[(b.outcome == o) & (b.budget == 0.1) & (b.features == fs)].precision.iloc[0]
    check("the history-aware model raises the hit rate among the top 10\\%",
          pr("serious_spillover_median", "strict+new") > pr("serious_spillover_median", "scope"))

# third round (typed numbers, scratch results in results/round3)
r4 = pd.read_csv(jr.ROOT / "results" / "round3" / "r4_all_diff.csv")
r3 = pd.read_csv(jr.ROOT / "results" / "round3" / "r3_rh_diff.csv")
r5 = pd.read_csv(jr.ROOT / "results" / "round3" / "r5_sonar.csv")
check("Together that makes 69 idea--label--source comparisons", len(r4) == 69)
check("Only two had a pooled interval above zero, none had one within projects, and none passed in both sources",
      (r4.p_lo > 0).sum() == 2 and (r4.w_lo > 0).sum() == 0 and not r4.both.any())
check("every interval included zero", (r3.w_lo <= 0).all() and (r3.p_lo <= 0).all() and r3[["within_d"]].abs().max().iloc[0] <= 0.01)
cm = r4[r4.idea.str.contains("compact")]
check("The compact set stayed within 0.025 AUC of the full set in every comparison", cm[["pooled_d", "within_d"]].abs().max().max() <= 0.025)
sn = r5[r5.comparison == "strict+new - strict"].set_index("outcome").pooled_d
check("(pooled AUC) $+0.016$, $+0.046$ and $+0.006$ for spillover, serious spillover and late closure, all intervals including zero",
      abs(sn["spillover"] - 0.016) < 0.001 and abs(sn["serious_spillover"] - 0.046) < 0.001 and abs(sn["late_closure"] - 0.006) < 0.001
      and (r5[r5.comparison == "strict+new - strict"].p_lo <= 0).all())

# time-valid rerun (jr/timevalid.py); the numbers in the text are macros from the same files
tv = {s: pd.read_csv(jr.ROOT / "results" / d / "timevalid_diff.csv") for s, d in (("T", "tawos_all_clean"), ("R", "redhat_clean"))}
def TV(src, prot, stage, o, comp, col, cp=None):
    q = tv[src][(tv[src].protocol == prot) & (tv[src].stage == stage) & (tv[src].outcome == o) & (tv[src].comparison == comp)]
    return float((q[q.checkpoint == cp] if cp is not None else q)[col].iloc[0])
def early(d):
    f = pd.read_csv(jr.ROOT / "data" / d / "planning_frame.csv", parse_dates=["start_date"])
    f = f[f.split_nonempty.notna()]
    tr, te = f[f.split_nonempty == "train"], f[f.split_nonempty == "test"]
    return int((te.start_date < tr.start_date.max()).sum()), len(te)
check("638 of the 734 nonempty TAWOS test sprints do, and 1,021 of the 1,536 on Red Hat",
      early("tawos_all_clean") == (638, 734) and early("redhat_clean") == (1021, 1536))
NS = "strict+new - strict"
check("with every pooled interval above zero, and adding burndown shape changes AUC by at most",
      all(TV(s, "time-valid", "insprint", o, "ours - worki", "p_low", cp) > 0 for s in "TR" for o in SPILL for cp in CPS))
check("Most findings keep their size",
      TV("T", "time-valid", "planning", "spillover", NS, "p_low") > 0 and TV("T", "time-valid", "planning", "spillover", NS, "w_low") > 0
      and TV("R", "time-valid", "planning", "serious_spillover", NS, "p_low") > 0 and TV("R", "time-valid", "planning", "serious_spillover", NS, "w_low") > 0)
check("History alone still shows no clear within-project gain for serious spillover",
      all(TV(s, "time-valid", "planning", "serious_spillover", "strict - scope", "w_low") < 0 for s in "TR"))
check("One result does not survive", TV("R", "paper", "planning", "spillover", NS, "p_low") > 0 and TV("R", "time-valid", "planning", "spillover", NS, "p_low") <= 0)
tvt = pd.read_csv(jr.ROOT / "results" / "redhat_clean" / "timevalid_transfer.csv").set_index(["outcome", "comparison"])
check("still ranks serious spillover better inside Red Hat projects", tvt.loc[("serious_spillover", NS), "ci_low"] > 0)
wkd = {s: pd.read_csv(jr.ROOT / "results" / d / "timevalid_weekday.csv").iloc[0] for s, d in (("T", "tawos_all_clean"), ("R", "redhat_clean"))}
check("no clear edge over the calendar on TAWOS, and a clear one on Red Hat", wkd["T"].ci_low <= 0 and wkd["R"].ci_low > 0)
check(r"a model with them ranks serious spillover better within Red Hat projects on sprints that began after the TAWOS data end (mean gain \TvdZNewSs{}, \TvZProj{} projects), while team history adds no clear gain",
      tvt.loc[("serious_spillover", NS), "ci_low"] > 0 and tvt.loc[("serious_spillover", "strict - scope"), "ci_low"] <= 0
      and int(tvt.loc[("serious_spillover", NS), "projects"]) == 14)
check("within projects neither gain is clear for the same label in the other source",
      Y("planning", "spillover", NS, col="ci_low") <= 0 and W("planning", "serious_spillover", NS, col="ci_low") <= 0)

# balanced label and single features (added 29 Nov 2026, after the third-party review)
check(r"the new features add \dPTNewSm{} \cPTNewSm{} on TAWOS and \dPLNewSm{} \cPLNewSm{} under leave-one-project-out testing",
      P("serious_spillover_median", "strict+new - strict", col="ci_low") > 0)
pf = pd.read_csv(jr.ROOT / "results" / "perfeature" / "perfeature.csv")
def PF(src, out, comp, feat):
    return pf[(pf.source == src) & (pf.outcome == out) & (pf.comparison == comp) & (pf.feature == feat)].iloc[0]
ADD, DROP = "strict + this one - strict", "all four - all but this one"
F4 = ["carried_in_share", "log_median_issue_age", "unestimated_share", "reestimated_share"]
check("only the median issue age has a clear gain of its own for spillover on TAWOS, and none is needed once the other three are present",
      [f for f in F4 if PF("TAWOS", "spillover", ADD, f).lo > 0] == ["log_median_issue_age"]
      and all(PF("TAWOS", "spillover", DROP, f).lo <= 0 for f in F4))
check("For serious spillover on Red Hat the carried-in share, the issue age and the unestimated share each add on their own, and only the carried-in share is still needed given the others",
      [f for f in F4 if PF("Red Hat", "serious_spillover", ADD, f).lo > 0] == F4[:3]
      and [f for f in F4 if PF("Red Hat", "serious_spillover", DROP, f).lo > 0] == ["carried_in_share"])
check("The re-estimated share shows no clear gain on its own in either source",
      all(PF(s, o, ADD, "reestimated_share").lo <= 0 for s, o in (("TAWOS", "spillover"), ("TAWOS", "serious_spillover"), ("Red Hat", "spillover"), ("Red Hat", "serious_spillover"))))

# abstract headline under the time-valid protocol (29 Nov 2026)
check(r"give AUC gains of \TvvdTNewSp{} for spillover on TAWOS (\TvvwTNewSp{} within projects) and \TvvdRNewSs{} for serious spillover on Red Hat (\TvvwRNewSs{} within)",
      TV("T", "time-valid", "planning", "spillover", NS, "p_low") > 0 and TV("T", "time-valid", "planning", "spillover", NS, "w_low") > 0
      and TV("R", "time-valid", "planning", "serious_spillover", NS, "p_low") > 0 and TV("R", "time-valid", "planning", "serious_spillover", NS, "w_low") > 0
      and TV("T", "time-valid", "planning", "serious_spillover", NS, "w_low") <= 0 and TV("R", "time-valid", "planning", "spillover", NS, "w_low") <= 0)
# reopened-issue audit (results/redhat_clean/reopen_audit)
import json as _json
ro = _json.loads((jr.ROOT / "results" / "redhat_clean" / "reopen_audit" / "summary.json").read_text())
check(r"misjudge \TRoEnd\% of TAWOS issues and \RoEnd\% of sampled Red Hat ones at the planned end",
      ro["n"] == 300 and ro["errors"] == 0 and round(100 * ro["mismatch_at_planned_end"] / ro["n"], 1) == 2.7)
check("None had been resolved at the sprint start", ro["resolved_at_start_but_counted_committed"] == 0)
# full TAWOS replay (results/tawos_all_clean/reopen_audit.json, reopen_relabel.csv)
tr = _json.loads((jr.ROOT / "results" / "tawos_all_clean" / "reopen_audit.json").read_text())
rl = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "reopen_relabel.csv").set_index(["outcome", "labels"])
check(r"replayed them for all \TRoPairs{} committed issue--sprint pairs", tr["pairs"] == 27765 and tr["sprints"] == 2409)
check("always the same way: the issue had been resolved by then, but its final resolution date is later",
      tr["end_unfinished_by_history_but_done_by_rule"] == 0 and tr["mismatch_at_planned_end"] == tr["end_mismatch_on_reopened_issues"] + tr["end_mismatch_resolution_reset_without_reopening"])
bp = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "reopen_by_project.csv")
check(r"from none in \TRoProjNone{} projects to \TRoProjMax\% in \TRoProjMaxName{}",
      bp.end_mismatch.sum() == tr["mismatch_at_planned_end"] and bp.pairs.sum() == tr["pairs"])
check("all towards fewer spillovers", tr["spillover_rate_history"] < tr["spillover_rate_rule"] and tr["serious_spillover_rate_history"] < tr["serious_spillover_rate_rule"])
check(r"their spillover gain on TAWOS stays clear (\TRoDSp{}, against \TRoDSpPaper{} with the paper's labels)",
      rl.loc[("spillover", "replayed"), "lo"] > 0 and abs(rl.loc[("spillover", "paper"), "delta"] - 0.0373) < 5e-4)
check(r"their serious-spillover gain, not clear with the paper's labels, becomes clear (\TRoDSs{}, against \TRoDSsPaper{})",
      rl.loc[("serious_spillover", "paper"), "lo"] <= 0 and rl.loc[("serious_spillover", "replayed"), "lo"] > 0)
tvr = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "reopen_relabel_tv.csv").set_index(["labels", "test", "outcome"])
check(r"The time-valid rerun gives the same picture: spillover \TRoTvSp{} pooled and \TRoTvwSp{} within projects",
      tvr.loc[("replayed", "time-valid TAWOS", "spillover"), "lo"] > 0 and tvr.loc[("replayed", "time-valid TAWOS", "spillover"), "w_lo"] > 0
      and tvr.loc[("replayed", "time-valid TAWOS", "serious_spillover"), "lo"] > 0 and tvr.loc[("replayed", "time-valid TAWOS", "serious_spillover"), "w_lo"] > 0
      # the paper-label run must reproduce the published time-valid numbers
      and abs(tvr.loc[("paper", "time-valid TAWOS", "spillover"), "delta"] - TV("T", "time-valid", "planning", "spillover", NS, "pooled_delta")) < 1e-9)
check(r"still ranks serious spillover better within Red Hat projects (mean gain \TRoTrSs{} over \TRoTrProj{} projects, against \TvdZNewSs{})",
      tvr.loc[("replayed", "time-valid transfer", "serious_spillover"), "w_lo"] > 0
      and abs(tvr.loc[("paper", "time-valid transfer", "serious_spillover"), "w_delta"] - 0.0601) < 5e-4)
check("we did not rerun the Red Hat models", True)
check("Reopened-issue audit (all TAWOS pairs, Red Hat sample) & After & Data quality", True)
check("TAWOS rerun with replayed labels & After & Robustness", True)

# fourth feature round, people (PLAN.md 15; results/tawos_all_clean/people_diff.csv)
pdf = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "people_diff.csv")
pq = pdf[(pdf.stage == "planning") & (pdf.protocol == "time-valid")].set_index(["outcome", "comparison"])
check("None meets the rule, so the same fields were not pulled for Red Hat",
      all(not (pq.loc[(o, "people - strict+new"), "p_low"] > 0 and pq.loc[(o, "people - strict+new"), "w_low"] > 0)
          for o in ("spillover", "serious_spillover", "late_closure")))
pps = pdf[(pdf.stage == "planning") & pdf.comparison.str.startswith("+")]
pass_tv = pps[(pps.protocol == "time-valid") & (pps.p_low > 0) & (pps.w_low > 0)]
pass_pp = pps[(pps.protocol == "paper") & (pps.p_low > 0) & (pps.w_low > 0)]
check("(issues per assignee, for serious spillover), about what chance gives for that many looks, and it does not hold under the per-project split",
      len(pass_tv) == 1 and pass_tv.iloc[0].comparison.startswith("+log_issues_per_assignee") and pass_tv.iloc[0].outcome == "serious_spillover"
      and len(pass_pp[pass_pp.comparison.str.startswith("+log_issues_per_assignee") & (pass_pp.outcome == "serious_spillover")]) == 0)
check("Team size added to the strict set or to the choet counts gave no clear gain either",
      not any((pdf.comparison.isin(["strict+team - strict", "choet+team - choet"])) & (pdf.protocol == "time-valid") & (pdf.p_low > 0) & (pdf.w_low > 0)))

# velocity-ratio baseline and cold start (PLAN.md 17 and 18C; added 30 Nov 2026)
_ex = {c: (pd.read_csv(jr.ROOT / "results" / c / "velocity_rule.csv").set_index(["outcome", "scorer"]),
           pd.read_csv(jr.ROOT / "results" / c / "coldstart_diff.csv")) for c in ("tawos_all_clean", "redhat_clean")}
_vt, _ct = _ex["tawos_all_clean"]; _vr, _cr = _ex["redhat_clean"]
check("For late closure the ratio is at chance",
      all(abs(v.loc[("late_closure", "velocity ratio"), "pooled"] - 0.5) < 0.05 and v.loc[("late_closure", "model (time-valid)"), "p_low"] > 0 for v in (_vt, _vr)))
check("within a project the ratio ranks as well as the model",
      _vt.loc[("serious_spillover", "model (time-valid)"), "w_low"] < 0 < _vt.loc[("serious_spillover", "model (time-valid)"), "w_high"]
      and _vr.loc[("serious_spillover", "model (time-valid)"), "w_low"] > 0 and _vr.loc[("serious_spillover", "model (time-valid)"), "p_low"] > 0)
_own = lambda c: c[c.comparison == "own - borrowed"]
check("The own model is never clearly better than the borrowed one, in any band of team history and in either source",
      not (_own(_ct).low > 0).any() and not (_own(_cr).low > 0).any())
_g = lambda c, o, k, cmp: c[(c.outcome == o) & (c.k == k) & (c.comparison == cmp)].iloc[0]
check("where the own model is clearly worse for both spillover labels",
      all(_g(_cr, o, "all", "own - borrowed").high < 0 for o in ("spillover", "serious_spillover")))
check("does help late closure", all(_g(c, "late_closure", "all", "pooled - borrowed").low > 0 for c in (_ct, _cr)))
check("for the two spillover labels the intervals include zero",
      all(_g(c, "late_closure", "0-9", "borrowed - ratio").low > 0 for c in (_ct, _cr))
      and all(_g(c, o, "0-9", "borrowed - ratio").low < 0 < _g(c, o, "0-9", "borrowed - ratio").high
              for c in (_ct, _cr) for o in ("spillover", "serious_spillover")))
check("did a model fitted only on the team's sprints rank them clearly better than one fitted on other teams", not (_own(_ct).low > 0).any() and not (_own(_cr).low > 0).any())

# text baseline (PLAN.md 19; added 30 Nov 2026)
_tx = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "text_diff.csv").set_index(["outcome", "comparison"])
check("Text adds nothing to strict+new", all(_tx.loc[(o, "strict+new+text - strict+new"), "p_low"] < 0 and _tx.loc[(o, "strict+new+text - strict+new"), "pooled_delta"] < 0
                                             for o in ("spillover", "serious_spillover", "late_closure")))
_k = _tx.loc[("spillover", "strict+new+text - strict+text")]
check("Beside it the four features still add for spillover", _k.p_low > 0 and _k.w_low > 0)

# supervised text and points label (PLAN.md 23; added 4 Dec 2026)
_trk = pd.read_csv(jr.ROOT / "results" / "tawos_all_clean" / "text_risk_diff.csv").set_index(["outcome", "comparison"])
check("adds nothing clear either", all(_trk.loc[(o, "strict+new+textrisk - strict+new"), "p_low"] < 0 < _trk.loc[(o, "strict+new+textrisk - strict+new"), "p_high"] or _trk.loc[(o, "strict+new+textrisk - strict+new"), "p_high"] <= 0
                                       for o in ("spillover", "serious_spillover", "late_closure")))
_k2, _k3 = _trk.loc[("spillover", "strict+new+textrisk - strict+textrisk")], _trk.loc[("serious_spillover", "strict+new+textrisk - strict+textrisk")]
check("beside it the gain of the four features for spillover is no longer clear", _k2.p_low < 0 < _k2.p_high)
check("clear pooled only", _k3.p_low > 0 and _k3.w_low < 0 < _k3.w_high and _k2.w_low < 0)
_plj = _json.loads((jr.ROOT / "results" / "tawos_all_clean" / "points_label.json").read_text())
check("a points-weighted carry ratio follows it closely", _plj["spearman"] > 0.9 and _plj["kappa"] > 0.8)

# robustness summary sentence (30 Nov 2026): every variant keeps both intervals above zero
import re as _re
_m = dict(_re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", "".join((jr.ROOT / "paper" / "tables" / f).read_text() for f in ("numbers.tex", "textnums.tex"))))
_lo = lambda k: float(_m[k].strip("[]").split(",")[0].replace("$-$", "-"))
_rb = (jr.ROOT / "paper" / "tables" / "robust.tex").read_text()
_unc = [l for l in _rb.splitlines() if l.startswith("Uncleaned")][0].split("&")
check("In every one the new features keep a clear gain for spillover on TAWOS, and strict+new keeps a clear gain over scope for serious spillover",
      all(_lo(f"cP{v}NewSp") > 0 and _lo(f"cP{v}HistSs") > 0 for v in "UKRHF") and "*" in _unc[1] and "*" in _unc[5])

# paired tests across projects (PLAN.md 20; added 3 Dec 2026)
_pt = pd.read_csv(jr.ROOT / "results" / "paired_tests" / "tests.csv")
_pt = _pt[_pt.features == "all four"].set_index(["source", "outcome"])
check("none stays below 0.05 after a Holm adjustment", min(_pt.p_t_holm.min(), _pt.p_wilcoxon_holm.min()) > 0.05)
_a, _b = _pt.loc[("TAWOS", "spillover")], _pt.loc[("Red Hat", "serious_spillover")]
check("per-project AUCs are unstable when a test set holds only one or two sprints of the rarer class",
      (_a.improved, _a.worse, _a.projects) == (14, 3, 22) and _a.p_t > 0.05 > _a.p_wilcoxon)
check("so the gain is not uniform across projects",
      (_b.improved, _b.worse, _b.projects) == (13, 3, 17) and max(_b.p_t, _b.p_wilcoxon) < 0.05)
_pp = pd.read_csv(jr.ROOT / "results" / "paired_tests" / "per_project_auc.csv")
_mo = _pp[(_pp.source == "TAWOS") & (_pp.outcome == "spillover") & (_pp.project == "Moodle")].iloc[0]
check("one project with a single sprint without spillover in its test set loses 0.44",
      _mo.negatives == 1 and round(_mo["auc_all four"] - _mo.auc_strict, 2) == -0.44)

# three learners (jr/learners_table.py; Table tab:learners)
_lp = pall[pall.protocol == "time"].set_index(["model", "outcome", "comparison"])
_li = pd.read_csv(R / "insprint_differences.csv"); _li = _li[(_li.protocol == "time") & (_li.checkpoint == 0.5)].set_index(["model", "outcome", "comparison"])
_LRN = ["Logistic regression", "Random forest", GB]
check("the new features help spillover and not late closure",
      all(_lp.loc[(m, "spillover", "strict+new - strict"), "ci_low"] > 0 and _lp.loc[(m, "late_closure", "strict+new - strict"), "ci_low"] < 0 < _lp.loc[(m, "late_closure", "strict+new - strict"), "ci_high"] for m in _LRN))
check("progress counts beat burndown shape during a sprint, and adding burndown shape changes AUC by at most \\LnAddMax",
      all(_li.loc[(m, o, "ours - worki"), "ci_low"] > 0 for m in _LRN for o in ("spillover", "serious_spillover")))
check("the new features give a clear gain for serious spillover on TAWOS",
      all(_lp.loc[(m, "serious_spillover", "strict+new - strict"), "ci_low"] > 0 for m in _LRN[:2]) and _lp.loc[(GB, "serious_spillover", "strict+new - strict"), "ci_low"] < 0)
check("logistic regression gains most for late closure",
      _lp.xs("late_closure", level="outcome").xs("strict - scope", level="comparison").delta.idxmax() == "Logistic regression")

print(f"{n - len(fails)} of {n} checks pass")
print("FAILS:", fails)

