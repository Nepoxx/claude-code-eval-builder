# `/eval-builder` — reverse engineering notes

Reverse-engineered from Claude Code **2.1.347** (`/opt/claude-code/bin/claude`, Bun-compiled,
305 MB) on 2026-12-15. Everything marked **[verified]** was read out of the binary or
produced by running the real CLI; **[inferred]** is a reasonable reconstruction.

## What it actually is

`/eval-builder` is **not** a runner. It is a *skill* (beta, paid plans) that drives a real,
undocumented CLI subcommand. Two siblings share one skill:

| Target | Eval folder | Runner |
|---|---|---|
| `/code-review` | `.claude/code-review/eval` | `claude code-review eval <verb>` |
| Claude Approvals classifiers (`.claude/classifiers/<name>/def.yml`) | `.claude/classifiers/<name>/eval` | `claude approvals eval <verb> <name>` |

Skill description **[verified]**:
> Test and tune code review, or a Claude Approvals classifier, on this repo's past.
> Use when the user asks how well either works on their code, or asks about its eval set,
> run, or result.

Changelog **[verified]**:
> Added `/eval-builder` (beta on paid Claude plans) to test `/code-review` on your past pull
> requests and see if a `REVIEW.md` change helps

### The loop it teaches
1. **Build** an eval set from the repo's own git history: past PRs that contained a bug,
   plus *healthy* PRs as controls. Cases record `base`/`head` SHAs and the findings a good
   review *should* have raised.
2. **Run** a reviewer (`/code-review`) `reps` times per case, in a sandbox, on the historical
   diff. A judge model maps each review's comments onto the expected findings.
3. **Score**: recall over expected findings, precision/noise over healthy PRs, both decided by
   majority across reps.
4. **Tune** `REVIEW.md` (the repo-local review instructions), then re-run and compare. Two runs
   with nothing changed establish a "Chance" line, so a small delta isn't mistaken for progress.

Key design idea worth stealing: the set is built from *the repo's own history*, cases are
discovered by walking reverts/fixes back to the change they revert (`find`), and a held-out
`split: test` subset keeps tuning from overfitting the cases you tuned on.

## Files here

- `spec/01-cli.md` — every subcommand and flag **[verified]**
- `spec/02-eval-format.md` — `config.yaml` / `cases.yaml` schema + validation rules **[verified]**
- `spec/03-scoring.md` — metrics, majority voting, chance, labels, test split
- `spec/04-prompts.md` — the reviewer harness prompt and judge contract (verbatim fragments)
- `spec/05-gates-and-safety.md` — sandbox, trust, cost, account gates
- `skill/SKILL.md` — a harness-portable rewrite of the skill, usable by any model
- `skill/references/*.md` — prompts to hand a model
- `skill/schemas/*.json` — JSON Schema for the two YAML files
- `portable/evalkit.py` — minimal reference runner (init/validate/find/score) with a
  pluggable model command, so any harness or model can drive it
- `evidence/extracted-strings.md` — where each fact came from

## Note on the skill body

The *classifier* branch of the skill is present in the binary as plain text and is
reproduced in `evidence/extracted-strings.md`. The **main** (code-review) branch — the
"Rules / Start / Run / Tune" sections the classifier text refers back to — is **not** present
in this build as plaintext; only its CLI, error strings and skill description are. `skill/SKILL.md`
is therefore a reconstruction from that evidence, not a verbatim copy.
