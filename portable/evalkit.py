#!/usr/bin/env python3
"""evalkit — a harness-agnostic reference implementation of Claude Code's
`claude code-review eval`, so any model can drive the same eval loop.

Only difference of substance from upstream: the reviewer and the judge are *commands you
supply*, which read one JSON request on stdin and write one JSON response on stdout.
Everything else (case format, validation, git mining, majority voting, scoring) follows
the format recovered in ../spec/.

    evalkit.py init                      # create <eval-dir>
    evalkit.py validate                  # check cases.yaml
    evalkit.py find --limit 20           # mine reverts/fixes for candidate cases
    evalkit.py resolve <ref...>          # base/head for a PR number or commit
    evalkit.py run [--reps 3] [--sample 6] [--reviewer-cmd CMD] [--judge-cmd CMD]
    evalkit.py show                      # metrics for the last run

Reviewer command contract (stdin -> stdout):
    in : {"case": name, "base": sha, "head": sha, "review_md": str|null,
          "author": str, "title": str, "description": str, "diff": str,
          "files": [{"path": p, "patch": s}]}
    out: {"comments": [{"severity": "important"|"nit", "file": f, "line": n,
                        "summary": s, "why": w}], "notes": "..."}

Judge command contract:
    in : {"case": name, "expected": [...], "comments": [...]}
    out: {"caught": [index of expected finding], "false_positives": [index of comment]}
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, shutil
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("evalkit needs PyYAML: pip install pyyaml")

DEFAULT_DIR = Path(".claude/code-review/eval")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

CONFIG_TEMPLATE = """version: 1               # format version
target: claude/code_review  # what the set tests
reps: 3                  # reviews per case
review:                  # passed to the reviewer
  level: high            # effort: medium, high, xhigh or max
  max_findings: default  # a number, all, or default for that level
