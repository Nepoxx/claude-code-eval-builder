# Gates, sandbox and failure modes **[verified]**

Everything below is a real refusal message from the binary; together they define what the
runner requires. Useful as a portability checklist.

## Account / feature gates
- `This eval is in beta, and isn't on for this account. If you have access, sign in to that
  account, with telemetry on, and not through Bedrock, Vertex, or Foundry.`
- `This command isn't signed in. Run claude auth login in a terminal, then run this again.`
- `This command uses the API key in ANTHROPIC_API_KEY: to use your Claude plan, unset that
  variable and start claude again.`
- `Reviews are unavailable in a user delegated session. Run this in a terminal outside that session.`
- Billing: usage credits must be enabled in `/model` for a `--max-cost` above the session limit.

## Environment gates
- **Terminal required**: `Reviews can't run inside Claude Code's sandbox, so nothing was started.
  Type this command after ! in Claude Code, or in a terminal in this repo.`
- **Trust required**: `Reviews run Claude Code on this repo's files, and you have not trusted its
  top folder yet.` / `Claude Code can't check this account in a folder you haven't trusted.`
- **Installed Claude Code required**: `Reviews need an installed Claude Code: Bun running its
  script would load each clone's bunfig.toml and .env. Run this with an installed claude.`
- `git` must be in a system folder such as `/usr/bin`; `git ≥ 2.38` for some history reads.
- `CLAUDE_CODE_RESTRICTED` must be unset. `ANTHROPIC_PROFILE` must be unset.
- Windows: reviews need `ANTHROPIC_API_KEY` or a claude.ai login, plus Git Bash.
- Classifier target: must be run from the folder containing the classifier's `.claude`.

## Sandbox
Reviews run Claude Code's sandbox, **macOS, Linux and WSL2 only**:
- Linux: `bubblewrap` + `socat`; macOS: `sandbox-exec`.
- `bubblewrap can't make a sandbox on this machine, as in some containers and under Ubuntu's
  limit on user namespaces` → fix with the AppArmor sysctl or run elsewhere.
- Managed settings that set `sandbox.autoAllowBashIfSandboxed` are refused:
  `The reviewers' shell commands can't be limited to reading here`.
- Deny rules that can't reach the eval are refused; the eval folder itself may not be inside a
  path reviews can write to.
- The runner verifies the sandbox actually held:
  `A review's session started without Claude Code's sandbox, so its shell commands ran outside
  it. The run stops.`
- Hidden env vars: `The sandbox can hide only variables whose names use letters, digits and
  underscores.`

## Git-history resolution failures (the `find`/`--resolve` path)
A long list, all **[verified]**, and the most instructive part of the design:
- `If they are pull requests, the range is more than one: resolve each on its own. If they are
  issues, it may well be one pull request merged by rebase.`
- `it came in with this merge, whose diff may hold more than the pull request that you have in
  mind` — a merge commit is refused unless it resolves to one PR.
- `This merge brought in commits that name other pull requests`
- `If it is one of several, resolve FIRST..LAST instead.`
- `has no parent here: it is the repository's first commit, or where a shallow clone's history
  starts.`
- `This is a shallow clone, so git holds only the newest part of the history. Run
  git fetch --unshallow to get the rest.`
- `name pull request` missing from a subject → the subject must name the PR (`(#123)`).
- `changes no file in the end, so there is nothing to review.`
- `N commits in a row were committed within seconds of each other. If they are one pull request,
  resolve` — squash-merge detection.

## Runtime failures
- `Reviews of N cases in a row failed, so the run stopped.`
- `Too many of this case's reviews failed, so this one wasn't finished.`
- `The run's reviews cost more than its limit of $X.`
- `A policy check refused a model call, so this is not tried again.`
- `No case can be sent: its diff is too large, or it changes a file that your settings deny reading.`
- Ctrl+C: first press stops the reviews under way **and scores those that finished**; a second
  press stops at once.
