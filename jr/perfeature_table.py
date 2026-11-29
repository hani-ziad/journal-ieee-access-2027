"""Write paper/tables/perfeature.tex from results/perfeature/perfeature.csv (exploratory, added after the full run).

    python -m jr.perfeature_table
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"carried_in_share": "Carried-in share", "log_median_issue_age": "Median issue age (log)",
         "unestimated_share": "Unestimated share", "reestimated_share": "Re-estimated share", "all four": "All four (planned)"}
COLS = [("TAWOS", "spillover"), ("Red Hat", "serious_spillover")]


def cell(d, src, out, comp, feat):
    r = d[(d.source == src) & (d.outcome == out) & (d.comparison == comp) & (d.feature == feat)].iloc[0]
    s = f"{r.delta:+.3f}".replace("-", "$-$")
    return s + ("$^{\\ast}$" if r.lo > 0 else "")


def main():
    d = pd.read_csv(ROOT / "results" / "perfeature" / "perfeature.csv")
    rows = []
    for f in ["carried_in_share", "log_median_issue_age", "unestimated_share", "reestimated_share"]:
        c = []
        for src, out in COLS:
            c += [cell(d, src, out, "strict + this one - strict", f), cell(d, src, out, "all four - all but this one", f)]
        rows.append(NAMES[f] + " & " + " & ".join(c) + r" \\")
    c = []
    for src, out in COLS:
        c += [cell(d, src, out, "all four new - strict", "all four"), "---"]
    rows.append(r"\midrule" + "\n" + NAMES["all four"] + " & " + " & ".join(c) + r" \\")
    (ROOT / "paper" / "tables" / "perfeature.tex").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
