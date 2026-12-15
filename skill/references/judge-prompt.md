# The judge

Upstream the judge is a **model call**, not code: it maps the reviewer's free-text comments onto
the case's expected findings, and marks which important comments on healthy PRs are genuine.
Ask for a strict JSON answer.

Prompt shape **[reconstructed from the verified failure messages]**:

> You are scoring one code review of a historical pull request against what a good review
> should have caught. Decide, for each expected finding, whether the review raised it. A
> finding counts only if the review's comment points at the same defect, in the same file; a
> comment about a different problem in the same file does not count. A catch "mostly as a nit"
> still counts, and is recorded separately.
> Then decide, for each important comment that is not a match, whether it describes a real
> problem worth raising (`false_positive: false` means it is real) or noise.
> Answer with JSON only. Cover every expected finding exactly once, and never cite a comment
> that is not in the list.

Response:

```json
{"caught": [0, 2],
 "caught_as_nit": [1],
 "false_positives": [3, 5]}
```

Verified error messages that constrain this contract **[verified]**:
- `The judge's answer did not cover each expected finding or label once, or named a comment that doesn't exist.`
- `The judge's answer could not be read.`
- `The review had no comments.`
- `On a small model the judge can take a near miss for a catch, so recall can read high.`
  → run the judge on the same model as the reviewer, and note the model in every run.
- Changing `--model` between runs marks the comparison **Unreliable by design**.

## Labels instead of a judge
For comments on **healthy** PRs the user labels by hand rather than trusting the judge:
`show --extras` lists the important ones with no label yet; the answer is `real` or
`not_worth_raising`. A label applies to one case, and only affects the score from the next run
on. This is the honest way to turn "noise" from a guess into a measurement.
