"""The questions: count one letter in a list of words. Made here with their answers, so a program can grade them.

The same seed gives the same questions on every machine. SEED is the set in results/scores.csv. For your own tracking pick
another seed and keep it to yourself: a public question set can end up in a model's training data.
"""
import random

WORDS = ["reengineered", "nevertheless", "independence", "mississippi", "bookkeeper", "strawberry", "committee",
         "embarrassment", "possessiveness", "assessment", "referee", "excellence", "parallelogram", "tennessee",
         "occurrence", "millennium", "unnecessary", "accommodation", "successfully", "bubblegum"]
SEED = 2028
LONG_SEED = 2029


def _ask(r, words):
    text = " ".join(r.choice(WORDS) for _ in range(words))
    letter = r.choice(sorted(set(text) - {" "}))
    return f'How many times does the letter "{letter}" appear in this text: "{text}"?', text.count(letter)


def short_set(seed=SEED, n=60):
    """16 to 26 words a question."""
    r = random.Random(seed)
    return [_row(f"short-{i:03d}", *_ask(r, r.randint(16, 26))) for i in range(n)]


def long_set(words, seed=LONG_SEED, n=60):
    """Exactly `words` words a question: when a model gets everything right, a drop has nowhere to show, so make it longer."""
    r = random.Random(seed * 1000 + words)
    return [_row(f"long{words}-{i:03d}", *_ask(r, words)) for i in range(n)]


def _row(name, question, answer):
    return {"id": name, "q": question, "answer": answer}
