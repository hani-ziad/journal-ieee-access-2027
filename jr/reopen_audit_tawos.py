"""Reopened-issue audit on the full TAWOS cohort (added 29 Nov 2026, after the second outside review).

Input: data/raw/tawos_all/tawos_resolution_log.csv, exported from the TAWOS MySQL database with
data_export/03_resolution_log.sql (no header: Issue_ID, Field, From_String, To_String, Creation_Date).
For every committed issue-sprint pair in data/tawos_all_clean/issue_frame.csv it replays the issue's
resolution events and compares the state at the sprint start, at 50% of the planned duration and at the
planned end with the rule the paper uses (the last resolution recorded at export). It then recomputes the
spillover and serious-spillover labels of every nonempty sprint from the replayed state.

Every mismatch at the planned end runs one way: the issue was resolved by then, but its final resolution
date is later, either because it was reopened (and resolved again) or because its resolution was set a
second time without being cleared, which moves the recorded date.

    python -m jr.reopen_audit_tawos      writes results/tawos_all_clean/reopen_audit.json and reopen_labels.csv
"""
import bisect
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    log = pd.read_csv(ROOT / "data" / "raw" / "tawos_all" / "tawos_resolution_log.csv", header=None,
                      names=["issue", "field", "frm", "to", "t"], dtype={"frm": str, "to": str}, keep_default_na=False)
    log = log[pd.to_numeric(log["issue"], errors="coerce").notna()].copy()  # drops a header row, if any
    log["issue"] = log["issue"].astype(int)
    log["t"] = pd.to_datetime(log["t"], errors="coerce")
    log = log.dropna(subset=["t"]).sort_values(["issue", "t"])
    log["state"] = (log["to"].str.strip() != "") & (log["to"].str.upper() != "NULL")
    ev = {k: (list(g["t"]), list(g["state"])) for k, g in log.groupby("issue")}

    def state_at(issue, t):
        if issue not in ev:
            return None
        ts, st = ev[issue]
        k = bisect.bisect_right(ts, t)
        return bool(st[k - 1]) if k else False

    def last_res(issue):
        """Final resolution time, as the paper's rule reads it (NaT if the issue ends unresolved)."""
        if issue not in ev:
            return None
        ts, st = ev[issue]
        return ts[-1] if st[-1] else pd.NaT

    f = pd.read_csv(ROOT / "data" / "tawos_all_clean" / "planning_frame.csv", parse_dates=["start_date"])
    f = f[f.nonempty]
    i = pd.read_csv(ROOT / "data" / "tawos_all_clean" / "issue_frame.csv").merge(
        f[["sprint_id", "project", "start_date", "sprint_length_days"]], on="sprint_id")
    i["start"] = i.start_date.dt.tz_localize(None) if i.start_date.dt.tz is not None else i.start_date
    i["end"] = i.start + pd.to_timedelta(i.sprint_length_days, unit="D")
    i["mid"] = i.start + pd.to_timedelta(i.sprint_length_days / 2, unit="D")
    has = i.issue.isin(ev.keys())
    rows = []
    for r in i.itertuples():
        if r.issue not in ev:
            rows.append((None, None, None, None, None)); continue
        lr = last_res(r.issue)
        rows.append((state_at(r.issue, r.start), state_at(r.issue, r.mid), bool(pd.notna(lr) and lr <= r.mid),
                     state_at(r.issue, r.end), any(not s for s in ev[r.issue][1])))
    i[["s0", "mid_h", "mid_rule", "end_h", "reopened"]] = pd.DataFrame(rows, index=i.index)
    a = i[has].copy()
    a["end_rule"] = a.done.astype(bool)
    a["end_h"] = a.end_h.astype(bool)
    # labels: replayed state where a history exists, the paper's rule elsewhere
    i["done_h"] = i.done.astype(bool)
    i.loc[has, "done_h"] = a.end_h
    (ROOT / "results" / "tawos_all_clean").mkdir(parents=True, exist_ok=True)
    i["end_mismatch"] = False
    i.loc[has, "end_mismatch"] = a.end_h != a.end_rule
    i.groupby("project").agg(pairs=("issue", "size"), end_mismatch=("end_mismatch", "sum")).to_csv(
        ROOT / "results" / "tawos_all_clean" / "reopen_by_project.csv")
    g = i.groupby("sprint_id").agg(n=("done", "size"), d_rule=("done", "sum"), d_h=("done_h", "sum"))
    sp_rule, sp_h = g.d_rule < g.n, g.d_h < g.n
    ss_rule, ss_h = (1 - g.d_rule / g.n) >= 0.30, (1 - g.d_h / g.n) >= 0.30
    pd.DataFrame({"sprint_id": g.index, "label_spillover_h": sp_h.astype(int).values,
                  "label_serious_spillover_h": ss_h.astype(int).values}).to_csv(
        ROOT / "results" / "tawos_all_clean" / "reopen_labels.csv", index=False)
    out = {
        "pairs": int(len(i)), "pairs_with_resolution_history": int(has.sum()),
        "resolved_at_start": int(a.s0.astype(bool).sum()),
        "mismatch_at_midpoint": int((a.mid_h.astype(bool) != a.mid_rule.astype(bool)).sum()),
        "mismatch_at_planned_end": int((a.end_h != a.end_rule).sum()),
        "end_done_by_history_but_unfinished_by_rule": int((a.end_h & ~a.end_rule).sum()),
        "end_unfinished_by_history_but_done_by_rule": int((~a.end_h & a.end_rule).sum()),
        "ever_reopened": int(a.reopened.astype(bool).sum()),
        "end_mismatch_on_reopened_issues": int(((a.end_h != a.end_rule) & a.reopened.astype(bool)).sum()),
        "end_mismatch_resolution_reset_without_reopening": int(((a.end_h != a.end_rule) & ~a.reopened.astype(bool)).sum()),
        "resolved_at_start_on_reopened_issues": int((a.s0.astype(bool) & a.reopened.astype(bool)).sum()),
        "sprints": int(len(g)),
        "spillover_label_changes": int((sp_rule != sp_h).sum()),
        "serious_spillover_label_changes": int((ss_rule != ss_h).sum()),
        "spillover_rate_rule": round(float(sp_rule.mean()), 4), "spillover_rate_history": round(float(sp_h.mean()), 4),
        "serious_spillover_rate_rule": round(float(ss_rule.mean()), 4), "serious_spillover_rate_history": round(float(ss_h.mean()), 4),
    }
    (ROOT / "results" / "tawos_all_clean" / "reopen_audit.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
