"""Ask a Claude model the questions through the Claude API and write one row an answer to results/mine.csv.

    ant auth login                                    # or set ANTHROPIC_API_KEY
    python3 run.py --model claude-opus-5-6 --runs 10  # shows how many calls it will make, and stops
    python3 run.py --model claude-opus-5-6 --runs 10 --yes

Every call is a fresh chat with no tools. Calls cost money: try --runs 1 first and look at your Console. A stopped run goes on
where it was. Replies are not kept, only whether each was right.
"""
import argparse
import csv
import datetime as dt
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import grade
import questions

SYSTEM = "You are a helpful assistant. Think step by step, then give the final answer on the last line as: ANSWER: <answer>"
FIELDS = ["date", "model", "effort", "label", "set", "run", "question", "right", "output_tokens"]
MINE = Path(__file__).resolve().parent / "results" / "mine.csv"


def ask(client, model, effort, system, question):
    """(right, output tokens), or (None, why) when there is no answer to grade. No fallback model on purpose: an answer from
    another model would be measured as this one's."""
    with client.messages.stream(model=model, max_tokens=64000, system=system, output_config={"effort": effort},
                                messages=[{"role": "user", "content": question["q"]}]) as stream:
        m = stream.get_final_message()
    if m.stop_reason != "end_turn":
        return None, m.stop_reason
    if m.model != model:
        return None, f"answered by {m.model}"
    return grade.right(question, "".join(b.text for b in m.content if b.type == "text")), m.usage.output_tokens


def key(row):
    return tuple(str(row[k]) for k in ("model", "effort", "label", "set", "run", "question"))


def todo(asked, rows, base, runs):
    """Every (question, run) with no row yet under the same model, effort, label and set."""
    have = {key(r) for r in rows}
    return [(q, n) for n in range(runs) for q in asked if key({**base, "run": n, "question": q["id"]}) not in have]


def main(argv=None, client=None, out=MINE):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="a full model id, never an alias: an alias moves to the next model")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--runs", type=int, default=3, help="passes over the 60 questions; ten or more for a band")
    ap.add_argument("--words", type=int, default=0, help="words a question, e.g. 320; 0 = the short set")
    ap.add_argument("--seed", type=int, help="your own question set; keep it private")
    ap.add_argument("--label", default="base", help="a name for what you changed, e.g. my-prompt")
    ap.add_argument("--system-file", type=Path, help="text put before the system prompt, to test what it costs")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--yes", action="store_true", help="really make the calls")
    a = ap.parse_args(argv)
    if a.system_file and a.label == "base":
        ap.error("--system-file changes the test: give it a --label")
    seed = {} if a.seed is None else {"seed": a.seed}
    asked = questions.long_set(a.words, **seed) if a.words else questions.short_set(**seed)
    base = {"model": a.model, "effort": a.effort, "label": a.label,
            "set": f"{a.words or 'short'}/{a.seed if a.seed is not None else 'public'}"}
    rows = list(csv.DictReader(out.read_text().splitlines())) if out.exists() else []
    jobs = todo(asked, rows, base, a.runs)
    print(f"{len(jobs)} calls to {a.model} at effort {a.effort}, set {base['set']}, label {a.label}")
    if not a.yes or not jobs:
        print("nothing sent" + ("" if a.yes else "; add --yes to send them"))
        return 0
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    system = (a.system_file.read_text() + "\n\n" if a.system_file else "") + SYSTEM
    lost, new = 0, not out.exists()
    out.parent.mkdir(exist_ok=True)
    pool = ThreadPoolExecutor(a.workers)
    try:
        with out.open("a", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            sent = {pool.submit(ask, client, a.model, a.effort, system, q): (q, n) for q, n in jobs}
            for done in as_completed(sent):
                (q, n), (ok, info) = sent[done], done.result()   # an API error stops the run; what is written stays
                if ok is None:
                    lost += 1
                    print(f"  no answer to {q['id']} run {n}: {info}", file=sys.stderr)
                    continue
                w.writerow({**base, "date": dt.date.today().isoformat(), "run": n, "question": q["id"], "right": int(ok), "output_tokens": info})
                f.flush()
    finally:
        pool.shutdown(cancel_futures=True)
    print(f"{len(jobs) - lost} answers in {out.name}" + (f", {lost} without an answer: run the same command again" if lost else ""))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
