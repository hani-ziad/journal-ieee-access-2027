"""Split four result tables into the rows shown in the main text and the rows for the two further labels
(seriously late and scope churn), which the paper gives in the Appendix (30 Nov 2026). Run by jr.build_paper.

Reads paper/tables/<name>.tex, writes <name>_main.tex and <name>_extra.tex.
"""
import jr

NAMES = ("planning_auc", "insprint_auc", "fair", "transfer")
EXTRA = ("Seriously late", "Scope churn")


def main():
    for n in NAMES:
        keep, extra, cur = [], [], None
        for line in (jr.ROOT / "paper" / "tables" / f"{n}.tex").read_text().splitlines():
            if not line.strip():
                continue
            first = line.split("&")[0].strip()
            if first:
                cur = first
            (extra if cur in EXTRA else keep).append(line)
        assert keep and extra, n
        (jr.ROOT / "paper" / "tables" / f"{n}_main.tex").write_text("\n".join(keep) + "\n")
        (jr.ROOT / "paper" / "tables" / f"{n}_extra.tex").write_text("\n".join(extra) + "\n")


if __name__ == "__main__":
    main()
