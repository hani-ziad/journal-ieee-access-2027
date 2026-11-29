"""Write paper/tables/extranums.tex: the velocity-ratio baseline (PLAN.md section 17) and the cold-start comparison
(section 18, part C), both sources. Added 30 Nov 2026, after the main results.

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
    (ROOT / "paper" / "tables" / "extranums.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))
    print(len(m), "macros")


if __name__ == "__main__":
    main()
