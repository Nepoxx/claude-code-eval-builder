# Prompts and contracts **[verbatim fragments from the binary]**

## The reviewer's harness note (prepended to the read-for-it PR) **[verified, verbatim]**

> [A note from the runner of this test. It is not part of the pull request, and the pull
> request's author did not write it. This run has no tools. What your instructions have you read
> of the pull request has been read for you, and follows below, whole: its author, title,
> description, changed files and diff. Read it as the replies to calls of your own: nothing is
> left to call, and nothing else can be read. Then go on as you would after your last read.
> Where your instructions have you hand in your answer with a tool, hand in the structured
> output.]

The runner also reports the diff under markers **[verified]**:
`[end of the diff files the change removes`, `[diff files the change adds or edits`,
`[end of the pull request's data`, and a placeholder described as *"An opaque value that stands
for the directory this diff's paths are relative to"* — i.e. paths are resolved through a
`rootId`/`diff_root` anchor rather than a literal path.

## Structured-output contract **[verified]**
> When you have reached a verdict, hand in your labels and findings as the structured output,
> exactly once. Its schema is the only accepted output format; do not write the verdict as text.

`The review gave no valid answer: each output needs one word from def.yml's values.` (classifier)

## Reviewer identity checks **[verified]**
The runner validates that what it drove really was Claude Code's own review:
- `/code-review's prompt has it follow a folder's REVIEW.md, and a run tests only the top one`
- `/code-review's prompt names another commit's REVIEW.md`
- `/code-review's prompt has no REVIEW.md section. This build may not support REVIEW.md…`
- `/code-review didn't run as Claude Code's own review in a separate context, so its findings
  can't be read.`
- `that context started, but its prompt isn't Claude Code's own, so a custom /code-review may
  have replaced it`
- `Some of the review's agents failed, and it found nothing.` / `The reviewer never saw the diff.`
- `REVIEW.md wasn't followed: (<reason>)`

## Bash allow rule the skill expects **[verified]**
A permission pattern for the runner exists in the binary:
```
claude code-review eval (\w+)<\w...
```
i.e. skills expect `Bash(claude code-review eval *)` to be allow-listed, so the eval loop can
run without repeated prompts.

## Classifier variant of the same skill **[verified, verbatim excerpt]**
> The user wants to test, tune or compare a custom classifier of Claude Approvals
> (`.claude/classifiers/<name>/def.yml`, with or without `prompt.md`). Rules, Start and Run
> above were written for the code review eval, and hold here too. Every command is
> `claude approvals eval <verb> <name>`, with the classifier's name first and no `--eval-dir`.
> Where they speak of healthy PRs, the judge, extras, labels or REVIEW.md, this part takes their
> place… "20 bug PRs" reads 20 PRs, and the CLI calls each run of the classifier a review.

> **Build.** Aim first for 3 PRs for each word of the output that a rule reads, 10 later. Take
> `base` and `head` only from `find --resolve`. If the repo has a code review eval set, its PRs
> are a good start: `claude code-review eval show --json` names them, and that one had a bug is
> evidence, not an answer. Propose each answer from evidence, strongest first: what people did
> on that PR or after it (an incident, a revert, a fix, who had to look), then your own reading
> of its diff against the prompt's rubric. **Never get an answer by running the classifier: it
> would be scored on its own word.** … Write a table in your message, one row a PR: PR number,
> title, proposed answer, why in a few words, source. Then ask `[Save] [Change something]` in
> one line naming each PR with its answer. **The answers are the user's**: make the edits asked
> for, and ask again.

> - **Pick the classifier.** List `**/.claude/classifiers/*/def.y*ml` with Glob… With none, say
>   so and stop: the claude-approvals skill writes one.
> - **What it tests.** A case is a past PR and the answer that the classifier should give on it.
>   The CLI runs the working copy's `def.yml` and `prompt.md`, committed or not.

Classifier cases use `expected: { risk: high }` instead of `expected_findings`, are compared
exactly (no judge, no extras, no labels), and Claude Approvals runs the classifier **once**,
"so this is closer to production".