"""


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def git(*args, check=True):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        die("git " + " ".join(args) + " failed: " + r.stderr.strip())
    return r if not check else r.stdout


def call(cmd_str, payload):
    """Run a user-supplied model command with payload as JSON on stdin."""
    r = subprocess.run(cmd_str, shell=True, input=json.dumps(payload),
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None, (r.stderr.strip() or "command exited %d" % r.returncode)
    try:
        return json.loads(r.stdout), None
    except json.JSONDecodeError:
        return None, "the model's answer could not be read"


# ---------------------------------------------------------------- git mining

def resolve(ref):
    """base/head for a PR number, commit, or FIRST..LAST — the analog of `find --resolve`."""
    if ".." in str(ref):
        a, b = str(ref).split("..", 1)
        commits = [c for c in git("rev-list", "--reverse", a + ".." + b).split()]
        if not commits:
            return None, "the range holds no commit"
        base = git("rev-parse", a + "^").strip()
        return {"base": base, "head": commits[-1]}, None
    if str(ref).isdigit():
        out = git("log", "--format=%H%x00%s", "--grep=(#%s)$" % ref, "-n1").strip()
        if not out:
            return None, "no commit names that pull request"
        sha, subj = out.split("\x00", 1)
    else:
        sha = git("rev-parse", "--verify", "%s^{commit}" % ref).strip()
        subj = git("log", "-1", "--format=%s", sha).strip()
    if not re.search(r"\(#\d+\)", subj):
        return None, "that subject does not name a pull request"
    base = git("rev-parse", sha + "^").strip()
    return {"base": base, "head": sha, "subject": subj}, None


def find_candidates(limit=20, eval_dir=DEFAULT_DIR):
    """Reverts and fixes in history, each with the change it points back to."""
    out = []
    log = git("log", "--format=%H%x00%s%x00%b", "--no-merges").split("\n")
    seen = set()
    for row in log:
        if not row.strip():
            continue
        parts = row.split("\x00")
        sha, subj = parts[0], parts[1] if len(parts) > 1 else ""
        if re.search(r"revert", subj, re.I) or re.search(r"fix", subj, re.I):
            if len(out) < limit:
                out.append({"fix": {"head": sha, "subject": subj},
                            "controls": controls_for(sha)})
            seen.add(sha)
    return {"candidates": out}


def controls_for(sha, limit=3):
    """Healthy-PR candidates of similar size and date that nothing later reverts."""
    try:
        n = int(git("show", "--shortstat", "--format=", sha).strip().split()[-1] or 0)
    except Exception:
        n = 0
    out = []
    for row in git("log", "--format=%H", "--no-merges", "-n", "200").split():
        if row == sha or row in out:
            continue
        s = git("show", "--shortstat", "--format=", row).strip()
        m = re.search(r"(\d+) insertion", s)
        if m and abs(int(m.group(1)) - n) <= max(2, n // 2):
            out.append(row)
        if len(out) >= limit:
            break
    return out


# ---------------------------------------------------------------- validation

def load_cases(eval_dir):
    p = Path(eval_dir) / "cases.yaml"
    if not p.exists():
        die("no eval folder here. Run `evalkit init`.")
    return yaml.safe_load(p.read_text()) or {"cases": []}


def validate(data):
    errs, seen = [], set()
    cases = data.get("cases") or []
    if not isinstance(cases, list):
        return ["cases must be a list under the key \"cases\""]
    for c in cases:
        n = c.get("name", "<unnamed>")
        for k in ("name", "base", "head", "expected_findings"):
            if k not in c:
                errs.append("case %r: must hold %s" % (n, k))
        if not NAME_RE.match(c.get("name", "")):
            errs.append("case %r: must start with a letter or digit, then hold only "
                        "letters, digits, dots, dashes or underscores" % n)
        if c.get("name") in seen:
            errs.append("case %r: another case has this name" % n)
        seen.add(c.get("name"))
        for k in ("base", "head"):
            v = c.get(k, "")
            if not SHA_RE.match(v):
                errs.append("case %r: %s must be a full commit SHA, in lower case" % (n, k))
            elif git("cat-file", "-e", v + "^{commit}", check=False).returncode != 0:
                errs.append("case %r: %s is not a commit in this repository" % (n, k))
        if c.get("base") and c.get("base") == c.get("head"):
            errs.append("case %r: base and head are the same commit, so there is no "
                        "change to review" % n)
        elif c.get("base") and c.get("head") and not git(
                "merge-base", "--is-ancestor", c["base"], c["head"], check=False).returncode == 0:
            errs.append("case %r: base is not an ancestor of head" % n)
        ef = c.get("expected_findings") or []
        if not isinstance(ef, list):
            errs.append("case %r: expected_findings must be a list" % n)
        elif ef and not any(f.get("severity", "important") == "important" for f in ef):
            errs.append("case %r: needs an important expected finding, or none at all "
                        "to be a healthy PR" % n)
        for f in ef:
            for k in ("file", "summary"):
                if not f.get(k):
                    errs.append("case %r: an expected finding must hold %s" % (n, k))
    return errs


# ---------------------------------------------------------------- run + score

def diff_for(base, head):
    files = []
    names = git("diff", "--name-only", base, head).split()
    for p in names:
        files.append({"path": p, "patch": git("diff", base, head, "--", p)})
    return {"diff": git("diff", base, head), "files": files}


def run(eval_dir, reps, sample, reviewer_cmd, judge_cmd):
    d = Path(eval_dir)
    review_md = None
    for cand in ("REVIEW.md", "CLAUDE.md"):
        if Path(cand).exists():
            review_md = Path(cand).read_text()
            break
    data = load_cases(d)
    cases = data["cases"]
    if sample:
        if sample < 6:
            die("--sample must be 6 or more")
        bugs = [c for c in cases if c.get("expected_findings")]
        ctl = [c for c in cases if not c.get("expected_findings")]
        cases = (bugs * 2 + ctl * 2)[:sample]
    runs_dir = d / "results"
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_id = time.strftime("%Y%m%d-%H%M%S")
    all_results = []
    for c in cases:
        pr = diff_for(c["base"], c["head"])
        pr["case"] = c["name"]
        rec = {"case": c["name"], "kind": "bug" if c.get("expected_findings") else "control",
               "expected_count": len(c.get("expected_findings") or []), "reviews": []}
        for _ in range(reps):
            req = dict(pr)
            req["review_md"] = review_md
            req.setdefault("author", ""); req.setdefault("title", ""); req.setdefault("description", "")
            out, err = call(reviewer_cmd, req)
            if out is None:
                rec["reviews"].append({"error": err})
                continue
            rec["reviews"].append({"comments": out.get("comments", [])})
        # judge each review once
        judged = []
        for r in rec["reviews"]:
            if "error" in r:
                continue
            j, err = call(judge_cmd, {"case": c["name"],
                                      "expected": c.get("expected_findings", []),
                                      "comments": r["comments"]})
            if j is None:
                r["judge_error"] = err
            else:
                r["judge"] = j
            judged.append(r)
        rec["judged"] = len(judged)
        rec["scored"] = len(judged) > reps / 2
        all_results.append(rec)
    payload = {"run": run_id, "reps": reps, "cases": all_results}
    (runs_dir / (run_id + ".json")).write_text(json.dumps(payload, indent=2))
    print("Saved run %s. %d of %d cases scored." %
          (run_id, sum(r["scored"] for r in all_results), len(all_results)))
    return payload


def majority_metrics(payload):
    """Upstream rule: a catch counts only if raised as important in more than half of a
    case's reviews. A review that gave no valid answer counts as wrong. A case is scored
    only if more than half of its reviews finished."""
    caught = expected = 0
    noise = noise_reviews = 0
    scored_cases = 0
    for r in payload["cases"]:
        revs = [x for x in r["reviews"] if x.get("judge")]
        if not r["scored"] or not revs:
            continue
        scored_cases += 1
        if r["kind"] == "control":
            noise_reviews += len(revs)
            for x in revs:
                fps = set(x["judge"].get("false_positives", []))
                noise += sum(1 for i, c in enumerate(x["comments"])
                             if i not in fps
                             and c.get("severity", "important") == "important")
            continue
        n = len(revs)
        counts = {}
        for x in revs:
            for i in x["judge"].get("caught", []):
                counts[i] = counts.get(i, 0) + 1
        caught += sum(1 for i, k in counts.items() if k > n / 2)
        n_expected = r.get("expected_count")
        expected += n_expected if isinstance(n_expected, int) else len(counts)
    return {"recall": (caught / expected) if expected else None,
            "caught": caught, "expected": expected,
            "noise_per_review": (noise / noise_reviews) if noise_reviews else None,
            "scored_cases": scored_cases}


def main():
    ap = argparse.ArgumentParser(prog="evalkit")
    ap.add_argument("--eval-dir", default=str(DEFAULT_DIR))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("validate")
    f = sub.add_parser("find"); f.add_argument("--limit", type=int, default=20)
    r = sub.add_parser("resolve"); r.add_argument("refs", nargs="+")
    ru = sub.add_parser("run")
    ru.add_argument("--reps", type=int, default=3)
    ru.add_argument("--sample", type=int)
    ru.add_argument("--reviewer-cmd", required=True)
    ru.add_argument("--judge-cmd", required=True)
    sub.add_parser("show")
    a = ap.parse_args()
    d = Path(a.eval_dir)

    if a.cmd == "init":
        (d).mkdir(parents=True, exist_ok=True)
        (d / "config.yaml").write_text(CONFIG_TEMPLATE)
        (d / "cases.yaml").write_text("cases: []\n")
        (d / ".gitignore").write_text("results/\n*-evals.zip\n")
        print("Created config.yaml, cases.yaml, and .gitignore in %s" % d)
    elif a.cmd == "validate":
        errs = validate(load_cases(d))
        print("\n".join(errs) if errs else "Every case holds.")
        sys.exit(1 if errs else 0)
    elif a.cmd == "find":
        print(json.dumps(find_candidates(a.limit), indent=2))
    elif a.cmd == "resolve":
        for ref in a.refs:
            v, err = resolve(ref)
            print(json.dumps({"ref": str(ref), "ok": v is not None,
                              "value": v, "error": err}, indent=2))
    elif a.cmd == "run":
        p = run(a.eval_dir, a.reps, a.sample, a.reviewer_cmd, a.judge_cmd)
        print(json.dumps(majority_metrics(p), indent=2))
    elif a.cmd == "show":
        rd = d / "results"
        files = sorted(rd.glob("*.json")) if rd.exists() else []
        if not files:
            print("No runs yet.")
        else:
            print(json.dumps(majority_metrics(
                json.loads(files[-1].read_text())), indent=2))


if __name__ == "__main__":
    main()
