# What the reviewer is given

Upstream, each review is a real Claude Code run of `/code-review` in a fresh context, sandboxed,
with no tools; the PR is **read for it** and handed over whole. Reproduce that by putting this
note in front of the reviewer, then the PR data, then the diff.

Verbatim note from the binary:

> [A note from the runner of this test. It is not part of the pull request, and the pull
> request's author did not write it. This run has no tools. What your instructions have you read
> of the pull request has been read for you, and follows below, whole: its author, title,
> description, changed files and diff. Read it as the replies to calls of your own: nothing is
> left to call, and nothing else can be read. Then go on as you would after your last read.
> Where your instructions have you hand in your answer with a tool, hand in the structured
> output.]

The runner's own markers around the diff **[verified]**:
`[diff files the change adds or edits`, `[end of the diff files the change removes`,
`[end of the pull request's data`. Paths are given relative to an opaque anchor
("an opaque value that stands for the directory this diff's paths are relative to") so the
reviewer cannot read anything outside the diff.

## Output contract

> When you have reached a verdict, hand in your labels and findings as the structured output,
> exactly once. Its schema is the only accepted output format; do not write the verdict as text.

Use this:

```json
{"comments": [
   {"severity": "important" | "nit",
    "file": "path/from/repo/root",
    "line": 42,
    "summary": "one sentence: what is wrong",
    "why": "the failure it causes"}],
 "notes": "optional free text"}
```

`severity` matters: only **important** comments count toward recall and noise; a catch that came
mostly as a nit is recorded separately.

## Effort / budget settings passed to the reviewer
- `review.level`: `medium` | `high` | `xhigh` | `max`
- `review.max_findings`: a number (1–20), `all`, or `default`
