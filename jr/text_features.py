"""Issue text as it stood at the sprint start (PLAN.md section 19, text baseline, added 30 Nov 2026).

Inputs (data_export/06_issue_text.sql, no header):
  data/raw/tawos_all/tawos_issue_text.csv   Issue_ID, title, description (first 2,000 characters), exported values
  data/raw/tawos_all/tawos_text_log.csv     Issue_ID, field (summary or description), from, to, time

Text at t0: the To value of the last change at or before t0; else the From value of the first later change; else the
exported value. Writes data/tawos_all_clean/issue_text_frame.csv (sprint_id, issue, text) and
results/tawos_all_clean/text_coverage.json.

    python -m jr.text_features
"""
import json
from bisect import bisect_right
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "tawos_all"
DATA = ROOT / "data" / "tawos_all_clean"


def main():
    final = pd.read_csv(RAW / "tawos_issue_text.csv", header=None, names=["issue", "title", "desc"], dtype=str, keep_default_na=False)
    final["issue"] = final.issue.astype(int); final = final.set_index("issue")
    log = pd.read_csv(RAW / "tawos_text_log.csv", header=None, names=["issue", "field", "frm", "to", "t"], dtype=str, keep_default_na=False)
    log["issue"] = log.issue.astype(int)
    t = pd.to_datetime(log.t, errors="coerce")
    log["t"] = t.where((t > pd.Timestamp("1990-01-01")) & (t < pd.Timestamp("2100-01-01"))).dt.as_unit("ns")
    log = log.dropna(subset=["t"]).sort_values(["issue", "t"])
    ev = {k: (list(g.t.astype("int64")), list(g.frm), list(g.to)) for k, g in log.groupby(["issue", "field"])}

    def at(issue, field, t0, fallback):
        if (issue, field) not in ev:
            return fallback, 0
        ts, fr, to = ev[(issue, field)]
        k = bisect_right(ts, t0)
        return (to[k - 1] if k else fr[0]), 1

    f = pd.read_csv(DATA / "planning_frame.csv", parse_dates=["start_date"])
    f["t0"] = f.start_date.dt.as_unit("ns").astype("int64")
    pairs = pd.read_csv(DATA / "issue_frame.csv")[["sprint_id", "issue"]].merge(f[["sprint_id", "t0"]], on="sprint_id")
    text, rep = [], 0
    for r in pairs.itertuples():
        ti, de = (final.at[r.issue, "title"], final.at[r.issue, "desc"]) if r.issue in final.index else ("", "")
        a, x = at(r.issue, "summary", r.t0, ti); b, y = at(r.issue, "description", r.t0, de)
        rep += int(x or y)
        text.append((a + " " + b[:2000]).strip())
    pairs["text"] = text
    pairs[["sprint_id", "issue", "text"]].to_csv(DATA / "issue_text_frame.csv", index=False)
    cov = {"pairs": len(pairs), "pairs_with_text": int((pairs.text.str.len() > 0).sum()), "pairs_text_replayed": rep,
           "issues": int(pairs.issue.nunique()), "text_changes": len(log), "median_characters": float(pairs.text.str.len().median())}
    (ROOT / "results" / "tawos_all_clean" / "text_coverage.json").write_text(json.dumps(cov, indent=2))
    print(cov)


if __name__ == "__main__":
    main()
