"""Write paper/tables/peoplenums.tex from results/tawos_all_clean/people_diff.csv (fourth feature round, people,
PLAN.md section 15, 29 Nov 2026). Time-valid protocol, as fixed in the plan.

    python -m jr.people_numbers
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    d = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "people_diff.csv")
    q = d[(d.stage == "planning") & (d.protocol == "time-valid")].set_index(["outcome", "comparison"])
    cov = json.loads((ROOT / "results" / "tawos_all_clean" / "people_coverage.json").read_text())
    num = lambda x: (f"{x:+.3f}").replace("-", "$-$")  # keeps the sign, so an interval ending just below zero reads $-$0.000
    iv = lambda lo, hi: f"[{num(lo)}, {num(hi)}]"
    m = {}
    for o, k in (("spillover", "Sp"), ("serious_spillover", "Ss"), ("late_closure", "Lc")):
        r = q.loc[(o, "people - strict+new")]
        m[f"PpD{k}"], m[f"PpC{k}"] = num(r.pooled_delta), iv(r.p_low, r.p_high)
        m[f"PpW{k}"], m[f"PpX{k}"] = num(r.within_delta), iv(r.w_low, r.w_high)
    m["PpPairs"] = f"{cov['pairs']:,}".replace(",", "{,}")
    m["PpUnassigned"] = f"{100 * cov['pairs_unassigned_at_start'] / cov['pairs']:.0f}"
    m["PpReplayed"] = f"{100 * cov['pairs_assignee_replayed'] / cov['pairs']:.0f}"
    singles = q[q.index.get_level_values(1).str.startswith("+")]
    passing = singles[(singles.p_low > 0) & (singles.w_low > 0)]
    m["PpSingles"] = f"{len(singles)}"; m["PpSinglesPass"] = f"{len(passing)}"
    (ROOT / "paper" / "tables" / "peoplenums.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))
    print(m, list(passing.index))


if __name__ == "__main__":
    main()
