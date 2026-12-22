"""Luck or a real drop? Reads the rows of run.py (or results/scores.csv) and sets a model's cells against its own base cell.

    python3 compare.py results/scores.csv
    python3 compare.py results/scores.csv --base "claude-haiku-5-5 high base short/public"

A cell is one model, effort, label and question set. The band of a cell is its worst to best run with nothing changed. A cell is
called a drop only when every one of its runs lands under the base's worst run and the paired p is under 0.05.
"""
import argparse
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path


def cells(rows):
    out = defaultdict(list)
    for r in rows:
        out[" ".join((r["model"], r["effort"], r["label"], r["set"]))].append((r["question"], int(r["run"]), int(r["right"])))
    return dict(out)


def runs(cell):
    """Percent right of each finished pass; a pass that lacks questions would be another test."""
    by = defaultdict(list)
    for _, n, ok in cell:
        by[n].append(ok)
    full = max(map(len, by.values()))
    return [round(100 * sum(v) / len(v), 1) for _, v in sorted(by.items()) if len(v) == full]


def paired(cell, base, n=20000, seed=3):
    """One-sided sign-flip test on each question's own change. The same questions come back every run, so answers are not
    independent: a few hard questions must not pass for many."""
    def share(rows):
        by = defaultdict(list)
        for q, _, ok in rows:
            by[q].append(ok)
        return {q: sum(v) / len(v) for q, v in by.items()}
    a, b = share(cell), share(base)
    d = [a[q] - b[q] for q in sorted(a) if q in b and a[q] != b[q]]
    if not d:
        return 1.0
    r, seen = random.Random(seed), sum(d)
    return (1 + sum(sum(x * r.choice((1, -1)) for x in d) <= seen + 1e-9 for _ in range(n))) / (n + 1)


def verdict(cell, base):
    low = min(runs(base))
    if len(runs(base)) < 10:
        return "too few base runs for a band (10 or more)"
    if max(runs(cell)) < low and paired(cell, base) < 0.05:
        return "DROP: every run under the band"
    return "under the band in part: run more" if min(runs(cell)) < low else "inside the luck"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--base", help='a cell name as printed, e.g. "claude-opus-5-5 high base short/public"')
    a = ap.parse_args(argv)
    all_cells = cells(csv.DictReader(a.file.read_text().splitlines()))
    if a.base and a.base not in all_cells:
        ap.error("no such cell; run without --base to see the names")
    for name, cell in sorted(all_cells.items()):
        r = runs(cell)
        line = f"{name:48} {100 * sum(ok for *_, ok in cell) / len(cell):5.1f} %  {len(r):2} runs, {min(r)} to {max(r)}"
        if a.base and name != a.base and all(name.split()[i] == a.base.split()[i] for i in (0, -1)):   # same model, same questions
            line += f"  p {paired(cell, all_cells[a.base]):.4f}  {verdict(cell, all_cells[a.base])}"
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
