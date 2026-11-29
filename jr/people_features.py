"""People features at the sprint start (PLAN.md section 15, fourth feature round, added 29 Nov 2026).

Inputs (exported with data_export/04_people_events.sql, no header):
  data/raw/tawos_all/tawos_assignee_log.csv     Issue_ID, From_Value, To_Value, From_String, To_String, Creation_Date
  data/raw/tawos_all/tawos_change_authors.csv   Issue_ID, Author_ID, first change by that person
  data/raw/tawos_all/tawos_comment_authors.csv  Issue_ID, Author_ID, first comment by that person
  data/raw/tawos_all/tawos_issue.csv            final Assignee_ID (fallback for issues with no assignee change)
  data/tawos_all_clean/issue_frame.csv          committed issue-sprint pairs at the sprint start
  data/tawos_all_clean/planning_frame.csv       sprint start dates and projects

Assignee at the start t0: the To value of the last assignee change at or before t0; if there is none, the From
value of the first change after t0; if the issue has no assignee change, its final assignee. The change log
uses TAWOS user ids, as the issue table does; "<UNKNOWN_USER>" counts as an assignee.

    python -m jr.people_features      writes data/tawos_all_clean/people_frame.csv and results/tawos_all_clean/people_coverage.json
"""
import json
from bisect import bisect_left, bisect_right
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "tawos_all"
DATA = ROOT / "data" / "tawos_all_clean"
P = ["unassigned_share", "log_issues_per_assignee", "top_assignee_share", "median_people_per_issue", "new_assignee_share"]


def _read(name, cols):
    d = pd.read_csv(RAW / name, header=None, names=cols, dtype=str, keep_default_na=False, na_values=[], escapechar="\\")
    d = d[pd.to_numeric(d[cols[0]], errors="coerce").notna()].copy()
    d[cols[0]] = d[cols[0]].astype(int)
    t = pd.to_datetime(d[cols[-1]], errors="coerce")
    t = t.where((t > pd.Timestamp("1990-01-01")) & (t < pd.Timestamp("2100-01-01")))  # a few rows carry broken years
    d[cols[-1]] = t.dt.as_unit("ns")
    return d.dropna(subset=[cols[-1]])


def _blank(v):
    v = (v or "").strip()
    return "" if v.upper() in ("", "NULL", "-1") else v


def main():
    alog = _read("tawos_assignee_log.csv", ["issue", "frm", "to", "frm_s", "to_s", "t"]).sort_values(["issue", "t"])
    alog["frm"] = alog.frm.map(_blank); alog["to"] = alog.to.map(_blank)
    iss = pd.read_csv(RAW / "tawos_issue.csv", usecols=["ID", "Assignee_ID"], na_values=["NULL"], low_memory=False)
    final = {int(r.ID): (str(int(r.Assignee_ID)) if pd.notna(r.Assignee_ID) else "") for r in iss.itertuples()}

    # map change-log keys to TAWOS user ids: last change of an issue vs its final assignee
    last = alog.groupby("issue").tail(1)
    pairs = [(k, final.get(i, "")) for i, k in zip(last.issue, last.to) if k and final.get(i, "")]
    key2id = pd.Series([b for _, b in pairs], index=[a for a, _ in pairs]).groupby(level=0).agg(lambda s: s.value_counts().index[0]).to_dict()
    agree = np.mean([key2id.get(a) == b for a, b in pairs]) if pairs else float("nan")
    # The log turned out to use TAWOS user ids already (same as issue.Assignee_ID; the last change agrees with the
    # final assignee for most issues, see people_coverage.json), so ids are used as they are. Logged in PLAN.md 15.
    norm = lambda k: k

    ev = {i: (list(g.t.astype("int64")), [norm(x) for x in g.frm], [norm(x) for x in g.to]) for i, g in alog.groupby("issue")}

    def assignee_at(issue, t):
        if issue not in ev:
            return final.get(issue, ""), "fallback"
        ts, fr, to = ev[issue]
        k = bisect_right(ts, t)
        return (to[k - 1] if k else fr[0]), "replayed"

    # people who touched an issue: first change or first comment per person
    ca = _read("tawos_change_authors.csv", ["issue", "author", "t"])
    cm = _read("tawos_comment_authors.csv", ["issue", "author", "t"])
    touch = pd.concat([ca, cm]).groupby(["issue", "author"]).t.min().reset_index().sort_values(["issue", "t"])
    first = {i: list(g.t.astype("int64")) for i, g in touch.groupby("issue")}

    def people_before(issue, t):
        return bisect_left(first.get(issue, []), t)

    f = pd.read_csv(DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["t0"] = f.start_date.dt.tz_localize(None).dt.as_unit("ns").astype("int64") if f.start_date.dt.tz is not None \
        else f.start_date.dt.as_unit("ns").astype("int64")
    pairs_df = pd.read_csv(DATA / "issue_frame.csv")[["sprint_id", "issue"]].merge(f[["sprint_id", "t0"]], on="sprint_id")
    a, src, ppl = [], [], []
    for r in pairs_df.itertuples():
        x, s = assignee_at(r.issue, r.t0)
        a.append(x); src.append(s); ppl.append(people_before(r.issue, r.t0))
    pairs_df["assignee"], pairs_df["source"], pairs_df["people"] = a, src, ppl

    rows = {}
    for sid, g in pairs_df.groupby("sprint_id"):
        n = len(g); who = g.assignee[g.assignee != ""]
        k = who.nunique()
        rows[sid] = dict(unassigned_share=1 - len(who) / n, log_issues_per_assignee=float(np.log1p(n / max(1, k))),
                         top_assignee_share=(who.value_counts().iloc[0] / n) if k else 0.0,
                         median_people_per_issue=float(g.people.median()), team_size=int(k), _who=set(who))
    pf = f[["sprint_id", "project", "start_date"]].copy()
    for c in P[:-1] + ["team_size"]:
        pf[c] = pf.sprint_id.map(lambda s, c=c: rows[s][c] if s in rows else np.nan)
    # P5: share of this sprint's assignees who held no committed issue at the start of the previous sprint
    pf = pf.sort_values(["project", "start_date", "sprint_id"])
    new = {}
    for _, g in pf.groupby("project"):
        prev = None
        for sid in g.sprint_id:
            cur = rows[sid]["_who"] if sid in rows else None
            new[sid] = (len(cur - prev) / len(cur)) if (cur and prev is not None) else np.nan
            prev = cur if cur is not None else set()
    pf["new_assignee_share"] = pf.sprint_id.map(new)
    pf.drop(columns=["start_date"]).sort_values("sprint_id").to_csv(DATA / "people_frame.csv", index=False)

    cov = {"pairs": int(len(pairs_df)), "pairs_assignee_replayed": int((pairs_df.source == "replayed").sum()),
           "pairs_assignee_fallback": int((pairs_df.source == "fallback").sum()),
           "pairs_unassigned_at_start": int((pairs_df.assignee == "").sum()),
           "log_keys_mapped_to_user_ids": len(key2id), "log_key_mapping_agreement": round(float(agree), 4),
           "assignee_changes": int(len(alog)), "change_author_rows": int(len(ca)), "comment_author_rows": int(len(cm)),
           "pairs_with_people_before_start": int((pairs_df.people > 0).sum()),
           "sprints_with_features": len(rows)}
    (ROOT / "results" / "tawos_all_clean").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "tawos_all_clean" / "people_coverage.json").write_text(json.dumps(cov, indent=2))
    print(json.dumps(cov, indent=2))


if __name__ == "__main__":
    main()
