"""Right or wrong, decided by a program. The model is asked to end with `ANSWER: <number>`; the last such line counts.
With no such line the reply's last number is its answer: a missing format is not a wrong count."""
import re

NUMBER = r"-?\d[\d,]*"


def answer(reply):
    lines = re.findall(r"ANSWER:\s*(.+)", reply or "", flags=re.I)
    found = re.findall(NUMBER, lines[-1])[:1] if lines else re.findall(NUMBER, reply or "")[-1:]
    return int(found[0].replace(",", "")) if found else None


def right(question, reply):
    return answer(reply) == question["answer"]
