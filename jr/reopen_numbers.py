"""Write paper/tables/reopennums.tex from the reopened-issue audits (29 Nov 2026): the Red Hat sample
(results/redhat_clean/reopen_audit/summary.json) and the full TAWOS replay (results/tawos_all_clean/
reopen_audit.json and reopen_relabel.csv, from jr.reopen_audit_tawos and jr.reopen_relabel_tawos).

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
    import pandas as pd
    t = json.loads((ROOT / "results" / "tawos_all_clean" / "reopen_audit.json").read_text())
    rl = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "reopen_relabel.csv").set_index(["outcome", "labels"])
    pct = lambda a, b, k=1: f"{100 * a / b:.{k}f}"
    num = lambda x, sign="": (f"{x:{sign}.3f}").replace("-", "$-$")
    iv = lambda r: f"{num(r.delta, '+')} [{num(r.lo, '+')}, {num(r.hi, '+')}]"
    m.update({"TRoPairs": f"{t['pairs']:,}".replace(",", "{,}"), "TRoEnd": pct(t["mismatch_at_planned_end"], t["pairs"]),
              "TRoReo": f"{t['end_mismatch_on_reopened_issues']}", "TRoReset": f"{t['end_mismatch_resolution_reset_without_reopening']}",
              "TRoMid": pct(t["mismatch_at_midpoint"], t["pairs"]), "TRoStart": pct(t["resolved_at_start"], t["pairs"]),
              "TRoSp": pct(t["spillover_label_changes"], t["sprints"]), "TRoSs": pct(t["serious_spillover_label_changes"], t["sprints"]),
              "TRoDSp": iv(rl.loc[("spillover", "replayed")]), "TRoDSpPaper": iv(rl.loc[("spillover", "paper")]),
              "TRoDSs": iv(rl.loc[("serious_spillover", "replayed")]), "TRoDSsPaper": iv(rl.loc[("serious_spillover", "paper")])})
    tv = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "reopen_relabel_tv.csv").set_index(["labels", "test", "outcome"])
    ivw = lambda r: f"{num(r.w_delta, '+')} [{num(r.w_lo, '+')}, {num(r.w_hi, '+')}]"
    for o, k in (("spillover", "Sp"), ("serious_spillover", "Ss")):
        r = tv.loc[("replayed", "time-valid TAWOS", o)]
        m[f"TRoTv{k}"] = iv(r.rename({"delta": "delta"}))
        m[f"TRoTvw{k}"] = ivw(r)
    r = tv.loc[("replayed", "time-valid transfer", "serious_spillover")]
    m["TRoTrSs"] = ivw(r); m["TRoTrProj"] = f"{int(r.projects)}"
    bp = pd.read_csv(ROOT / "results" / "tawos_all_clean" / "reopen_by_project.csv")
    bp["pct"] = 100 * bp.end_mismatch / bp.pairs
    top = bp.loc[bp.pct.idxmax()]
    m.update({"TRoProjNone": f"{int((bp.end_mismatch == 0).sum())}", "TRoProjMax": f"{top.pct:.0f}",
              "TRoProjMaxName": top.project})
    (ROOT / "paper" / "tables" / "reopennums.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in m.items()))


if __name__ == "__main__":
    main()
