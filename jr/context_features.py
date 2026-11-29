"""Planning-context features at the sprint start (PLAN.md section 16, fifth feature round, added 29 Nov 2026).

Inputs (data_export/05_context_events.sql, no header), in data/raw/tawos_all/:
  tawos_context_log.csv        Issue_ID, field (fix version | planned end | rank | priority), From_String, To_String, time
  tawos_fix_version_final.csv  Issue_ID, number of fix versions at export
  tawos_activity_days.csv      Issue_ID, a day with any change or comment
and data/tawos_all_clean/issue_frame.csv (committed pairs, with issue age) and planning_frame.csv (start, length).

    python -m jr.context_features     writes data/tawos_all_clean/context_frame.csv and results/tawos_all_clean/context_coverage.json
"""
import json
from bisect import bisect_left, bisect_right
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "tawos_all"
DATA = ROOT / "data" / "tawos_all_clean"
C = ["fixversion_share", "target_by_end_share", "rerank_share_3d", "priority_change_share_14d", "stale_share_90d"]
DAY = 86_400 * 10**9


def _t(s):
    t = pd.to_datetime(s, errors="coerce")
    return t.where((t > pd.Timestamp("1990-01-01")) & (t < pd.Timestamp("2100-01-01")))


def main():
    log = pd.read_csv(RAW / "tawos_context_log.csv", header=None, names=["issue", "field", "frm", "to", "t"], dtype=str,
                      keep_default_na=False, escapechar="\\")
    log = log[pd.to_numeric(log.issue, errors="coerce").notna()].copy(); log["issue"] = log.issue.astype(int)
    log["t"] = _t(log.t); log = log.dropna(subset=["t"]); log["ns"] = log.t.dt.as_unit("ns").astype("int64")
    log = log.sort_values(["issue", "ns"])
    fv_final = pd.read_csv(RAW / "tawos_fix_version_final.csv", header=None, names=["issue", "n"]).set_index("issue").n.to_dict()
    act = pd.read_csv(RAW / "tawos_activity_days.csv", header=None, names=["issue", "d"])
    act["d"] = _t(act.d); act = act.dropna(subset=["d"]); act["ns"] = act.d.dt.as_unit("ns").astype("int64")
    days = {i: np.sort(g.ns.values) for i, g in act.groupby("issue")}

    def events(field):
        g = log[log.field == field]
        return {i: (list(x.ns), list(x.frm.str.strip()), list(x.to.str.strip())) for i, x in g.groupby("issue")}
    fv, pe, rk, pr = events("fix version"), events("planned end"), events("rank"), events("priority")

    def n_fixversions(i, t):
        n = fv_final.get(i, 0)
        if i in fv:
            ts, fr, to = fv[i]
            k = bisect_right(ts, t)
            for a, b in zip(fr[k:], to[k:]):   # undo the changes after t
                n += (1 if a else 0) - (1 if b else 0)
        return max(n, 0)

    def target_at(i, t):
        if i not in pe:
            return pd.NaT
        ts, fr, to = pe[i]
        k = bisect_right(ts, t)
        v = to[k - 1] if k else fr[0]
        return _t(pd.Series([v])).iloc[0] if v else pd.NaT

    def changed_within(ev, i, t, d):
        if i not in ev:
            return False
        ts = ev[i][0]
        return bisect_right(ts, t) > bisect_left(ts, t - d * DAY)

    f = pd.read_csv(DATA / "planning_frame.csv", parse_dates=["start_date"])
    sd = f.start_date.dt.tz_localize(None) if f.start_date.dt.tz is not None else f.start_date
    f["t0"] = sd.dt.as_unit("ns").astype("int64")
    f["end"] = (sd + pd.to_timedelta(f.sprint_length_days, unit="D")).dt.as_unit("ns").astype("int64")
    pairs = pd.read_csv(DATA / "issue_frame.csv")[["sprint_id", "issue", "age_days"]].merge(f[["sprint_id", "t0", "end"]], on="sprint_id")
    rows = []
    for r in pairs.itertuples():
        tgt = target_at(r.issue, r.t0)
        day0 = (r.t0 // DAY) * DAY   # activity is known by day: count only days before the start day
        dd = days.get(r.issue, np.array([], dtype="int64"))
        active = bisect_left(dd, day0) > bisect_left(dd, day0 - 90 * DAY)
        fresh = pd.notna(r.age_days) and r.age_days < 90
        rows.append((n_fixversions(r.issue, r.t0) > 0, pd.notna(tgt), bool(pd.notna(tgt) and tgt.value <= r.end),
                     changed_within(rk, r.issue, r.t0, 3), changed_within(pr, r.issue, r.t0, 14), not (active or fresh)))
    pairs[["fv", "has_tgt", "tgt_by_end", "rerank", "prio", "stale"]] = pd.DataFrame(rows, index=pairs.index)
    g = pairs.groupby("sprint_id")
    cf = pd.DataFrame({"fixversion_share": g.fv.mean(), "rerank_share_3d": g.rerank.mean(),
                       "priority_change_share_14d": g.prio.mean(), "stale_share_90d": g.stale.mean()})
    tg = pairs[pairs.has_tgt].groupby("sprint_id").tgt_by_end.mean()
    cf["target_by_end_share"] = tg.reindex(cf.index)
    cf = cf[C].reset_index()
    cf.to_csv(DATA / "context_frame.csv", index=False)
    cov = {"pairs": int(len(pairs)), "with_fix_version": int(pairs.fv.sum()), "with_target": int(pairs.has_tgt.sum()),
           "target_by_end": int(pairs.tgt_by_end.sum()), "reranked_3d": int(pairs.rerank.sum()),
           "priority_changed_14d": int(pairs.prio.sum()), "stale_90d": int(pairs.stale.sum()),
           "sprints": int(len(cf)), "sprints_with_target": int(cf.target_by_end_share.notna().sum()),
           "context_events": int(len(log))}
    (ROOT / "results" / "tawos_all_clean" / "context_coverage.json").write_text(json.dumps(cov, indent=2))
    print(json.dumps(cov, indent=2))


if __name__ == "__main__":
    main()
