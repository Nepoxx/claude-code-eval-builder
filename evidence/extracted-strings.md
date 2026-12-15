# Where each fact came from

Target: `/opt/claude-code/bin/claude` — 305,488,744 bytes, ELF with `.bun_trim` / `.bun_aot` /
`.bun_builtins` sections (Bun single-file executable). Claude Code **2.1.347**
(`~/.claude/cache/changelog.md`). App JS is not in plaintext, but prompt/skill markdown and CLI
strings are.

## Method
- `grep -aob "<string>" binary` to locate, then `dd`/`python` range reads to dump.
- `/tmp/dumpreg.py <start> <end> [min-run]` — keeps printable runs ≥ N chars, joins with
  `<<<SEG>>>`, tags each with its byte offset.
- A prose filter (`[\x20-\x7e\n]{80,}` plus ≥8 spaces and >45% lowercase) produced an
  offset-indexed corpus (`/tmp/prose.txt`, 8,301 segments) for reading rather than guessing.
- Ground truth for the file formats came from **running the real CLI** in a scratch repo, not
  from strings: `init`, `init --add-cases -`, `show`, `show --json`, `find`, `find --resolve`.

## Key offsets
| String | Offset(s) |
|---|---|
| `Test code review on this repo` | 110008446 |
| `Test and tune code review, or a Claude Approvals classifier` | ~103054799, ~110008557 |
| `eval-builder` | 103054799, 109979686, 110002311, 110008557 |
| `claude code-review eval` | 100993553, 110697249 |
| `cases.yaml` / `config.yaml` | 109977923 / 110007704 (+ many) |
| `expected_findings` | 100293874, 109978181, 110756900 |
| `**Tune` (classifier skill section) | 100995023 |
| `codeReviewEval` | 1 occurrence |
| `REVIEW.md` | 30 occurrences (99938310, 100991601, 102309375, …) |
| `chance` / `Chance` | 99937051, 100995100–100996066, 107554761, … |

The permission pattern at 110697249 is a bash allow rule:
`claude code-review eval (\w+)<\w…`

## Skill body: what is and is not in this build
The **classifier** branch of the skill is present verbatim around offset ~100,986,276–101,000,000
(reproduced in `spec/04-prompts.md`), and refers back to sections named *Rules*, *Start* and
*Run*:

> Rules, Start and Run above were written for the code review eval, and hold here too.

The **code-review** branch itself is **not** in this build as plaintext: `**Tune`,
`the Chance line`, `gives the answer away` and `scored on its own word` each occur exactly
once — in the classifier section — and there is no second copy. Its `Rules`/`Start`/`Run` body
is therefore reconstructed in `skill/SKILL.md` from the CLI help, the validation messages, the
scoring strings and that classifier section.

## Ground truth run (scratch repo, 4 commits)
```
$ claude code-review eval init
Created config.yaml, cases.yaml, and .gitignore in <repo>/.claude/code-review/eval

$ claude code-review eval init --add-cases - <<EOF   # with title/description
stdin: unknown key: title, description. Check the spelling
No case was saved.

$ claude code-review eval init --add-cases - <<EOF   # code-review keys
Saved 1 case. The set now has 1 bug PR and 0 healthy PRs.
One run takes 3 reviews (1 PR, 3 runs each).

$ claude code-review eval init --add-cases -        # severity: nit only
stdin: case "pr-102": needs an important expected finding, or none at all to be a healthy PR

$ claude code-review eval init --add-cases -        # expected_findings omitted
stdin: case "pr-101-healthy": expected_findings must be a list. A classifier's case has
expected in its place

$ claude code-review eval init --add-cases -        # expected_findings: []
Saved 1 case. The set now has 1 bug PR and 1 healthy PR.
One run takes 6 reviews (2 PRs, 3 runs each).
```

Note the CLI **normalises and rewrites** `cases.yaml`, adding defaults:
`severity: important` and `failure_scenario: ""`, and quoting strings that need it.

`claude code-review eval find` and `find --resolve` are **hidden** — absent from `--help`,
but functional, and they emit JSON.

`claude eval`, `eval-builder`, `evals`, `review-eval`, `code-review-eval`, `review`, `cr` are
**not** subcommands: each falls through to the generic top-level usage. Only
`claude code-review eval` and `claude approvals eval` exist.
