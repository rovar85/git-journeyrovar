---
track: git
title: "GitHub: SSH keys, pull requests and GitHub Actions"
short: GitHub and Actions
sub: Connect to GitHub safely, work through forks and pull requests with review and branch protection, and write your first CI workflow; then watch a failing test block a bad change, using a small runner that executes the same workflow file.
---

:::goals
- connect to GitHub with an SSH key and push a repository
- use branches, pull requests, reviews and branch protection
- read and write a GitHub Actions workflow
- see CI pass on a good change and block a bad one
:::

## 1. Git versus GitHub

**Git** is the tool on your machine ([lesson 1](#git-1)). **GitHub** (like GitLab and Bitbucket) is a website that hosts Git repositories and adds teamwork: pull requests, reviews, issues and **GitHub Actions** for CI/CD.

## 2. Connect with an SSH key (once per machine)

```term
ssh-keygen -t ed25519 -C "you@example.com"      # press Enter for the default file; set a passphrase
cat ~/.ssh/id_ed25519.pub                        # copy this PUBLIC key
# GitHub: Settings -> SSH and GPG keys -> New SSH key -> paste
ssh -T git@github.com                            # "Hi <you>! You've successfully authenticated"
git remote add origin git@github.com:<you>/shop.git
git push -u origin main
```

The private key never leaves your machine ([cryptography](#secops-3)). Turn on **two-factor authentication** (ideally a passkey) on your GitHub account.

## 3. The pull request flow

1. Create a branch: `git switch -c fix-tax`.
2. Commit and push it: `git push -u origin fix-tax`.
3. On GitHub, open a **pull request** (PR): "please merge fix-tax into main". Describe what and why.
4. **CI runs** automatically on the PR; teammates **review** and comment.
5. When checks are green and a reviewer approves, **merge**. Delete the branch.

To contribute to someone else's project, **fork** it (your copy on GitHub), clone your fork, push a branch to it, and open a PR to the original. Protect `main` with **branch protection**: require a PR, at least one approval and passing checks, so nobody (including you) pushes untested code straight to it.

## 4. Your first workflow

A workflow is a YAML file in `.github/workflows/` ([YAML](#start-6)). It says **when** to run (`on:`), **where** (`runs-on:` a fresh virtual machine) and **what** (`steps:`): `uses:` steps run ready-made actions (check out the code, install Python); `run:` steps run your shell commands. GitHub cannot run here, so the second script below is a tiny runner that reads the same file and runs its `run:` steps in order, stopping at the first failure like the real one.

```run
rm -rf ~/lab/ghdemo && mkdir -p ~/lab/ghdemo && cd ~/lab/ghdemo
git init -q -b main && git config user.name "Asha" && git config user.email "asha@example.com"
cat > price.py <<'PY'
def with_tax(amount, rate=0.18):
    return round(amount * (1 + rate), 2)
PY
cat > test_price.py <<'PY'
import unittest
from price import with_tax
class T(unittest.TestCase):
    def test_tax(self): self.assertEqual(with_tax(100), 118.0)
    def test_zero(self): self.assertEqual(with_tax(0), 0)
PY
mkdir -p .github/workflows
cat > .github/workflows/ci.yml <<'YML'
name: CI
on:
  pull_request:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Check the code compiles
        run: python3 -m py_compile price.py
      - name: Run the tests
        run: python3 -m unittest -v 2>&1
YML
git add . && git commit -qm "Add price with tax, tests and CI" && git log --oneline
cat > ~/lab/ci_local.py <<'EOF'
# A tiny stand-in for a CI runner: read a GitHub Actions workflow and run each step's commands in order,
# stopping at the first failure, the way a real runner does. (Real runners also start a fresh machine,
# check out the code and run "uses:" actions; here we only run the "run:" steps.)
import subprocess, sys, yaml
wf = yaml.safe_load(open(sys.argv[1]))
on = wf.get(True, wf.get("on"))                       # YAML reads the bare key `on` as True
print(f"workflow: {wf['name']}  | triggers: {list(on) if isinstance(on, dict) else on}")
ok = True
for job_name, job in wf["jobs"].items():
    print(f"job {job_name} (runs-on: {job['runs-on']})")
    for step in job["steps"]:
        label = step.get("name") or step.get("uses")
        if "uses" in step:
            print(f"  - {label:28} (an action from the marketplace; skipped here)")
            continue
        r = subprocess.run(["bash", "-e", "-c", step["run"]], capture_output=True, text=True)
        status = "passed" if r.returncode == 0 else f"FAILED (exit {r.returncode})"
        print(f"  - {label:28} {status}")
        if r.returncode:
            print("    " + (r.stdout + r.stderr).strip().replace("\n", "\n    ")[-600:])
            ok = False; break
    if not ok: break
print("result:", "green: the pull request can be merged" if ok else "red: the pull request is blocked until this is fixed")
sys.exit(0 if ok else 1)
EOF
python3 ~/lab/ci_local.py .github/workflows/ci.yml
```

Green: on GitHub this PR would show a green tick and could be merged. Now a teammate changes the tax rate without updating the tests:

```run
cd ~/lab/ghdemo
git switch -q -c change-rate
sed -i 's/rate=0.18/rate=0.12/' price.py
git commit -qam "Change tax rate to 12%"
python3 ~/lab/ci_local.py .github/workflows/ci.yml; echo "exit code: $?"
```

The test caught it: 112.0 is not 118.0. With branch protection the PR **cannot be merged** until the code or the test is fixed on purpose. That is the whole point of CI: problems are found minutes after they are written, by a machine, before customers see them.

## 5. Next steps with Actions

- **Secrets:** Settings, Secrets and variables, Actions; use them as `${{ secrets.NAME }}`; never print them. For cloud access prefer **OIDC** roles over stored keys ([AWS](#aws-1)).
- **Matrix builds** test several versions at once; **caching** speeds up installs.
- **Deploy jobs** run after tests pass, often only on `main`, with an **environment** that needs approval.
- Pin third-party actions to a version or commit SHA ([supply chain](#secops-16)).

## Common misconceptions

- "Git and GitHub are the same thing." Git is the tool; GitHub hosts repositories and adds collaboration and CI.
- "CI is only for big teams." A solo project benefits too: every push is tested automatically.
- "I can paste my token into the workflow file." Use repository secrets or OIDC; anything in the file is visible to everyone who can read the repository.

## Practice (answers below)

1. Add a step to `ci.yml` that fails if any Python file has a tab character. Run the local runner again.
2. Why should `main` require a pull request even for the repository owner?
3. What is the difference between `uses:` and `run:` in a step?

:::recap
- Git is the tool, **GitHub** hosts it and adds **pull requests, reviews and Actions**.
- Connect with an **SSH key**; protect `main` with required PRs, approvals and passing checks.
- A **workflow** says when, where and what: `on`, `runs-on`, `steps` with `uses` and `run`; CI blocks bad changes before they merge.
:::

:::note Answers
1. For example `- name: No tabs` / `run: "! grep -rP '\\t' --include=*.py ."`; with no tabs it passes. 2. So every change is reviewed and tested before it reaches the branch that gets deployed; mistakes by anyone are caught. 3. `uses:` runs a published action (code someone packaged); `run:` runs your own shell commands.
:::

```quiz
? Where do GitHub Actions workflow files live?
+ .github/workflows/
- .git/hooks/
- the repository root only
- GitHub settings, not the repository
! They are YAML files in the repository.

? What should stop untested code reaching main?
+ Branch protection requiring passing checks and a review
- A note in the README
- Pushing faster
- Deleting old branches
! Make the rule automatic.

? Where do you keep a cloud key a workflow needs?
+ Repository secrets, or better OIDC with no stored key
- In ci.yml
- In the README
- In a commit message
! Files in the repository are readable by anyone with access.
```
