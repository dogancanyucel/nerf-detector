# Nerf detector

Did the model get worse, or did you have a bad day? This asks a Claude model the same 60 questions many times, measures how far the
score moves when **nothing** changed, and calls a drop only when a new score falls out of that band.

It is the test from my video "Is AI Getting Dumber? I Asked Claude 4,260 Times" ([@dogancanyucel](https://www.youtube.com/@dogancanyucel)).

## What it can and cannot tell you

- It is **one task**: counting a letter in a list of words. It can find a drop. It does not rank models, and says nothing about how
  good they are at your work.
- It asks single questions in a fresh chat. It will miss a problem that only shows in long sessions.
- A model that gets everything right hides small drops. Use longer questions (`--words 320`).
- "Nothing changed" means nothing on my side. I cannot see what changes on the provider's side.

## Use it

Python 3.10 or later.

```bash
pip install -r requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart

python3 run.py --model claude-opus-5-6 --runs 10          # shows the number of calls, sends nothing
python3 run.py --model claude-opus-5-6 --runs 10 --yes    # your band: this costs money
```

Later, or with something changed, run it again under another label and compare:

```bash
python3 run.py --model claude-opus-5-6 --runs 3 --label january --yes
python3 compare.py results/mine.csv --base "claude-opus-5-6 high base short/public"
```

`--effort low` tests an effort level, `--system-file rules.md --label my-rules` tests what your own instructions cost. For tracking
over months use your own `--seed` and keep it private: public questions can end up in training data.

## My results

`results/scores.csv`: 7,140 answers from December 19 and 22, 2026, one row each, right or wrong. See them with
`python3 compare.py results/scores.csv`.

| Model | low | medium | high | max |
|---|---|---|---|---|
| Opus 5.5 | 86.1 | 95.6 | 95.0 (ten runs, 92 to 97) | 100 |
| Haiku 5.5 | 62.8 | 70.6 | 83.5 (ten runs, 78 to 92) | 100 |
| Sonnet 5.5 | 93.9 | 94.4 | 98.9 | 100 |
| Fable 5.2 | 96.1 | 97.2 | 99.4 | 100 |
| Opus 5.6 | 100 | 100 | 99.0 (ten runs, 98 to 100) | 100 |
| Sonnet 5.6 | 98.9 | 97.2 | 100 | 100 |

Percent right, 60 questions, three runs where not said. With 320 words a question, on high, ten runs: Opus 5.6 88 to 92, Sonnet 5.6
95 to 98.

- I ran these through Claude Code, one question a call, tools off. `run.py` uses the API instead, so your numbers can differ from
  mine: measure your own band, do not borrow this one.
- The runs of a cell came within hours. The band holds luck, not week-to-week change.
- The video counts 4,260 answers for December 19. 360 of them ran with my own private instruction files and are left out here,
  because nobody else could repeat them.
- `length-line` is Opus 5.5 with the sentence Anthropic added to Claude Code's instructions in April 2026 and took back
  ([postmortem](https://www.anthropic.com/engineering/april-23-postmortem)). `control-dec22` is Opus 5.5 asked again three days later.

The model's replies are not published and `run.py` does not keep them.

## How a drop is called

Ten or more unchanged runs make the band. A new cell is a drop only if every one of its runs is under the band's worst run **and** a
paired sign-flip test over the questions gives p < 0.05. Both, because the same 60 questions come back each run: a few hard ones must
not pass for many.

Not made with or paid for by Anthropic. Follow the [usage policy](https://www.anthropic.com/legal/aup) and the terms of your own
account: do not train models on the replies.

Tests: `python3 -m unittest`. MIT licence.
