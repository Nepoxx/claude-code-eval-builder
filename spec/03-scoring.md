# Scoring, judging and tuning **[verified strings, semantics reconstructed]**

## Run mechanics
- `reps` reviews per case (default **3**). `reviews = cases × reps`.
- Each review runs Claude Code's own `/code-review` **in a separate context**, on the historical
  `base..head` diff, in a sandbox. `--sample n` reviews `n` cases, `n ≥ 6`, half healthy PRs,
  and picks the *same* ones while the set stays the same (so runs stay comparable).
- The reviewer sees the PR's **author, title, description, changed files and diff** — read for
  it, since the review "has no tools" in this harness.
- 4 reviews run at once by default; `show` estimates "allow 1 to 4 minutes".
- A case is scored if **more than half** of its reviews finished; a review that gave no valid
  answer counts as **wrong**.

## Metrics
| Metric | Definition |
|---|---|
| **Right / recall** | a finding counts as caught only if raised **as important** in more than half of the case's reviews |
| **Test noise** | important comments per review of a **healthy** PR |
| **Chance** | measured only from **two runs with nothing changed**; gives the band a real delta must exceed |
| **Labels** | `show --extras` lists important comments on healthy PRs with no label; `label real|not_worth_raising <ids>` removes false positives from noise |
| **Test cases** | cases with `split: test` are kept apart from tuning; their results stay hidden so tuning can't overfit them |

A finding is "not counted, because it is not important"; a catch "mostly as a nit" is recorded
separately from a clean catch.

## The judge
A second model call maps each review's comments onto expected findings and labels.
**[verified]** failure modes:
- `The judge's answer did not cover each expected finding or label once, or named a comment that doesn't exist.`
- `The judge's answer could not be read.`
- `The review had no comments.`

Judge caveats **[verified]**: on a small model "the judge can take a near miss for a catch, so
recall can read high"; the judge and the reviewer should run on the same model, and changing
`--model` makes a comparison **Unreliable by design**.

## Comparison verdicts (from the classifier skill, which mirrors the code-review one) **[verified]**
The run ends with a comparison. Copy it. If it says **Unreliable**, or Chance isn't measured,
conclude nothing. Else give a verdict by the first that fits:
- **Take back** if Right or One review fell by more than chance.
- **Not yet** if the test cases' total fell, even within chance.
- **Keep** if Right or One review rose by more than chance.
- **Not yet** otherwise: offer a repeat, or more cases.

Tuning cadence **[verified]**: from ~20 PRs on, after **two runs with nothing changed** (they
give the Chance line). Read a wrong case with `show <case>` beside `git diff <base> <head>`.
Suggest **one** change, for a pattern and never for one PR. Ask with the exact prompt
`[Apply and rerun] [Change it] [Not now]`. Edit only the tuning files, in the working copy, and
write nothing else outside `eval/`.

## `REVIEW.md`
`/code-review`'s prompt makes it follow a folder's `REVIEW.md`; a run tests **only the top one**.
`show --history` marks where settings, cases, or `REVIEW.md` changed, because such a change
makes a comparison unreliable. `show` also reports `REVIEW.md: none in this repo, so the reviews
ran without one`, and diffs it when it changed between runs. **This is the thing `/eval-builder`
exists to tune.**

## Cost model **[verified]**
Estimate is computed from the size of each diff at list price. `show` prints e.g.:
> At level high a review on claude-opus-5-5 costs about $0.25 to $1.50, by the size of the
> change and the repo. … Cost limit: $100.00 a run (run --max-cost changes it). A run doesn't
> start if even its lowest estimate is above it, and past it asks whether to go on, or stops
> where nobody can answer.

With a Claude subscription, eval runs count toward plan usage, then usage credits; dollar
amounts are what they'd cost at API prices. `--max-cost` above the session limit needs
usage credits enabled in `/model`.

## Resume
`run --continue` reviews only the cases the stopped run did not finish, redoing any of their
reviews that *had* finished. A partial run can't be compared. `--continue` is refused if the
sandbox/trust state changed, or if there is no stopped run.
