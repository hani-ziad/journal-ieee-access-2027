"""Write paper/tables/reopennums.tex from results/redhat_clean/reopen_audit/summary.json (Red Hat reopened-issue audit, 29 Nov 2026).

    python -m jr.reopen_numbers
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    s = json.loads((ROOT / "results" / "redhat_clean" / "reopen_audit" / "summary.json").read_text())
    n = s["n"]
    lo, hi = s["wilson95_pct"]["end_mismatch"]
    m = {"RoN": f"{n}", "RoEnd": f"{100 * s['mismatch_at_planned_end'] / n:.1f}", "RoEndCI": f"{lo:.1f}--{hi:.1f}\\%",
         "RoMid": f"{100 * s['mismatch_at_midpoint'] / n:.1f}", "RoStart": f"{s['resolved_at_start_but_counted_committed']}",
         "RoFlipSp": f"{s['label_flips_pct']['spillover'][0]:.1f}", "RoFlipSs": f"{s['label_flips_pct']['serious_spillover'][0]:.0f}"}
    (ROOT / "paper" / "tables" / "reopennums.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))


if __name__ == "__main__":
    main()
