---
name: eval-builder
description: Test and tune code review, or an approvals classifier, on this repo's past pull requests. Use when the user asks how well their reviewer works on their code, or asks about its eval set, run, or result. Also use when they want to know whether editing REVIEW.md helped.
---

# Build and tune a code-review eval from this repo's history

You are helping the user measure **their own reviewer** on **their own past bugs**, then tune it.
The point is not "the review looks good"; it is "did a specific change to `REVIEW.md` move a
number that chance can't explain".

Upstream this is Claude Code's `/eval-builder`, which drives `claude code-review eval`.
Portably, the same loop works with any reviewer and any model — see `portable/evalkit.py`.

## Rules

1. **The answers are the user's.** Propose expected findings; never write them silently. Show a
   table and ask `[Save] [Change something]`, naming each PR with its proposed answer.
2. **Never derive the expected answer by running the reviewer.** It would be scored on its own
   word. Derive it from evidence about what people actually did: a revert, a fix, an incident,
   who had to look.
3. **Take `base`/`head` only from the resolver** (`find --resolve` upstream). Never guess SHAs
   and never hand-pick a range that might span several pull requests.
4. **One change per tune.** Suggest one edit to `REVIEW.md`, for a *pattern*, never for one PR.
5. **Write nothing outside `eval/`** except the single tuning file the user approved.
6. **No delta without a chance band.** Two runs with nothing changed first. Until then, conclude
   nothing from a difference.
7. **Privacy.** The team commits `cases.yaml`. Name no person or customer, and no amount or date
   from an incident.

## Start

Say, in two or three plain lines above the first table: what the eval folder is, what each review
gets (author, title, description, changed files, diff — read for it, no tools), and what is
*not* tested (integration, runtime behaviour, anything outside the diff).

Check the state first:

```sh
claude code-review eval show            # set size, last whole run, cost estimate
claude code-review eval show --json     # machine-readable
```

- No eval folder → `claude code-review eval init`.
- Set has cases but no runs → go to **First run**.
- Runs exist → go to **Tune**.

## Build the set

1. **Find candidates.** List reverts and fixes in history, each with the change it points back to:

   ```sh
   claude code-review eval find --limit 20
   claude code-review eval find --resolve <PR number | commit | FIRST..LAST>
   ```

   `--controls-for <ref>` gives healthy-PR candidates of similar size and date.
   Aim for **about as many healthy PRs as bug PRs** — that balance is what makes the noise
   figure mean anything. Start with ~10 bug PRs; from 20 PRs on, tuning becomes meaningful.

2. **Propose expected findings** per bug PR, strongest evidence first. Each is
   `{file, line?, severity, summary, failure_scenario?}`. Only `important` findings count;
   a case with no important finding must be recorded as a healthy PR instead
   (`expected_findings: []`).

3. **Show the table and ask.** One row per PR: PR number, title, proposed findings, why in a few
   words, source. Then ask `[Save] [Change something]` in one line, naming each PR with its
   answer. Apply the edits the user asks for and ask again.

4. **Save.**

   ```sh
   claude code-review eval init --add-cases - <<'EOF'
   cases:
     - name: pr-4812
       base: <full sha>
       head: <full sha>
       expected_findings:
         - file: src/app.py
           line: 88
           severity: important
           summary: the loop bound skips the last item
       source: "PR 4812, reverted in PR 4890"
   EOF
   ```

## First run

```sh
claude code-review eval run            # every case
claude code-review eval run --sample 6 --prs
```

Report the totals, then the per-PR lines. Do not interpret a single run.

## Grow and label

- `show --extras` lists important comments on **healthy** PRs that have no label yet. Ask the
  user which are real problems vs `not_worth_raising`, then:

  ```sh
  claude code-review eval label not_worth_raising <id> <id>
  ```

  Labels change the score **from the next run on**. Ids change every run, so re-check.
- Once the set is large enough, hold part of it out: mark cases `split: test`. Their results stay
  hidden so tuning cannot overfit them.

## Tune

Only after **two runs with nothing changed** (they give the Chance line) and from ~20 PRs on:

1. Read a wrong case: `claude code-review eval show <case>` beside `git diff <base> <head>`.
2. Diagnose which of: the rubric is silent or unclear; the rubric says otherwise; the reviews
   disagree; the expected answer is wrong (then offer to change the case).
3. Propose **one** change to `REVIEW.md` for a pattern. Ask with exactly:
   `[Apply and rerun] [Change it] [Not now]`.
4. Re-run, then compare:

   ```sh
   claude code-review eval show --compare
   ```

   Copy the comparison. If it says **Unreliable**, or Chance isn't measured, conclude nothing —
   a changed model or Claude Code version makes it Unreliable by design.
5. Verdict, by the first that fits:
   - **Take back** if Right or noise-per-healthy-PR fell by more than chance.
   - **Not yet** if the held-out test cases' total fell, even within chance.
   - **Keep** if Right rose, or noise fell, by more than chance.
   - **Not yet** otherwise: offer a repeat, or more cases.

## Classifier variant

For a Claude Approvals classifier (`.claude/classifiers/<name>/def.yml`), the commands are
`claude approvals eval <verb> <name>`, with no `--eval-dir`. Cases use
`expected: { risk: high }` instead of `expected_findings`, and are compared **exactly** — no
judge, no extras, no labels. Aim for 3 PRs per output word the rules read.
