"""Write paper/tables/learners.tex and paper/tables/learnernums.tex: the main comparisons under all three learners.

Section III-C3 defines logistic regression, a random forest and gradient boosting; the paper's tables use gradient
boosting only. This table reports the other two from the TAWOS result files that already hold them (planning time:
results/tawos_all_clean/planning_differences.csv; in-sprint: insprint_differences.csv). Per-project time split,
pooled AUC, 95% project-level interval. The Red Hat replication was run with gradient boosting only.

    python -m jr.learners_table
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "tawos_all_clean"
LEARNERS = [("Logistic regression", "LR"), ("Random forest", "RF"), ("Gradient boosting", "GB")]
OUTS = ["spillover", "serious_spillover", "late_closure"]


def fmt(r):
    s = "0.000" if abs(r.delta) < 0.0005 else f"{r.delta:+.3f}".replace("-", "$-$")
    return s + ("$^{\\ast}$" if (r.ci_low > 0 or r.ci_high < 0) else "")


def main():
    p = pd.read_csv(RES / "planning_differences.csv")
    p = p[p.protocol == "time"]
    i = pd.read_csv(RES / "insprint_differences.csv")
    i = i[(i.protocol == "time") & (i.checkpoint == 0.5)]

    def get(d, model, comp, out):
        return d[(d.model == model) & (d.comparison == comp) & (d.outcome == out)].iloc[0]

    rows, macros = [], {}
    blocks = [("New features (strict+new $-$ strict)", p, "strict+new - strict", OUTS),
              ("History and project (strict $-$ scope)", p, "strict - scope", OUTS),
              ("Counts over burndown at 50\\% (ours $-$ worki)", i, "ours - worki", OUTS[:2]),
              ("Burndown added at 50\\% (ours+worki $-$ ours)", i, "ours+worki - ours", OUTS[:2])]
    for title, d, comp, outs in blocks:
        rows.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{{title}}}}} \\\\")
        for model, short in LEARNERS:
            cells = [fmt(get(d, model, comp, o)) if o in outs else "---" for o in OUTS]
            rows.append(f"\\quad {model} & " + " & ".join(cells) + r" \\")
    (ROOT / "paper" / "tables" / "learners.tex").write_text("\n".join(rows) + "\n")

    # text macros: new-feature gains for serious spillover, and the burndown range, per learner
    for model, short in LEARNERS:
        r = get(p, model, "strict+new - strict", "serious_spillover")
        macros[f"Ln{short}Ss"] = f"{r.delta:+.3f}".replace("-", "$-$")
        macros[f"Ln{short}SsCI"] = f"[{r.ci_low:+.3f}, {r.ci_high:+.3f}]".replace("-", "$-$")
        r = get(p, model, "strict+new - strict", "spillover")
        macros[f"Ln{short}Sp"] = f"{r.delta:+.3f}".replace("-", "$-$")
    add = i[(i.comparison == "ours+worki - ours") & i.outcome.isin(OUTS[:2])]
    macros["LnAddMax"] = f"{add.delta.abs().max():.3f}"
    (ROOT / "paper" / "tables" / "learnernums.tex").write_text(
        "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items()))
    print("wrote paper/tables/learners.tex and learnernums.tex")


if __name__ == "__main__":
    main()
