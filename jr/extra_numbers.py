"""Write paper/tables/extranums.tex: the velocity-ratio baseline (PLAN.md section 17) and the cold-start comparison
(section 18, part C), both sources, added 30 Nov 2026, and the paired tests across projects (section 20, 3 Dec 2026).
All after the main results.

    python -m jr.extra_numbers        (after jr.velocity_rule and jr.coldstart on both cohorts)
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COH = (("tawos_all_clean", "T"), ("redhat_clean", "R"))
OUT = (("spillover", "Sp"), ("serious_spillover", "Ss"), ("late_closure", "Lc"))
num = lambda x: f"{x:+.3f}".replace("-", "$-$")
iv = lambda lo, hi: f"[{num(lo)}, {num(hi)}]"


def main():
    m = {}
    for coh, c in COH:
        v = pd.read_csv(ROOT / "results" / coh / "velocity_rule.csv").set_index(["outcome", "scorer"])
        a = pd.read_csv(ROOT / "results" / coh / "coldstart_auc.csv").set_index(["outcome", "k"])
        d = pd.read_csv(ROOT / "results" / coh / "coldstart_diff.csv").set_index(["outcome", "k", "comparison"])
        for o, k in OUT:
            r, t = v.loc[(o, "velocity ratio")], v.loc[(o, "model (time-valid)")]
            m[f"VrA{c}{k}"], m[f"VrM{c}{k}"] = f"{r.pooled:.3f}", f"{t.pooled:.3f}"
            m[f"VrD{c}{k}"], m[f"VrC{c}{k}"] = num(t.minus_ratio), iv(t.p_low, t.p_high)
            m[f"VrW{c}{k}"], m[f"VrX{c}{k}"] = num(t.within_minus_ratio), iv(t.w_low, t.w_high)
            for tag, key in (("Own", (o, "all", "own - borrowed")), ("New", (o, "0-9", "borrowed - ratio")), ("Pool", (o, "all", "pooled - borrowed"))):
                x = d.loc[key]
                m[f"Cs{tag}D{c}{k}"], m[f"Cs{tag}C{c}{k}"] = num(x.delta), iv(x.low, x.high)
        m[f"VrN{c}"] = f"{int(v.loc[('spillover', 'velocity ratio')].n):,}".replace(",", "{,}")
        m[f"CsNewN{c}"] = f"{int(a.loc[('late_closure', '0-9')].n)}"
    x = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "text_diff.csv").set_index(["outcome", "comparison"])
    for o, k in OUT:
        for tag, cmp in (("Add", "strict+new+text - strict+new"), ("Keep", "strict+new+text - strict+text")):
            r = x.loc[(o, cmp)]
            m[f"Tx{tag}D{k}"], m[f"Tx{tag}C{k}"] = num(r.pooled_delta), iv(r.p_low, r.p_high)
            m[f"Tx{tag}W{k}"], m[f"Tx{tag}X{k}"] = num(r.within_delta), iv(r.w_low, r.w_high)
    import json
    cov = json.loads((ROOT / "results" / "tawos_all_clean" / "text_coverage.json").read_text())
    m["TxReplayed"] = f"{round(100 * cov['pairs_text_replayed'] / cov['pairs'])}"
    pt = pd.read_csv(ROOT / "results" / "paired_tests" / "tests.csv")  # PLAN.md section 20 (3 Dec 2026)
    pt = pt[pt.features == "all four"].set_index(["source", "outcome"])
    for src, c in (("TAWOS", "T"), ("Red Hat", "R")):
        for o, k in OUT:
            r = pt.loc[(src, o)]
            m[f"PtN{c}{k}"], m[f"PtD{c}{k}"] = f"{int(r.projects)}", num(r.mean_diff)
            m[f"PtT{c}{k}"], m[f"PtW{c}{k}"] = f"{r.p_t:.3f}", f"{r.p_wilcoxon:.3f}"
            m[f"PtUp{c}{k}"], m[f"PtDn{c}{k}"] = f"{int(r.improved)}", f"{int(r.worse)}"
    m["PtHolmMin"] = f"{min(pt.p_t_holm.min(), pt.p_wilcoxon_holm.min()):.2f}"
    pl = json.loads((ROOT / "results" / "tawos_all_clean" / "points_label.json").read_text())  # PLAN.md section 23b (4 Dec 2026)
    pd_ = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "points_label_diff.csv")
    pd_ = pd_[pd_.protocol == "time-valid"].set_index(["outcome", "comparison"])
    m["PlN"], m["PlAll"] = f"{pl['qualify']:,}".replace(",", "{,}"), f"{pl['nonempty']:,}".replace(",", "{,}")
    m["PlRho"], m["PlKappa"], m["PlAgree"] = f"{pl['spearman']:.2f}", f"{pl['kappa']:.2f}", f"{round(100 * pl['agree'])}"
    m["PlTest"] = f"{pl['serious_spillover_points_test']}"
    for tag, o in (("P", "serious_spillover_points"), ("C", "serious_spillover_count_same_sprints")):
        r = pd_.loc[(o, "strict+new - strict")]
        m[f"PlNewD{tag}"], m[f"PlNewC{tag}"] = num(r.pooled_delta), iv(r.p_low, r.p_high)
        m[f"PlNewW{tag}"], m[f"PlNewX{tag}"] = num(r.within_delta), iv(r.w_low, r.w_high)
    tr = ROOT / "results" / "tawos_all_clean" / "text_risk_diff.csv"  # PLAN.md section 23a (4 Dec 2026)
    x = pd.read_csv(tr).set_index(["outcome", "comparison"])
    for o, k in OUT:
        for tag, cmp in (("Add", "strict+new+textrisk - strict+new"), ("Keep", "strict+new+textrisk - strict+textrisk")):
            r = x.loc[(o, cmp)]
            m[f"Tr{tag}D{k}"], m[f"Tr{tag}C{k}"] = num(r.pooled_delta), iv(r.p_low, r.p_high)
            m[f"Tr{tag}W{k}"], m[f"Tr{tag}X{k}"] = num(r.within_delta), iv(r.w_low, r.w_high)
    (ROOT / "paper" / "tables" / "extranums.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))
    print(len(m), "macros")


if __name__ == "__main__":
    main()
