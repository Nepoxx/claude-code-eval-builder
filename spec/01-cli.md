# CLI surface — `claude code-review eval` **[verified]**

Not listed in `claude --help` (hidden). Classifier sibling: `claude approvals eval <verb> <name>`.

```
claude code-review eval <init|find|run|show|label|export|help> [options]
claude approvals  eval <init|find|run|show|export|help> <classifier> [options]
```

Exit codes (`run`): `0` every case scored and saved · `1` unknown option/argument ·
`2` other failure · `130` after Ctrl+C.

## `init`
Set up the eval folder: `config.yaml`, an empty `cases.yaml`, and a `.gitignore`.

| Flag | Meaning |
|---|---|
| `--eval-dir <dir>` | default `.claude/code-review/eval` |
| `--add-cases <file>` | validate cases from a YAML file, or stdin with `-`, and add them to `cases.yaml`. A case whose `base`+`head` matches a saved one **adds its new findings** to it |

Output: `Saved 1 case. The set now has 1 bug PR and 0 healthy PRs.` /
`One run takes 3 reviews (1 PR, 3 runs each).`

## `find` — hidden (absent from `--help`)
Lists reverts and fixes in git history, each with the earlier changes it points back to.
Leaves out fixes a case already names as its source. Prints **JSON**.

| Flag | Meaning |
|---|---|
| `--resolve <ref...>` | print the `base`/`head` to review for each PR number, commit, or `FIRST..LAST` of a rebase merge, both ends included |
| `--trace <ref...>` | print the earlier changes each of these fixes points back to |
| `--controls-for <ref>` | print changes of about the same size and date as this one that no later revert or fix names (healthy-PR candidates). Those whose lines nobody changed since come first |
| `--branch <name>` | look on this branch instead of origin's default |
| `--path <path...>` | only changes to these exact paths from the repo top folder (list + `--controls-for`) |
| `--limit <n>` | print at most this many (list + `--controls-for`) |

`--resolve` shape:
```json
{"branch":"HEAD","warnings":[],"changes":[{"ref":"<sha>","ok":true,
  "value":{"base":"<sha>","head":"<sha>"}}]}
```
`find` (list) shape:
```json
{"branch":"HEAD","warnings":[],"candidates":[
  {"fix":{"base":"<sha>","head":"<sha>","style":"squash","pr":102,"carries":[],
          "subject":"fix: patch bug 2 (#102)","commits":["<sha>"]}, "...":"controls"}]}
```
`style` ∈ `squash` | merge | rebase-merge **[inferred]**.

## `run`
Review every case, score the comments, print results. **Each review is a paid model run.**

| Flag | Meaning |
|---|---|
| `--sample <n>` | review this many cases, **6 or more, half of them healthy PRs**; the same ones while the set stays the same |
| `--model <model>` | model for `/code-review` and the judge (default: your Claude Code model) |
| `--max-cost <dollars>` | cost limit in place of the one `show` prints. The run won't start if its lowest estimate is above it; past it, asks whether to go on, or stops where nobody can answer |
| `--continue` | if the last run stopped early, review only the cases it did not finish |
| `--prs` | above the totals, list how each PR did: caught or missed, quiet or noisy |
| `--eval-dir <dir>` | default `.claude/code-review/eval` |

## `show`
Print the eval set's size and the last whole run, or one case: `show <case>`.

| Flag | Meaning |
|---|---|
| `--json` | write to stdout as JSON. Use it alone or with `--run` |
| `--run <run>` | print this run instead (a name from `--history`) |
| `--history` | list the runs, marking where settings, cases, or `REVIEW.md` changed |
| `--compare` | compare the last whole run with the one before, or two you name: `--compare <run> <run>` |
| `--extras` | list the last whole run's **important** comments on healthy PRs that have no label yet |
| `--limit <n>` | with `--extras`: this many places at most (default 10) |
| `--model <model>` | model for `/code-review` and the judge |
| `--prs` | per-PR breakdown |

`show --json` shape **[verified]**:
```json
{"set":{"bugs":1,"controls":1,"test_cases":0,"reps":3,"reviews":6,
        "text":"6 reviews (2 PRs, 3 runs each)"},
 "sample":null,
 "cases":[{"name":"pr-103","kind":"bug","source":"PR 103, reverted in PR 104",
           "expected_findings":[{"file":"a.txt","summary":"..."}]}],
 "last_run":null,"later_run":null,"unreadable_runs":[]}
```
`kind` ∈ `bug` | `control` **[inferred]**; `controls` in `set` counts healthy PRs.

## `label <answer> <ids...>`
Save your answer on comments of **one** case that `show --extras` lists. No model runs.
`<answer>` ∈ `real` | `not_worth_raising`. Ids change with each run. A label's change counts
from the next run on. One label is for one case.

## `export`
Zip `config.yaml` and `cases.yaml`, without results, as `<repo>-evals.zip` in the eval folder.
