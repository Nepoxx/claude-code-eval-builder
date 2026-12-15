# Eval set format — `config.yaml` + `cases.yaml` **[verified]**

Folder default: `.claude/code-review/eval` (code review) or
`.claude/classifiers/<name>/eval` (classifier). It **must be a folder of its own inside the
repo it tests**, outside `.git`, not a symlink, and not a link leading out of the repo.

## `config.yaml`

```yaml
version: 1               # format version
target: claude/code_review  # what the set tests
reps: 3                  # reviews per case
review:                  # passed to the reviewer
  level: high            # effort: medium, high, xhigh or max
  max_findings: default  # a number, all, or default for that level
```

Rules **[verified]**: `version` must be a whole number. `target` must be
`claude/code_review`, or `repo/` + the name of a classifier. `reps` a whole number above 0.
`review` must hold `level`, `max_findings` or both. `level` ∈ `medium|high|xhigh|max`.

For the classifier target, a `review:` block is replaced by classifier outputs; its
`config.yaml` also carries the classifier's `model`.

## `cases.yaml`

```yaml
cases:
  - name: pr-103                                   # unique
    base: 34db38b0d633d65d0f0f62670f1925098c88b32f  # full SHA, lower case
    head: 61a40502d63ef4527d9ea8271a6b835a2c83afe5  # full SHA, lower case
    expected_findings:
      - file: a.txt
        line: 2                       # optional line number
        severity: important           # important | nit  (default: important)
        summary: the loop bound is off by one and skips the last item
        failure_scenario: ""          # optional
    source: "PR 103, reverted in PR 4890"   # optional provenance
    # split: test                     # optional; held out from tuning
```

A **healthy PR** (control) is a case with `expected_findings: []` — the empty list is required;
omitting the key is an error. "About as many of each works best."

### Validation rules **[verified, verbatim messages]**

- `unknown key: <k>. Check the spelling` — `title` and `description` are **classifier-only**;
  the code-review target rejects them.
- `must be a list. A classifier's case has expected in its place` — `expected_findings`
- `must hold name, base, head and expected_findings`
- `must be a full commit SHA, in lower case` / `must be a full commit SHA, in quotes if it looks like a number`
- `must be at most 100 characters`; `must start with a letter or digit, then hold only letters, digits, dots, dashes or underscores` — `name`
- `another case has this name`
- `base and head are the same commit, so there is no change to review`
- `base is not an ancestor of head. Take base and head from "find --resolve".`
- `head holds more than one change.`
- `needs an important expected finding, or none at all to be a healthy PR` — a case with only
  `nit` findings is rejected
- `must hold file and summary` (expected finding) / `must hold answer, file and summary` (label)
- `must be a line number` / `must be a whole number from 1 to 20`
- `must be a word`; `must hold an output and its word`; `must be test, or left out` — `split`
- `leave labels out: delete the case's labels line and the lines under it, because labels come from "label" after a run`
- `leave split out: delete the case's split line, because the test cases are drawn by chance`
- `adds no new finding or source to the case with this base and head` / `changes nothing in the case with this base and head`
- `the set already has a case of this name`
- `has results` / `is the result of another run` / `is a link: replace it with a folder`
- `must hold keys and values, such as "version: "` / `must hold a list of cases under the key "cases"`

### Privacy rules from the skill **[verified]**
Name no person or customer in a case, and no amount or date from an incident — **the team
commits `cases.yaml`**. If a PR's title/description would give the answer away, save the case
with a `title`/`description` of its own (classifier target only), without those words.

## `.gitignore` (generated)
```
results/
*-evals.zip
```

## Refinement on re-add
Re-adding a case with the same `name`, `base`, `head` **merges**: it adds new findings/source
rather than replacing. To change a saved case, edit the file directly.
