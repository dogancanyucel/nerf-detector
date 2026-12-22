import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

import compare
import grade
import questions
import run

SCORES = Path(__file__).resolve().parent / "results" / "scores.csv"


class Client:
    """Stands in for anthropic.Anthropic(): answers right, except where told."""
    def __init__(self, wrong=(), stop="end_turn", model=None):
        self.messages, self.calls, self.wrong, self.stop, self.model = self, [], wrong, stop, model

    @contextlib.contextmanager
    def stream(self, **k):
        self.calls.append(k)
        q = next(q for q in questions.short_set() if q["q"] == k["messages"][0]["content"])
        n = q["answer"] + (q["id"] in self.wrong)
        m = NS(stop_reason=self.stop, model=self.model or k["model"], usage=NS(output_tokens=9),
               content=[NS(type="thinking"), NS(type="text", text=f"counting 1, 2\nANSWER: {n}")])
        yield NS(get_final_message=lambda: m)


def go(client, *args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return run.main(["--model", "m", "--runs", "2", *args], client, go.out)


class Tests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        go.out = Path(self.dir.name) / "mine.csv"

    def rows(self):
        return list(csv.DictReader(go.out.read_text().splitlines()))

    def test_questions_are_seeded_and_answered(self):
        self.assertEqual(questions.short_set(), questions.short_set())
        self.assertNotEqual(questions.short_set(), questions.short_set(seed=1))
        for q in questions.short_set() + questions.long_set(320):
            _, letter, _, text, _ = q["q"].split('"')
            self.assertEqual(sum(c == letter for c in text), q["answer"])
        self.assertEqual({len(q["q"].split('"')[3].split()) for q in questions.long_set(320)}, {320})

    def test_grade(self):
        q = {"answer": 12}
        for reply, ok in (("ANSWER: 12", True), ("ANSWER: 11\nANSWER: **12**", True), ("12 words\nANSWER: 11", False), ("so 12.", True),
                          ("ANSWER: twelve", False), ("", False), (None, False)):
            self.assertEqual(grade.right(q, reply), ok, reply)

    def test_nothing_is_sent_without_yes(self):
        c = Client()
        go(c)
        self.assertEqual((c.calls, go.out.exists()), ([], False))

    def test_a_run_is_written_and_not_asked_twice(self):
        c = Client(wrong=("short-003",))
        self.assertEqual(go(c, "--yes"), 0)
        self.assertEqual(len(self.rows()), 120)
        self.assertEqual({r["question"] for r in self.rows() if r["right"] == "0"}, {"short-003"})
        self.assertEqual(c.calls[0]["output_config"], {"effort": "high"})
        go(c, "--yes")
        self.assertEqual(len(c.calls), 120)
        go(c, "--yes", "--effort", "low")
        self.assertEqual(len(c.calls), 240)

    def test_no_answer_is_not_a_wrong_answer(self):
        for c in (Client(stop="refusal"), Client(stop="max_tokens"), Client(model="another")):
            self.assertEqual(go(c, "--yes"), 1)
            self.assertEqual(self.rows(), [])

    def test_published_scores(self):
        cells = compare.cells(csv.DictReader(SCORES.read_text().splitlines()))
        base = cells["claude-opus-5-5 high base short/public"]
        self.assertEqual((min(compare.runs(base)), max(compare.runs(base))), (91.7, 96.7))
        self.assertIn("DROP", compare.verdict(cells["claude-opus-5-5 low base short/public"], base))
        self.assertEqual(compare.verdict(cells["claude-opus-5-5 medium base short/public"], base), "inside the luck")
        haiku = cells["claude-haiku-5-5 high base short/public"]
        self.assertIn("DROP", compare.verdict(cells["claude-haiku-5-5 medium base short/public"], haiku))
        self.assertIn("too few", compare.verdict(base, cells["claude-sonnet-5-5 high base short/public"]))


if __name__ == "__main__":
    unittest.main()
