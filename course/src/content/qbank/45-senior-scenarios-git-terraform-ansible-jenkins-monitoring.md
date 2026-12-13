---
track: qbank
title: "Senior scenarios: Git, Terraform, Ansible, Jenkins and monitoring in depth"
short: Senior scenarios
sub: 18 hard interview questions on the advanced lessons: rewritten history, state surgery, rolling updates, shared libraries, cardinality, alert storms and burn-rate alerting, each with plain words, the answer, an example and the sentence to say.
handwritten: true
---

:::note About these questions
Written for this course to match its advanced lessons (Git 7 and 8, Terraform 8 and 9, Ansible 7 and 8, Jenkins 7 and 8, Monitoring 5 to 8). They are the kind of follow-up a senior interviewer asks after the basics. Examples are short illustrations and were **not run here**; every linked lesson runs the same techniques for real.
:::

:::note How to use "Prepare from zero"
Each question ends with a folded **Prepare from zero** section, written for someone meeting the topic for the first time: the terms to learn first, how a person would actually answer out loud, the questions an interviewer usually asks next (with answers), and a short preparation checklist. If you have not done something in a real job, say so and then explain how you would do it: "I haven't had to do this in production, but here is how I'd approach it" is a strong answer when the approach is right.
:::

For each question: read **In simple words**, answer out loud, read the details, then compare with **What to say to the interviewer**.

## A colleague force-pushed to a shared feature branch and three people's commits disappeared. How do you recover them, and how do you stop it happening again?

:::note In simple words
The commits are not gone, they are just no longer on the branch. Find them in someone's reflog or clone, put them back, then make force-pushing that branch impossible.
:::

- The lost commits still exist in the clones of the people who wrote them, and in the reflog of anyone who had fetched the branch (`git reflog show origin/feature`). On the server they may survive for a while as unreferenced objects.
- Recover: each author (or anyone who fetched) finds the last good tip, `git branch rescue <sha>`, then the team merges or rebases the rescued work onto the current branch and pushes normally. Never "fix" it with another force-push.
- Prevent: protect shared branches (no force-push, required reviews), teach `git push --force-with-lease` for personal branches, and alias the plain `--force` away.
- Related: [Rewriting history safely](#git-7) and [the reflog](#git-4).

**Example:**
```text
git fetch origin
git reflog show origin/feature | head          # find the tip before the force-push
git branch rescue-feature 4f9c2ab              # the old tip
git switch feature && git merge rescue-feature # bring the lost commits back
git push origin feature                        # an ordinary push
```

**Watch out:** `--force-with-lease` only protects you if you have not fetched since you last looked; a `git fetch` refreshes the lease, so fetch, look at what arrived, then push. Branch protection on the server is the only control that does not depend on everyone's habits.

:::say
Nothing is lost while any clone or reflog still holds the old tip, so I recover it from the reflog or the authors' clones into a rescue branch and merge it back with a normal push. Then I fix the cause: shared branches are protected against force-pushes, and for personal branches the team uses --force-with-lease, which refuses to overwrite commits you haven't seen.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Commit**: a saved snapshot with an ID (a SHA such as `4f9c2ab`). A **branch** is only a label pointing at one commit.
- **Force-push**: making the server's branch label point somewhere else, even if that throws commits off the branch. The commits still exist; nothing points at them any more.
- **Reflog**: your clone's private diary of where each label pointed, kept for about 90 days. It is the "undo history" of Git.
- **Merge vs rebase**: merge joins two lines of work with a new commit; rebase replays your commits on top of another branch and gives them new IDs. Rebasing a shared branch is what usually leads to a force-push.

**How a person would answer it out loud**

"First, I'd tell everyone to stop pushing to that branch for a few minutes, so nobody makes it worse. The good news is that the commits almost certainly still exist: anyone who had fetched the branch before the force-push has the old tip in their reflog, and each author still has their own commits locally. Many Git hosts also show the force-push in the branch's activity view, with the old commit ID.

So I'd find the old tip, for example with `git reflog show origin/feature`, create a rescue branch on it, and merge that back into the current branch. Then I push normally. I specifically would not answer a force-push with another force-push.

Then I'd fix why it was possible. Shared branches get branch protection with force-pushes disabled. For personal branches, people use `--force-with-lease`, which refuses to overwrite commits they haven't seen. And I'd talk to the colleague without blame. It's usually a rebase habit from working alone."

**What they may ask next, and how to answer**

1. *What exactly is the reflog, and how long does it keep entries?* A local log of every position of HEAD and of each branch, including remote-tracking branches. By default entries are kept 90 days, or 30 days for commits no longer reachable from any branch. It exists only in your clone and is never pushed.
2. *What is the difference between `--force` and `--force-with-lease`?* `--force` overwrites whatever is on the server. `--force-with-lease` only overwrites it if the server still has the commit you last fetched, so it fails if someone pushed in the meantime.
3. *How would you undo a bad rebase on your own machine?* `git reflog` to find the commit before the rebase, then `git reset --hard <that sha>`. Right after the rebase, `ORIG_HEAD` points at it too.
4. *Revert or reset to undo a bad commit on main?* On shared branches, `git revert`. It adds a new commit that undoes the change, without rewriting history. `reset` plus a force-push rewrites everyone's history.
5. *What if nobody had fetched and the author's laptop is gone?* Ask the hosting provider. Unreferenced objects often survive on the server until garbage collection, and some hosts can restore a branch from the push event. This is why branch protection matters more than recovery skills.

**How to prepare**

- Practise in a scratch repository with two clones: commit in both, force-push from one, then recover from the other's reflog. Do it twice until you can do it without notes.
- Memorise three commands: `git reflog`, `git branch rescue <sha>`, `git push --force-with-lease`.
- Learn where branch protection lives on the platform you'll be using (GitHub, GitLab or Bitbucket settings).
- Prepare a short story: a time work was lost or nearly lost, and what you changed afterwards. A near miss is fine.
:::

## A performance test became 30% slower sometime in the last 2,000 commits, and the test is a bit noisy. How do you find the commit that caused it?

:::note In simple words
Binary search: test the middle commit, throw away the good half, repeat. About eleven tests instead of two thousand, but the test must give a reliable yes or no despite the noise.
:::

- `git bisect start BAD GOOD` then `git bisect run ./perf_check.sh`: 2,000 commits need about 11 steps (2^11 = 2048).
- Make the script robust to noise: run the benchmark several times, take the median, and compare against a threshold well between the good and bad values. Exit 0 for good, 1 for bad, **125 to skip** commits that do not build.
- Pin the environment (same machine, CPU governor, no other load), or noise will send bisect down the wrong half and the "first bad commit" will be wrong.
- Related: [Bisect, blame and Git internals](#git-8).

**Example:**
```text
#!/usr/bin/env bash
make build >/dev/null 2>&1 || exit 125             # cannot test this commit: skip it
t=$(for i in 1 2 3 4 5; do ./bench --quiet; done | sort -n | sed -n 3p)   # median of 5 runs, in ms
[ "$t" -lt 1150 ]                                  # good if under the midpoint between ~1000 and ~1300
```

**Watch out:** Bisect assumes the bug appears once and stays. If the slowdown comes and goes, or several commits each add 5%, bisect will point at one of them; check the result by testing the parent and the commit several times each.

:::say
I'd use git bisect run with a script that builds, runs the benchmark five times and compares the median against a threshold halfway between the old and new timings, exiting 125 for commits that don't build. That turns two thousand commits into about eleven reliable steps. Then I confirm the result by benchmarking the commit and its parent several times before blaming anyone.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Regression**: something that used to work, or was fast, and now doesn't, or is slow.
- **Binary search**: halve the search space each step. 2,000 commits need only about 11 tests, because 2^11 = 2,048.
- **`git bisect`**: Git's built-in binary search over history. You mark one commit good and one bad; it checks out the middle; you say good or bad; repeat.
- **Noise**: the same benchmark gives slightly different times on each run. Take several runs and use the **median** (the middle value), which ignores one odd run.

**How a person would answer it out loud**

"I'd use `git bisect`, because a binary search over 2,000 commits takes about eleven steps instead of two thousand. The real work is making each step reliable, because the test is noisy.

First, I'd pin the environment: same machine, nothing else running, and the same input data. Then I'd write a small script that builds the commit, runs the benchmark five times and takes the median. It compares the median against a threshold halfway between the old and new timings, say 1,150 ms when good is about 1,000 and bad about 1,300. The script exits 0 for good, 1 for bad and 125 when the commit doesn't build, so bisect skips it.

Then `git bisect start <bad> <good>` and `git bisect run ./perf_check.sh` does it unattended. When it names a commit, I don't immediately believe it. I benchmark that commit and its parent several times each to confirm the jump is really there, then read the diff to explain why it's slower."

**What they may ask next, and how to answer**

1. *What if many commits don't build?* Exit 125 so bisect skips them. If a long range is unbuildable, bisect may report several candidates; test those by hand.
2. *What if the slowdown came from several small changes?* Bisect finds one point where the threshold is crossed. If the timing creeps up gradually, plot the benchmark over a sample of commits (every 50th, say) instead; it shows whether it's one jump or a slope.
3. *Our history has many merge commits from feature branches. Does that matter?* `git bisect start --first-parent` follows only the main line, so you find which merge introduced it, then bisect inside that branch if needed.
4. *How would you stop this happening again?* Run the benchmark in CI on main, store the results, and alert on a significant change, so a regression is caught on the day it lands, not 2,000 commits later.
5. *Bisect is for bugs too?* Yes: any yes or no test works, such as a failing unit test or a wrong output.

**How to prepare**

- Do the bisect exercise in the Git lesson linked above, then write your own `run` script with an exit 125 case.
- Know the exit codes by heart: 0 good, 1 to 127 bad (except 125), 125 skip.
- Be able to explain the median-of-five idea in one sentence.
- Prepare an example of a regression you tracked down, even a small one, and how you proved the cause.
:::

## You must split one huge Terraform configuration into modules. How do you do it without Terraform destroying and recreating production resources?

:::note In simple words
Moving code changes the resource's address, and Terraform thinks a new address means a new resource. You tell it "this is the same thing, it just moved", and you only apply when the plan shows no changes.
:::

- Move the code into modules, then add a `moved { from = aws_instance.web  to = module.web.aws_instance.this }` block for every resource that changed address. (Older versions: `terraform state mv`.)
- Run `terraform plan`: the goal is **0 to add, 0 to change, 0 to destroy**, with only "has moved to" lines. Any destroy or replace means a missing `moved` block or a changed argument.
- Do it in small steps (one module per pull request), back up state first (`terraform state pull > backup.tfstate`), and add `lifecycle { prevent_destroy = true }` on stateful resources during the refactor.
- Related: [State](#terraform-4) and [Import and state surgery](#terraform-9).

**Example:**
```text
moved {
  from = aws_db_instance.archive
  to   = module.database.aws_db_instance.this
}
# terraform plan
#   aws_db_instance.archive has moved to module.database.aws_db_instance.this
#   Plan: 0 to add, 0 to change, 0 to destroy.
```

**Watch out:** Keep `moved` blocks in the code until every workspace and environment has applied them, or an environment that was behind will still plan a destroy. A `count` to `for_each` change also changes every address (`[0]` becomes `["ma01"]`) and needs `moved` blocks too.

:::say
Refactoring changes addresses, not resources, so I add a moved block for every resource whose address changes, back up state, and refuse to apply until the plan says zero to add, change or destroy. I move one module per pull request, keep prevent_destroy on the databases during the work, and leave the moved blocks in until every environment has applied them.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Terraform state**: Terraform's record of which real resource (by ID) belongs to which address in your code, such as `aws_instance.web`.
- **Address**: the resource's name in code. Inside a module it becomes `module.web.aws_instance.this`.
- **Plan**: Terraform's list of what it would create, change or destroy. Nothing happens until you apply.
- **`moved` block** (Terraform 1.1 and later): a note in the code saying "this address used to be called that". Terraform updates state instead of destroying and recreating.

**How a person would answer it out loud**

"The danger is that Terraform tracks resources by their address. If I move code into a module, every address changes, and Terraform's default reading is: the old resource is gone, so destroy it, and here's a new one, so create it. For a database that's a disaster.

So for every resource that moves, I add a `moved` block from the old address to the new one. Before applying anything I back up the state, and I run a plan. The only plan I accept is zero to add, zero to change, zero to destroy, with just 'has moved to' lines. Any destroy or replace means I missed a `moved` block or accidentally changed an argument.

I'd do it in small pull requests, one module at a time, in a test environment first, with `prevent_destroy` on the stateful resources during the work. And I'd leave the `moved` blocks in until every environment and workspace has applied them, because one that's behind would otherwise still plan a destroy."

**What they may ask next, and how to answer**

1. *What's the difference between `moved` and `terraform state mv`?* `state mv` edits state directly, by hand, once per environment, with no review trail. `moved` lives in code, goes through review and applies everywhere the code runs.
2. *Changing `count` to `for_each`: what happens?* Addresses change from `[0]` to `["name"]`, so it's the same problem; add a `moved` block per instance.
3. *How do you stop managing a resource without deleting it?* A `removed` block with `lifecycle { destroy = false }` (Terraform 1.7 and later), or `terraform state rm` on older versions.
4. *How would you bring an existing, manually created resource under Terraform?* An `import` block (1.5 and later) with the resource ID, write or generate the code, and plan until there are no changes.
5. *What if two people apply at the same time during the refactor?* State locking (a lock in the backend) prevents that; check that the backend has locking enabled.

**How to prepare**

- In the Terraform lab, create two resources, move them into a module with `moved` blocks, and look at the plan output. Then deliberately forget one block and see the destroy.
- Memorise the "0 to add, 0 to change, 0 to destroy" rule and say it in the interview.
- Know which Terraform version introduced `moved` (1.1), `import` blocks (1.5) and `removed` (1.7). Interviewers like the detail.
- Prepare a story about a refactor or migration you did carefully, and the check that proved nothing changed.
:::

## `terraform plan` suddenly wants to replace the production database, and nobody changed its code. What do you do?

:::note In simple words
Stop. Find out what Terraform thinks changed before anything is applied, because "replace" on a database means deleting it.
:::

- Read the plan line marked `# forces replacement`: it names the exact argument. Typical causes: someone changed the resource in the console (drift), a provider upgrade changed a default, a shared module or variable changed (an identifier, turning on encryption), or a module version moved.
- `terraform plan -refresh-only` shows what changed outside Terraform without proposing changes.
- Fix the cause: update the code to match reality, pin the provider or module version back, or use `lifecycle { ignore_changes = [...] }` for attributes another system legitimately manages.
- Guard rails: `prevent_destroy = true` on databases, plans reviewed in pull requests, and CI that fails when a plan contains a delete of a protected resource type.
- Related: [Import, state surgery and drift](#terraform-9), [Guard rails](#terraform-8).

**Example:**
```text
  # aws_db_instance.archive must be replaced
-/+ resource "aws_db_instance" "archive" {
      ~ storage_encrypted = false -> true # forces replacement
```

**Watch out:** Never run `apply -auto-approve` in a pipeline for production without a reviewed, saved plan (`plan -out=tfplan`, then `apply tfplan`). The saved plan is what makes "I reviewed it" mean something.

:::say
I don't apply anything. I read the forces-replacement line to see which argument changed and run a refresh-only plan to see whether it's drift from the console, a provider default or a variable change, then fix the code or pin the version so the plan is clean. Databases also get prevent_destroy, and production applies only ever run a reviewed saved plan.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Replace (`-/+`)**: Terraform will destroy the resource and create a new one. For a database that means data loss unless you restore from a backup.
- **Forces replacement**: some arguments can't be changed on a live resource (for a database: its identifier, or turning encryption on), so Terraform must recreate it.
- **Drift**: the real resource was changed outside Terraform, for example in the console, so code and reality differ.
- **`prevent_destroy`**: a lifecycle setting that makes any plan that would destroy the resource fail.

**How a person would answer it out loud**

"Step one is: nobody applies. A replace on a production database means delete and recreate, so we stop and understand it first.

The plan tells you why. There's a line marked 'forces replacement' next to the argument that changed. Then I'd work out where the change came from. The usual suspects:
- someone changed something in the console, which is drift;
- a provider or module version moved and changed a default;
- a shared variable or policy changed, for example a module now sets `storage_encrypted = true` by default.

`terraform plan -refresh-only` shows what changed in the real world without proposing anything.

The fix depends on the cause. I might update the code to match reality, pin the provider back, or use `ignore_changes` for an attribute another system manages. If the change is genuinely wanted, like encrypting the database, that's a planned migration: a snapshot, restore to a new encrypted instance and a cut-over, not a casual apply.

Afterwards I'd add guard rails: `prevent_destroy` on databases, a CI check that fails on any plan that deletes a protected resource type, and production applies that only run a reviewed, saved plan."

**What they may ask next, and how to answer**

1. *Does `prevent_destroy` fully protect the database?* No. It blocks plans that destroy it while the block is in the code; if someone deletes the resource block, the protection goes with it. Also enable deletion protection on the cloud side (`deletion_protection = true`) and keep backups.
2. *When is `ignore_changes` dangerous?* When it hides real drift you should know about; use it only for attributes another system legitimately manages, and comment why.
3. *What does `create_before_destroy` do, and would it help here?* It builds the new one before deleting the old. It helps with stateless resources; for a database it still loses the data and can fail on unique names.
4. *How do you upgrade a database engine version with Terraform safely?* For most managed databases it's an in-place change (with a flag to allow major upgrades) during a maintenance window, after a snapshot, tested on staging first.
5. *How would you detect drift before it surprises you?* A scheduled plan in CI (nightly) that alerts when the plan isn't empty.

**How to prepare**

- In the Terraform lab, change an argument that forces replacement (for example a resource's name) and read the plan's `-/+` and "forces replacement" lines.
- Run `terraform plan -refresh-only` after changing a resource outside Terraform.
- Memorise the order: stop, read the reason, find the source, fix the code, add guard rails.
- Prepare an example of a time you stopped a risky change, or caught one in review.
:::

## Your team marked the database password variable `sensitive = true`. Security says the password is still exposed. Where, and what is the real fix?

:::note In simple words
"Sensitive" only hides the value on screen. Terraform still saves it in plain text in its state file, so anyone who can read the state can read the password.
:::

- `sensitive` hides values from plan and apply output and from logs, nothing more. The value is stored in plain text in `terraform.tfstate`, and `terraform output -raw` prints it.
- Protect the state: a remote backend with encryption at rest, versioning and tight IAM (only the pipeline role can read it), never in Git, never on laptops.
- Better: keep the secret out of Terraform. Let the cloud generate and store it (for example a managed master password in a secrets manager), pass Terraform only its ARN or name, or use ephemeral values and write-only arguments where the provider supports them.
- Related: [Guard rails: sensitive values](#terraform-8), [State](#terraform-4).

**Example:**
```text
$ grep -c 'S3cr3t' terraform.tfstate
3
$ terraform output -raw db_password
S3cr3t-lab-only
```

**Watch out:** Passing secrets with `-var` on the command line also leaks them into shell history and CI logs; use `TF_VAR_name` from the CI secret store if Terraform must see the value at all.

:::say
Sensitive only masks values in output; the state file still holds them in plain text, so the real controls are an encrypted, access-controlled remote backend and, better, never giving Terraform the secret at all, by letting the cloud generate it in a secrets manager and passing only its reference.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **`sensitive = true`**: tells Terraform not to *print* a value in plan, apply and output. It does not encrypt anything.
- **State file**: a JSON file with every attribute of every resource, including passwords, in plain text.
- **Remote backend**: where state is stored centrally, for example a cloud storage bucket, instead of on someone's laptop.
- **Secrets manager**: a cloud service that stores secrets encrypted, with access control and rotation; programs fetch the secret at run time.

**How a person would answer it out loud**

"Security is right. `sensitive` only hides the value from the screen and the logs. Terraform still has to remember the value, so it's in the state file in plain text, and `terraform output -raw` will print it to anyone who can run it.

So there are two levels of fix. The minimum is protecting state like the secret it is: a remote backend with encryption at rest, versioning and very tight access, so only the pipeline role can read it. Never in Git, never on laptops.

The better fix is to keep the password out of Terraform altogether. Many managed databases can generate the master password themselves and store it in the cloud's secrets manager; Terraform then only knows the secret's name or ARN, and the application reads the secret at run time. Newer Terraform versions also have ephemeral values and write-only arguments, so a value can be used without being stored.

And because the password has already been exposed, I'd rotate it, and check who had access to the state and to CI logs."

**What they may ask next, and how to answer**

1. *How do you lock down an S3 state bucket?* Server-side encryption with a KMS key, versioning, public access blocked, a bucket policy allowing only the pipeline role, access logging, and state locking enabled.
2. *How else do secrets leak from Terraform?* `-var` on the command line (shell history, CI logs), `TF_LOG=DEBUG` output, plan files stored as CI artifacts, and outputs consumed by other tools.
3. *What are ephemeral resources and write-only arguments?* Ephemeral values (Terraform 1.10) exist only during a run and are never written to state or plan; write-only arguments (1.11) let a provider accept a secret without storing it.
4. *How do you rotate a database password managed this way?* With the secrets manager's rotation feature; the application must read the secret at run time, not at deploy time, so rotation doesn't need a redeploy.
5. *Is a plan file safe to keep?* No. It can contain secret values too; treat saved plans like state, and expire the artifacts.

**How to prepare**

- In the Terraform lab, mark an output sensitive and then `grep` the state file for the value, as the example shows.
- Read your cloud's page on managed database passwords in the secrets manager.
- Memorise the sentence: "sensitive hides, it doesn't protect."
- Prepare a story about handling a secret leak or a secrets clean-up, even a small one.
:::

## You must patch 200 web servers behind a load balancer with Ansible, with no outage and no risk of breaking all of them. Describe the playbook.

:::note In simple words
Do a few servers at a time: take each out of the load balancer, patch, check it works, put it back. If the first ones fail, stop before touching the rest.
:::

- `serial: [1, 5, "20%"]` starts with one canary server, then grows the batch size; `max_fail_percentage: 0` stops the whole rollout on the first failure.
- In each batch: `delegate_to` the load balancer (or `localhost` calling its API) to drain the server, patch, restart, check a real health endpoint with `uri` and `until`/`retries`, then add it back.
- Wrap the change in `block` / `rescue` so a failure rolls that server back and leaves it out of the pool; `always` records what happened.
- Related: [Errors, rolling updates and quality](#ansible-8).

**Example:**
```text
- hosts: web
  serial: [1, 5, "20%"]
  max_fail_percentage: 0
  tasks:
    - name: Drain from the load balancer
      ansible.builtin.uri: {url: "https://lb.internal/api/pool/web/{{ inventory_hostname }}", method: DELETE}
      delegate_to: localhost
    - block:
        - ansible.builtin.dnf: {name: "*", state: latest}
        - ansible.builtin.service: {name: arcsvc, state: restarted}
        - ansible.builtin.uri: {url: "http://{{ inventory_hostname }}/health", status_code: 200}
          register: h
          until: h.status == 200
          retries: 10
          delay: 6
      rescue:
        - ansible.builtin.debug: {msg: "{{ inventory_hostname }} failed; left out of the pool"}
        - ansible.builtin.fail: {msg: "stop the rollout"}
    - name: Back into the pool
      ansible.builtin.uri: {url: "https://lb.internal/api/pool/web", method: POST, body_format: json, body: {host: "{{ inventory_hostname }}"}}
      delegate_to: localhost
```

**Watch out:** Check capacity first: with 20% out of the pool at once, can the rest carry peak traffic? And make the health check test real work (a request that touches the database), not just "the process is running".

:::say
I'd use serial with a growing batch size starting at one canary and max_fail_percentage zero, so the first failure stops everything. Each batch is drained from the load balancer with a delegated task, patched, checked with a real health endpoint and only then put back, and a block-rescue leaves a failed server out of the pool. I'd also confirm the remaining servers can carry peak load with a batch removed.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Rolling update**: change a few servers at a time so the rest keep serving traffic.
- **Canary**: the first single server you change; if it breaks, you stop before anything else is affected.
- **`serial`**: Ansible's batch size per play run, such as `[1, 5, "20%"]`. **`forks`** is how many hosts Ansible talks to at once; it's a different thing.
- **Drain**: tell the load balancer to stop sending new requests to a server and let current ones finish.

**How a person would answer it out loud**

"Two rules: never touch everything at once, and stop at the first sign of trouble.

So the play uses `serial` with a growing batch: one canary server, then five, then 20% at a time. `max_fail_percentage: 0` means any failure aborts the rest of the rollout.

For each server, the play first drains it from the load balancer, with a task delegated to localhost that calls the load balancer's API. Then it patches, restarts the service and checks a real health endpoint, retrying for up to a minute. A health check that does real work, like touching the database, not just 'the process is running'. Only then does the server go back into the pool.

The patch steps sit in a `block` with a `rescue`, so if a server fails it stays out of the pool, we log what happened, and the rollout stops.

Before I start, I'd check capacity: with 20% of servers out, can the rest carry peak traffic? If not, the batch is smaller or we patch outside peak hours. And I'd run it on staging first and announce it to the on-call team."

**What they may ask next, and how to answer**

1. *What's the difference between `serial` and `forks`?* `forks` is how many hosts Ansible works on in parallel within a batch; `serial` decides how many hosts make up each batch that goes through the whole play.
2. *How exactly does `max_fail_percentage` work?* The play aborts when the failed share of the current batch is greater than the value; 0 means one failure is enough. `any_errors_fatal: true` is the stricter version: any failure stops all hosts immediately.
3. *How would you roll back?* For packages: keep the previous version and install it explicitly in `rescue`. For services, keep the old release directory or image and switch back. Rollback must be tested, not assumed.
4. *What if the load balancer has no API?* Stop the health-check endpoint so the balancer marks the server unhealthy, wait for connections to drain (`wait_for` with `state: drained`), then patch.
5. *How long should you wait while draining?* At least the longest normal request, or the balancer's connection-draining timeout; long-lived connections (websockets) need special handling.

**How to prepare**

- In the Ansible lab, write a play with `serial: [1, 2]` against the lab hosts, make the second batch fail on purpose, and watch the rollout stop.
- Memorise the shape: canary, grow, stop on failure, drain, change, verify, re-add.
- Know `block`/`rescue`/`always` in one sentence each.
- Prepare a story about a rollout that went wrong or nearly did, and what you'd now do differently.
:::

## A value set in `group_vars/prod.yml` is ignored on some hosts but not others. How do you find out why?

:::note In simple words
The same variable is set somewhere stronger for those hosts. Ask Ansible what each host actually sees, then find the second definition.
:::

- Run `ansible-inventory --host HOST` for a working and a failing host and compare; then `ansible-inventory --graph` to see group membership.
- Typical causes: a `host_vars/HOST` file, a more specific child group, play `vars:`, role `vars/` (which beat inventory), `set_fact` earlier in the play, or `-e` in the pipeline.
- Also check reserved names: a variable called `retries`, `name` or `environment` collides with task keywords (Ansible 2.19 warns).
- Fix by deleting the duplicate, not by adding a stronger override on top.
- Related: [Variables in depth](#ansible-7).

**Example:**
```text
$ ansible-inventory --host ma02 | grep max_threads
    "max_threads": 4                        # from host_vars/ma02.yml, beats group_vars/prod.yml
```

**Watch out:** `ansible-inventory` shows inventory-level values only; values from role `vars/`, play `vars`, `set_fact` and `-e` appear only at run time, so also print the variable with a `debug` task in the play.

:::say
I compare what a good and a bad host see with ansible-inventory --host, which almost always reveals a host_vars file or a more specific group defining the same variable. If the inventory looks right, I debug the variable inside the play to catch role vars, set_fact or extra vars. Then I remove the duplicate definition rather than stacking another override.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Inventory**: the list of hosts and groups Ansible manages.
- **`group_vars` / `host_vars`**: files of variables for a group or for one host.
- **Variable precedence**: when a variable is defined in more than one place, Ansible uses a fixed order to decide which wins. Host beats group, and extra vars (`-e`) beat everything.
- **`set_fact`**: a task that sets a variable during the run.

**How a person would answer it out loud**

"If it's ignored only on some hosts, those hosts are getting the same variable from somewhere stronger. The question is where.

I'd ask Ansible what each host actually sees. `ansible-inventory --host <good host>` and the same for a bad host, then compare. Very often a `host_vars` file for that host sets the variable, or the host is also in a more specific child group that sets it. `ansible-inventory --graph` shows the group membership.

If the inventory looks the same, the override happens at run time, so I'd add a `debug` task printing the variable inside the play. That catches role `vars/` (which beat inventory variables), play `vars`, a `set_fact` earlier in the play, or `-e` in the pipeline command.

I'd also check the variable name isn't a reserved word like `name` or `environment`.

The fix is to remove the duplicate definition so there's one source of truth, not to add an even stronger override on top. That just moves the problem."

**What they may ask next, and how to answer**

1. *Roughly, what's the precedence order?* From weakest: role defaults; inventory group vars (`all`, then parent groups, then child groups); host vars; play vars; role vars; task vars and `set_fact`; extra vars (`-e`) strongest.
2. *Two groups at the same level both set the variable; who wins?* They're merged alphabetically by group name, so the later name wins, unless you set `ansible_group_priority`.
3. *Where should defaults go in a role?* In `defaults/main.yml`, the weakest level, so users can override them; `vars/` is for values users shouldn't override.
4. *How do dictionaries merge?* By default a later definition replaces the whole dictionary; it doesn't merge keys. Use the `combine` filter if you need merging.
5. *How do you print one variable for one host quickly?* `ansible HOST -m debug -a var=max_threads`.

**How to prepare**

- In the Ansible lab, define the same variable in `group_vars/all`, `group_vars/prod` and `host_vars/<host>`, then predict and check the result for each host.
- Learn the precedence order as a short list of seven, weakest to strongest.
- Practise reading `ansible-inventory --graph` output.
- Prepare a story about debugging configuration that "should" have worked.
:::

## A Jenkins shared library change broke 300 pipelines at 9 a.m. How do you recover quickly, and how should library changes be released?

:::note In simple words
Every pipeline was using "whatever the library looks like right now". Point them back at the last good version, then make pipelines use fixed versions that you upgrade on purpose.
:::

- Recover: revert the library commit (or move the default version in the global library configuration back to the last good tag). Pipelines pick it up on their next run.
- Release properly: tag versions (`v2.3.0`), set the global default to a tag rather than `main`, and let pipelines pin `@Library('ma-lib@v2') _`. Breaking changes get a new major version and a migration note.
- Test the library itself: unit tests for `vars/` and `src/` (for example with JenkinsPipelineUnit), plus a few real canary pipelines that run against the library's pull request before merge.
- Related: [Shared libraries and testing pipelines](#jenkins-8).

**Example:**
```text
@Library('ma-lib@v2.3.0') _          // pinned: upgraded deliberately, one team at a time
maDeploy(servers: ['MA01', 'MA02'], environment: 'staging')
```

**Watch out:** "Allow default version to be overridden" lets pipelines choose versions, which is what you want; but keep the default pinned too, or every pipeline that does not pin still floats on `main`.

:::say
I'd recover by reverting the library change or setting the default version back to the last good tag, which fixes all pipelines on their next run. Then I'd treat the library like any shared dependency: tagged releases, a pinned default, major versions for breaking changes, unit tests plus canary pipelines on every library pull request, so no single merge can break 300 teams.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Jenkins shared library**: Groovy code in its own repository that many pipelines load, so common steps (build, deploy) are written once.
- **Default version**: the branch or tag Jenkins loads when a pipeline doesn't ask for a specific one. If it's `main`, every merge affects everyone immediately.
- **Pinning**: asking for a fixed version, as in `@Library('ma-lib@v2.3.0') _`.
- **Semantic versioning**: `MAJOR.MINOR.PATCH`; a new major version means "breaking change".

**How a person would answer it out loud**

"Recovery first, because 300 teams are blocked. The fastest fix is to revert the library commit, or change the library's default version in Jenkins' global configuration back to the last good tag. Pipelines pick it up on their next run, so I'd tell teams to re-run, and post in the incident channel what happened.

Then the real problem: every pipeline was effectively running 'whatever is on main right now'. I'd move to versioned releases:
- tag the library;
- set the global default to a tag, not a branch;
- let teams pin a version and upgrade deliberately;
- make breaking changes a new major version with a migration note.

And the library needs its own tests:
- unit tests for its steps, for example with JenkinsPipelineUnit;
- a few real canary pipelines that run against every library pull request before merge.

So a change is proven on a handful of pipelines before it can reach 300."

**What they may ask next, and how to answer**

1. *What is the Replay feature, and when would you use it?* It lets you re-run a build with edited pipeline or library code without committing, which is useful to test a fix quickly. It isn't a release process.
2. *What's the difference between a global (trusted) and a folder-level library?* Global libraries configured by admins run outside the Groovy sandbox, so they can do anything; that's why changes to them need review.
3. *`@Library` versus the `library` step?* `@Library` loads at compile time, before the pipeline runs; the `library` step loads dynamically during the run, so the version can come from a variable.
4. *How do you roll out a breaking change?* Release v3, keep v2 maintained for a period, publish a migration guide, migrate a few teams first, then announce a deadline.
5. *How would you notice this faster next time?* Alert on a sudden rise in failed builds across many jobs, and on errors from the library's own steps.

**How to prepare**

- Do the shared-library exercise in [Jenkins lesson 8](#jenkins-8): create a library with one step and load it with a pinned version.
- Be able to write the `@Library('name@tag') _` line from memory.
- Learn the semantic versioning rules in one sentence each.
- Prepare a story about a shared component (library, base image, template) that broke many teams, and the release process that fixed it.
:::

## A Jenkins pipeline takes 50 minutes and developers complain. Where do you look and what do you change?

:::note In simple words
Find which stages take the time, run independent ones at the same time, stop redoing work you already did, and do slow checks only where they matter.
:::

- Measure first: stage timings from the build log or the pipeline graph; often one stage (tests, image build, dependency download) is most of it.
- Run independent stages with `parallel` (unit tests, lint, security scan) and test combinations with `matrix` across agents.
- Stop repeating work: cache dependencies, build once and `stash`/archive the artifact instead of rebuilding per stage, use Docker layer caching.
- Run less: only the tests affected by the change on pull requests, the full suite on main or nightly; `when` conditions skip deploy stages on branches.
- Related: [Advanced declarative pipelines](#jenkins-7).

**Example:**
```text
stage('Checks') {
  parallel {
    stage('Unit')  { steps { sh './gradlew test' } }
    stage('Lint')  { steps { sh './gradlew lint' } }
    stage('Scan')  { steps { sh 'trivy fs --exit-code 1 .' } }
  }
}
```

**Watch out:** `parallel` only helps if there are enough executors; otherwise the branches queue and nothing gets faster. And an `input` step inside an agent block holds an executor while it waits for a human; put approvals outside `agent` blocks.

:::say
I'd measure the stage times first, because one stage usually dominates. Then run independent checks in parallel or as a matrix, build once and stash the artifact instead of rebuilding, cache dependencies, and use when conditions so branch builds skip the slow full suite and deploys. I'd also check executor capacity, because parallel stages that queue don't save anything.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Stage**: a named step of a pipeline, such as build, test or deploy. Jenkins shows how long each takes.
- **Agent / executor**: the machine (or container) that runs a pipeline, and the slots on it. More parallel work needs more executors.
- **`parallel` / `matrix`**: run several stages at the same time, or the same stage across combinations (for example three Java versions).
- **Cache / `stash`**: reuse downloaded dependencies between builds; pass a built file between stages instead of rebuilding it.

**How a person would answer it out loud**

"I'd start by measuring, because 50 minutes is usually one or two stages, not everything. The stage view or the timestamps in the log show where the time goes.

Then there are four kinds of fixes:
- **Run in parallel** what doesn't depend on each other: unit tests, lint and the security scan can run at once.
- **Stop redoing work**: build the artifact once and stash it for later stages, cache dependencies so every build doesn't download the internet, and use Docker layer caching for images.
- **Run less on pull requests**: the affected tests, or a fast subset, on each pull request, the full suite on main or nightly, and `when` conditions so branch builds skip deployment stages.
- **Fix the slow tests themselves**: split a big suite across agents, and fix or quarantine flaky tests that cause re-runs.

One thing I'd check before promising anything is executor capacity. Parallel stages only help if there are free agents; otherwise they just queue.

I'd agree a target with the developers, like under 10 minutes for pull request feedback, and track it, so it doesn't creep back up."

**What they may ask next, and how to answer**

1. *How do you cache dependencies on agents that are thrown away after each build?* A shared cache volume, a remote cache (an artifact repository proxy, a build-tool cache server), or prebuilt agent images that include common dependencies.
2. *A parallel branch failed; should the others continue?* For fast feedback, stop them (`failFast true` or `parallelsAlwaysFailFast()`); for a full report, let them finish.
3. *What do you do about flaky tests?* Measure which tests fail intermittently, quarantine them out of the blocking set with an owner and a deadline, and fix the cause (timing, shared state, order dependence). Never just add retries everywhere.
4. *Why does pipeline time matter to the business?* It's part of lead time for changes, one of the DORA metrics; slow feedback means larger batches and more risk.
5. *Where should an approval step go?* Outside an `agent` block, so it doesn't hold an executor while waiting for a person.

**How to prepare**

- In the [Jenkins lesson 7](#jenkins-7) lab, turn three sequential stages into a `parallel` block and compare the timings.
- Learn to read the stage view and the timestamps in a console log.
- Memorise the four categories: parallel, reuse, run less, fix slow tests.
- Prepare numbers from your own experience: "I cut the pipeline from X to Y minutes by…". Interviewers love a before-and-after.
:::

## Prometheus memory doubled overnight and it is close to being killed. What is the most likely cause and how do you find and fix it?

:::note In simple words
Someone added a label with too many different values, like a user ID, so Prometheus now stores millions of separate series. Find the metric with the most series and drop or fix that label.
:::

- Memory follows the number of active **series**, and series = every unique combination of label values. A new unbounded label (user ID, request ID, full URL, error text, pod name churn) multiplies them.
- Find it: `topk(10, count by (__name__) ({__name__=~".+"}))`, the TSDB status page (`/api/v1/status/tsdb`), or `promtool tsdb analyze`, which list the metrics and labels with the most series.
- Stop the bleeding: `metric_relabel_configs` to drop the label or the metric at scrape time, and `sample_limit` on the scrape job. Then fix the instrumentation so the value goes to logs or traces instead.
- Related: [PromQL in depth and cardinality](#monitoring-5), [Exporters and relabeling](#monitoring-7).

**Example:**
```text
metric_relabel_configs:
  - action: labeldrop
    regex: user_id                 # keep the metric, drop the unbounded label
```

**Watch out:** Client libraries can multiply series further (the Python client adds a `_created` series per label combination). And dropping a label at scrape time can create duplicate series that collide; it is a stop-gap, the code fix is the real one.

:::say
Memory scales with active series, so a sudden doubling almost always means a new high-cardinality label. I'd find it with a topk count by metric name or promtool tsdb analyze, stop it immediately with metric_relabel_configs and a sample_limit on that job, and then fix the instrumentation so per-user or per-request values go to logs or traces, not labels.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Time series**: one metric with one exact set of labels, such as `http_requests_total{route="/cart",status="200"}`. Each combination is stored separately.
- **Label**: a key-value tag on a metric. Every new value creates a new series.
- **Cardinality**: how many different series exist. High cardinality means too many series.
- **Relabeling**: rules Prometheus applies when scraping, which can drop labels or whole metrics before they're stored.

**How a person would answer it out loud**

"Prometheus memory mostly follows the number of active time series. If memory doubled overnight, the number of series probably doubled overnight, and the classic cause is a new label with unbounded values: a user ID, a request ID, a full URL with query strings, or an error message.

I'd find it quickly. The TSDB status page in the Prometheus UI, or `promtool tsdb analyze`, lists the metrics and labels with the most series. A `topk` query counting series per metric name works too. Then I'd check what was deployed yesterday that added that metric or label.

To stop the bleeding without waiting for a code fix, I'd add a `metric_relabel_configs` rule on that scrape job to drop the label or the metric, and a `sample_limit` so one target can't do this again. If Prometheus is about to be killed, raising its memory buys time, but that's not the fix.

Then the real fix is in the application: per-user or per-request detail belongs in logs or traces, not in metric labels. Labels should have a small, known set of values, like status code, route template or region."

**What they may ask next, and how to answer**

1. *How much memory does a series use?* Roughly a few kilobytes per active series, including indexes; a useful planning rule is that a million active series needs several gigabytes of memory. Measure on your own server.
2. *Does reducing retention help memory?* Not much. Retention mostly affects disk; memory is driven by active series in the recent head block.
3. *Why use the route template instead of the URL?* `/user/{id}` has one value; `/user/123`, `/user/124`… have millions.
4. *What is `sample_limit` and what happens when it's exceeded?* A per-scrape cap; if a target exposes more samples, the whole scrape fails and `up` becomes 0 for it, which is noisy but protects the server.
5. *How do you scale Prometheus when you legitimately have many series?* Shard by job or team, use recording rules to keep only aggregated series long-term, and use a horizontally scalable backend such as Thanos, Mimir or Cortex via remote write.

**How to prepare**

- In [Monitoring lesson 5](#monitoring-5), run the cardinality query and look at the TSDB status page.
- Practise writing a `labeldrop` relabel rule from memory.
- Learn the one-line definition: a series is a metric name plus a unique label set.
- Prepare a story about a monitoring cost or performance problem, and the label you removed.
:::

## During a datacentre outage, on-call received 400 pages in ten minutes. How would you redesign alerting so that doesn't happen again?

:::note In simple words
One problem should be one message. Group related alerts, hide symptom alerts while the root-cause alert is firing, and only page for things users feel.
:::

- **Group** in Alertmanager by what a human handles as one problem (`alertname`, `cluster` or `service`), with sensible `group_wait` and `group_interval`.
- **Inhibit**: while `DatacentreDown` or `ClusterDown` fires, suppress warnings and pages from the same `cluster` (the `equal` field is essential, or one outage silences everything).
- **Page on symptoms**, not causes: error rate and latency against SLOs page; CPU, disk and single-pod restarts become tickets.
- Test the routing tree with `amtool config routes test` in CI, and review every page in a weekly alert review: page, ticket, or delete.
- Related: [Alertmanager](#monitoring-6), [SLO burn-rate alerts](#monitoring-8).

**Example:**
```text
inhibit_rules:
  - source_matchers: [alertname="DatacentreDown"]
    target_matchers: [severity=~"warning|page"]
    equal: [datacentre]
```

**Watch out:** Inhibition only works if the root-cause alert exists and fires first; make sure there is a reliable "the whole thing is down" alert, for example from an external blackbox probe.

:::say
I'd make one incident produce one notification: group alerts by service and cluster, inhibit symptom alerts with an equal-scoped rule while the root-cause alert fires, and move cause-based alerts like CPU to tickets so only user-facing symptoms page. Routing gets tested with amtool in CI, and we review every page weekly to tune or delete it.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Alertmanager**: the service that receives alerts from Prometheus and decides who is notified, how and when.
- **Grouping**: combining many related alerts into one notification, for example all alerts from one cluster.
- **Inhibition**: while a "big" alert fires (the datacentre is down), automatically hide the "small" alerts it causes.
- **Symptom vs cause**: users feel symptoms (errors, slowness); causes are internal (high CPU, a full disk). Page on symptoms.

**How a person would answer it out loud**

"400 pages in ten minutes means on-call is reading a list instead of fixing the problem. The goal is: one incident, one notification, and only for things users feel.

First, grouping in Alertmanager. Group by what one person handles as one problem, usually the service or cluster, with a short `group_wait`, so related alerts that fire within seconds arrive together.

Second, inhibition. If there's a 'datacentre down' or 'cluster down' alert, it should suppress the warnings and pages from that same datacentre, using the `equal` field so we only hide alerts from the affected place, not everything.

Third, review what pages at all. Page on symptoms tied to service level objectives, like error rate and latency. CPU, disk and a single pod restarting become tickets, not pages.

Then I'd make it stay fixed: test the routing configuration in CI with `amtool`, have a reliable root-cause alert from an external probe so inhibition can work, and hold a weekly review of every page. Each one gets 'keep', 'make it a ticket' or 'delete'."

**What they may ask next, and how to answer**

1. *What do `group_wait`, `group_interval` and `repeat_interval` mean?* Wait before sending the first notification of a new group (default 30 s); wait before sending updates about new alerts in the group (default 5 min); resend if still firing (default 4 h).
2. *Silence vs inhibition?* A silence is manual and time-limited (planned maintenance); inhibition is an automatic rule that applies whenever the source alert fires.
3. *What if the monitoring system itself is down?* A "dead man's switch" (Watchdog) alert that always fires; an external service pages if it stops arriving.
4. *How do you measure whether on-call is healthy?* Pages per shift, pages at night, how many pages led to action, and time to acknowledge; a page that never needs action should be deleted.
5. *What's the risk of inhibition?* A wrong rule can hide a real, unrelated problem; scope it tightly with `equal` and test it.

**How to prepare**

- In [Monitoring lesson 6](#monitoring-6), set up grouping and one inhibition rule, then fire both alerts and see one notification.
- Memorise the three timers and their defaults.
- Learn the phrase "page on symptoms, ticket on causes".
- Prepare a story about an alert storm or noisy on-call rota and what you changed.
:::

## Replace "page if the error rate is above 1% for 5 minutes" with SLO-based alerting for a 99.9% availability SLO. What exactly do you alert on?

:::note In simple words
Alert on how fast you are using up the allowed failures. Fast burning pages someone now; slow burning creates a ticket; small blips do nothing.
:::

- Error budget = 1 − 0.999 = 0.1% of requests over 30 days. **Burn rate** = current error ratio ÷ 0.001.
- Multi-window, multi-burn-rate: **page** when the burn rate is above 14.4 over 1 hour **and** over 5 minutes (2% of the monthly budget in an hour); **ticket** when above 6 over 6 hours and 30 minutes.
- The long window makes the alert significant; the short window makes it stop quickly after recovery.
- Use recording rules for the error ratios per window and test the rules with `promtool test rules` against an outage, a slow leak and a short blip.
- Related: [Logs, traces and SLO burn-rate alerts](#monitoring-8).

**Example:**
```text
- alert: ArchiveErrorBudgetFastBurn
  expr: job:errors:ratio_rate1h > (14.4 * 0.001) and job:errors:ratio_rate5m > (14.4 * 0.001)
  labels: {severity: page}
```

**Watch out:** A threshold alert of "1% for 5 minutes" pages on short blips the budget can easily absorb and can be slow for a total outage. And an SLO nobody agreed with changes nothing: agree the target with the product owner first.

:::say
With a 99.9% SLO the budget is 0.1% of requests, so I alert on burn rate, error ratio divided by 0.001. Page when it's above 14.4 over both one hour and five minutes, which is two percent of the monthly budget in an hour, and ticket when it's above 6 over six hours and thirty minutes. I'd prove it with promtool tests for an outage, a slow leak and a blip, so it pages fast for real outages and stays quiet for noise.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **SLI**: the measurement, for example the share of requests that succeed. **SLO**: the target, such as 99.9% over 30 days.
- **Error budget**: what the target allows to fail: 0.1% of requests, about 43 minutes of full outage in 30 days.
- **Burn rate**: how fast you're using the budget. Burn rate 1 uses exactly the whole budget in 30 days; burn rate 10 uses it in 3 days.
- **Multi-window**: check the same burn rate over a long and a short window, and alert only when both agree.

**How a person would answer it out loud**

"With a 99.9% SLO, the error budget is 0.1% of requests over 30 days. Instead of a fixed threshold, I alert on burn rate: the current error ratio divided by 0.001.

The standard set-up has two tiers. Page someone when the burn rate is above 14.4 over the last hour *and* the last five minutes. 14.4 is chosen because at that speed you burn 2% of the monthly budget in one hour, which is worth waking someone for. Open a ticket when it's above 6 over six hours and thirty minutes, about 5% of the budget in six hours, a slow leak.

Why two windows each time? The long window makes sure it's significant and not a blip. The short window makes the alert clear quickly once the problem is fixed, so you don't get paged for an hour after recovery.

I'd build it with recording rules for the error ratio per window, and test the rules with `promtool` against three cases: a full outage, a slow leak and a short spike. It should page, ticket and do nothing, in that order.

Before any of this, I'd agree the 99.9% with the product owner. An SLO nobody agreed with doesn't change decisions."

**What they may ask next, and how to answer**

1. *Where does 14.4 come from?* 2% of a 30-day budget in 1 hour: 30 days is 720 hours, so 0.02 × 720 = 14.4. Similarly 5% in 6 hours gives 0.05 × 720 / 6 = 6.
2. *How long until the budget is gone at burn rate 14.4?* 720 / 14.4 = 50 hours, about two days.
3. *What do you do when the budget is exhausted?* Follow an error budget policy agreed in advance: slow or freeze risky releases and spend time on reliability until it recovers.
4. *What about very low-traffic services?* Ratios jump with tiny numbers; use longer windows, combine with synthetic probes, or require a minimum request count.
5. *Why not alert at 99.9% directly?* A short dip below 99.9% may use a tiny part of the budget; burn rate measures how much it matters.

**How to prepare**

- Work through [Monitoring lesson 8](#monitoring-8)'s burn-rate exercise with the `promtool` tests.
- Practise the arithmetic once on paper: budget minutes, 14.4 and 6. Being able to derive them impresses more than remembering them.
- Read the "alerting on SLOs" chapter of Google's SRE Workbook (free online).
- Prepare an opinion on choosing an SLO: start from what users notice and from current performance.
:::

## A dashboard shows "p99 latency across all instances" by averaging each instance's p99. Why is that wrong, and what is the correct query?

:::note In simple words
You cannot average percentiles. Add up the raw histogram buckets from all instances first, then work out the percentile once.
:::

- An average of percentiles is not a percentile: a quiet instance with a low p99 pulls the average down even if most traffic is slow.
- Correct: `histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))`, keeping `le` in the aggregation (without it the query returns nothing).
- Summaries (client-side quantiles) cannot be aggregated at all; use histograms when you need fleet-wide percentiles.
- Bucket boundaries should sit around your SLO threshold, because the estimate interpolates inside a bucket.
- Related: [PromQL in depth](#monitoring-5).

**Example:**
```text
# wrong: avg(histogram_quantile(0.99, sum by (le, instance) (rate(x_bucket[5m]))))
# right:
histogram_quantile(0.99, sum by (le) (rate(x_bucket[5m])))
```

**Watch out:** With few requests per window, a p99 is based on very few slow requests and jumps around; use a longer window or a lower percentile for low-traffic services.

:::say
Percentiles don't average, because each instance's p99 ignores how much traffic it served. The correct way is to sum the bucket rates across instances, keeping the le label, and compute histogram_quantile once. That's also why we use histograms rather than summaries for anything we need to aggregate across a fleet.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Percentile (p99)**: the value 99% of requests are faster than. It describes the slow tail that users notice.
- **Histogram**: counts of requests in buckets, such as "under 0.1 s", "under 0.25 s"… In Prometheus each bucket is a series with a label `le` ("less than or equal").
- **`histogram_quantile`**: estimates a percentile from bucket counts.
- **Summary**: an alternative that computes percentiles inside each application. These can't be combined across instances.

**How a person would answer it out loud**

"Percentiles can't be averaged. Imagine ten instances: nine are quiet with a p99 of 50 milliseconds, and one handles most of the traffic with a p99 of two seconds. The average of the p99s is about 250 milliseconds, but most users are seeing two seconds. The average ignores how much traffic each instance served.

The correct way is to combine the raw data first. Sum the rate of each histogram bucket across all instances, keeping the `le` label, and then calculate the percentile once:
`histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))`.

Two more points I'd mention. This only works with histograms; client-side summaries can't be aggregated, which is why we use histograms for anything fleet-wide. And the estimate is only as good as the buckets, so put bucket boundaries around the SLO threshold, for example right at 300 milliseconds if that's the target."

**What they may ask next, and how to answer**

1. *Why `rate()` before `sum`?* Bucket values are ever-increasing counters per instance; `rate` turns each into per-second values and handles restarts, then summing is valid. Summing raw counters first breaks on restarts.
2. *Why is `le` needed in `sum by`?* `histogram_quantile` needs the buckets; if you sum them away, there's nothing to estimate from.
3. *Is the result exact?* No. It interpolates linearly inside a bucket, so with wide buckets the answer may be off by a lot. Native histograms in newer Prometheus versions use many fine buckets automatically.
4. *Why not use the average latency?* The mean hides the tail; a few very slow requests can hurt many users (each page makes many requests) while the mean looks fine.
5. *What if you need a percentile per route?* `sum by (le, route)`, keeping in mind the cardinality cost.

**How to prepare**

- In [Monitoring lesson 5](#monitoring-5), run both the wrong and the right query against the lab data and compare.
- Work out the ten-instance example on paper so you can explain it in 30 seconds.
- Be able to write the correct query from memory.
- Prepare an example of a dashboard you fixed or a metric you added, and why.
:::

## The nightly backup stopped running two weeks ago and nobody noticed, although an alert existed on "backup failures". Why, and how do you monitor batch jobs properly?

:::note In simple words
A job that never starts never fails, so a "failure" alert stays quiet. Alert when the last success is too old instead.
:::

- Have the job record its **last success timestamp** (node_exporter textfile collector, or the Pushgateway for short-lived jobs), written atomically on success only.
- Alert on age: `time() - backup_last_success_timestamp_seconds > 26 * 3600` (a little more than the schedule, so one late run does not page).
- Add `absent(backup_last_success_timestamp_seconds)` so a host that stops reporting is caught too.
- Related: [Exporters, service discovery and Kubernetes](#monitoring-7), [PromQL in depth](#monitoring-5).

**Example:**
```text
- alert: BackupTooOld
  expr: time() - ma_backup_last_success_timestamp_seconds > 26*3600
        or absent(ma_backup_last_success_timestamp_seconds)
  labels: {severity: ticket}
```

**Watch out:** Write the `.prom` file to a temporary name and rename it, or the exporter can read half a file. And check the backup can actually be restored; a timestamp proves the job finished, not that the backup is usable.

:::say
A failure alert can't catch a job that never runs, so I'd have every batch job publish a last-success timestamp and alert when its age exceeds the schedule plus a margin, plus an absent() check for hosts that disappear. And because a finished job isn't the same as a good backup, a regular restore test is part of the monitoring.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Batch job**: a program that runs on a schedule (cron), does its work and exits, such as a nightly backup.
- **Absence of a signal**: a job that never starts produces no errors, so "alert on failures" stays silent.
- **Last-success timestamp**: a metric the job writes only when it succeeds, recording the time.
- **Textfile collector / Pushgateway**: ways for short-lived jobs to publish metrics, because Prometheus can't scrape a job that has already exited.

**How a person would answer it out loud**

"The alert watched for failures, but a job that never runs never fails. The cron entry was probably lost when the server was rebuilt, or the scheduler was disabled. So the alert was silent precisely when it mattered.

The fix is to monitor for success, not failure. The backup job writes a 'last success timestamp' metric when it finishes successfully, using node_exporter's textfile collector or a Pushgateway. The alert says: if the time since the last success is more than 26 hours, for a daily job, raise it. The extra two hours stop a slightly late run from paging. I'd add an `absent()` check too, so a server that stops reporting at all is caught.

And I'd go one step further, because a finished job isn't the same as a usable backup. Regularly restore a backup to a test system and check the data. Ideally that's automated and monitored the same way: 'last successful restore test' is also a timestamp."

**What they may ask next, and how to answer**

1. *Why write the file atomically?* The exporter may read a half-written file; write to a temporary file and `mv` it, which is atomic on the same filesystem.
2. *What's wrong with the Pushgateway?* It keeps the last pushed value forever, so a dead job looks alive unless you alert on the timestamp. It's also a single point of failure, and it isn't meant for service metrics.
3. *What are RPO and RTO?* Recovery point objective: how much data you can afford to lose (for a nightly backup, up to 24 hours). Recovery time objective: how long a restore may take.
4. *How else could you detect a missed job?* Cron monitoring services that expect a "check-in" ping from the job, which is the same idea: alert on the missing success.
5. *How do you test restores without a lot of manual work?* A scheduled job restores the latest backup to a scratch database, runs a few sanity queries, records success and tears down.

**How to prepare**

- In [Monitoring lesson 7](#monitoring-7), write a textfile metric from a shell script and query `time() - metric`.
- Memorise the phrase "alert on missing success, not on failure".
- Know RPO and RTO definitions.
- Prepare a story about a backup or restore: did you ever restore for real, and what did you learn?
:::

## An outage lasted 40 minutes, but the alert you wrote for exactly this situation never fired. How do you find out why, and prevent it next time?

:::note In simple words
The alert probably had a typo or a wrong assumption, so it could never be true. Check the rule against the data from the outage, then add tests so rules are proved to fire before they are trusted.
:::

- Replay: run the alert expression in the Prometheus UI over the outage window. Typical findings: a label value typo (`route="/check-out"`), a metric renamed in a release, a `for:` longer than the outage, a rate over a window shorter than four scrape intervals, or no data at all (the service was down, so `rate()` returned nothing).
- Check delivery too: did Prometheus fire it (ALERTS metric) but Alertmanager route it to the wrong receiver or a silence hide it?
- Prevent: `promtool test rules` in CI with synthetic series for "should fire" and "should not fire"; `amtool config routes test` for routing; and alerts on `up == 0` or `absent()` so missing data is itself an alert.
- Related: [PromQL in depth: testing rules](#monitoring-5), [Alertmanager](#monitoring-6).

**Example:**
```text
alert_rule_test:
  - eval_time: 50m
    alertname: ShopCheckoutErrors
    exp_alerts:
      - exp_labels: {severity: page}
```

**Watch out:** An alert that has never fired in production is untested code. Schedule chaos drills or synthetic failures that make critical alerts fire on purpose.

:::say
I'd replay the expression over the outage window to see whether it was ever true, which usually exposes a label typo, a renamed metric, a for duration longer than the outage or missing data. Then I'd check the Alertmanager side for routing or silences. The prevention is treating rules as code: promtool unit tests in CI that prove each alert fires and stays quiet when it should, plus up and absent alerts for missing data.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Alert rule**: a PromQL expression that, when true for long enough (`for:`), fires an alert.
- **Pending vs firing**: an alert is "pending" while the expression is true but `for:` hasn't elapsed, then "firing".
- **Scrape interval**: how often Prometheus collects metrics (for example every 15 s); `rate()` needs several samples in its window.
- **`promtool test rules`**: unit tests for alert rules using made-up series. It's like a test suite for alerts.

**How a person would answer it out loud**

"An alert that didn't fire is a bug. I'd debug it like one, starting with the evidence.

First, replay it. I'd paste the alert's expression into the Prometheus UI and graph it over the outage window. Was it ever true? Common findings:
- a label typo, like `/check-out` instead of `/checkout`;
- a metric renamed in a release;
- a `for:` of 45 minutes on a 40-minute outage;
- a `rate()` window too short to have enough samples;
- or no data at all, because the service was completely down, so the expression returned nothing instead of 'high errors'.

If it was true, the problem is on the delivery side. Check the `ALERTS` metric to see whether Prometheus fired it, then Alertmanager for routing, a wrong receiver or an active silence.

To prevent it, I'd treat alert rules as code. `promtool test rules` in CI, with synthetic data for 'should fire' and 'should not fire'. Routing tests with `amtool`. Alerts on `up == 0` and `absent()`, so 'no data' is itself an alert. And for critical alerts, a game day where we break something on purpose to see the page arrive."

**What they may ask next, and how to answer**

1. *How long should a `rate()` window be?* At least four times the scrape interval, so 1 minute at 15-second scrapes; 5 minutes is a common safe choice.
2. *What's the trade-off with `for:`?* Longer `for:` reduces noise from blips but delays the page; choose it from how long users can tolerate the problem.
3. *Why did "no data" not trigger the alert?* A comparison like `rate(errors) > 0.05` with no series returns an empty result, which is "not firing", so absence needs its own alert.
4. *How does a `promtool` rule test look?* Input series with values over time, an evaluation time, and the alerts you expect at that time, with their labels.
5. *Who should own an alert?* The team that owns the service; every alert should have a runbook link and an owner label.

**How to prepare**

- In [Monitoring lesson 5](#monitoring-5), write a rule and a `promtool` test, then break the label in the rule and watch the test fail.
- Learn the `rate` window rule of thumb and the pending state.
- Practise a short incident review structure: timeline, why the alert didn't fire, fix, prevention.
- Prepare a post-incident story where monitoring itself was part of the problem.
:::

## A Git repository has grown to 6 GB and clones take 20 minutes. What happened, and how do you fix it without losing history?

:::note In simple words
Someone committed big files, and Git keeps every version of every file forever. Find them, move them out of history to proper storage, and stop new ones getting in.
:::

- Find the culprits: `git count-objects -vH`, then list the largest blobs in history (`git rev-list --objects --all` with `git cat-file --batch-check`), often binaries, datasets, build outputs or vendored dependencies.
- Fix going forward: Git LFS for binaries that belong in the project, `.gitignore` for build output, and a pre-receive or CI check that rejects files over a size limit.
- To actually shrink the repository you must rewrite history (`git filter-repo --strip-blobs-bigger-than 10M`): coordinate with everyone, because every commit ID changes and all clones must be re-cloned.
- Short-term relief without rewriting: shallow or partial clones (`--depth 1`, `--filter=blob:none`) for CI.
- Related: [Bisect, blame and Git internals](#git-8).

**Example:**
```text
git rev-list --objects --all \
 | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
 | awk '$1=="blob" && $3 > 10000000 {print $3, $4}' | sort -rn | head
```

**Watch out:** A history rewrite also changes commit IDs referenced in tickets, release notes and deployments; tag the old history and announce a freeze before you do it.

:::say
Git stores every version of every file, so a few large binaries committed over the years make every clone pay for them. I'd list the largest blobs in history, move legitimate binaries to Git LFS, block new large files with a size check, and only if needed rewrite history with git filter-repo in a coordinated freeze. For CI, partial or shallow clones give immediate relief without any rewrite.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Blob**: Git's stored copy of a file's content. Every version of every file ever committed is kept.
- **Packfile**: Git's compressed storage. Binary files (images, zips, datasets) compress badly and change completely each version.
- **Git LFS**: stores large files outside the repository; Git keeps a small pointer file instead.
- **History rewrite**: rebuilding all commits without certain files. All commit IDs change, so everyone must re-clone.

**How a person would answer it out loud**

"Git keeps every version of every file forever, and clones download all of it. So a 6 GB repository usually means someone committed big binary files over time: build outputs, zip files, datasets, videos, vendored dependencies. Even if they were deleted later, they're still in history.

First I'd measure: `git count-objects -vH` for the size, and a `rev-list` plus `cat-file` pipeline to list the largest files anywhere in history, with their paths.

Then two parts. Going forward, I'd stop it growing: binaries that belong in the project go to Git LFS, build outputs go in `.gitignore`, and a server-side or CI check rejects files over a size limit.

To actually shrink the repository, I'd need to rewrite history with `git filter-repo`, for example stripping blobs over 10 MB. That changes every commit ID, so it's a coordinated event: announce a freeze, tag the old history for reference, rewrite, force-push once, and everyone re-clones.

For immediate relief without a rewrite, CI can use shallow or partial clones: `--depth 1`, or `--filter=blob:none`, which fetches file contents only when needed.

One special case: if any of those big files contained secrets, rotate them first. Rewriting history doesn't un-leak them."

**What they may ask next, and how to answer**

1. *Shallow clone vs partial clone?* Shallow (`--depth 1`) fetches only recent commits; partial (`--filter=blob:none`) fetches all commits but downloads file contents on demand. Partial behaves better for normal development.
2. *How does Git LFS work?* The repository stores a pointer file with the large file's hash; the LFS server stores the content; a Git hook downloads it at checkout.
3. *Why not just delete the files in a new commit?* That removes them from the latest version only; history still contains them, so clones stay big.
4. *Does `git gc` help?* It compresses and removes unreachable objects, but it can't remove objects that history still references.
5. *What's the risk of `filter-repo` on a busy team?* Open pull requests and old clones still have the old history; someone pushing an old branch can bring the big files back. Hence the freeze, the re-clone and a server-side block.

**How to prepare**

- In [Git lesson 8](#git-8), run the largest-blobs pipeline on a test repository where you committed a large file and then deleted it.
- Install `git filter-repo` in the lab and shrink that test repository, comparing `count-objects` before and after.
- Know the difference between shallow and partial clones in one sentence each.
- Prepare a story about cleaning up a repository or a CI speed-up from clone settings.
:::

## An Ansible playbook reports "changed" on every run even when nothing changed, and its handler restarts the service every time. Why is that a problem and how do you fix it?

:::note In simple words
If everything always says "changed", you cannot tell when something really changed, and the service is restarted for no reason every run. Make tasks report the truth.
:::

- Usually `command`/`shell` tasks (always "changed" by default) or templates that render differently each run (a timestamp, unordered dictionaries).
- Fix: use real modules where they exist (`lineinfile`, `template`, `service`); add `changed_when:` with a real rule to command tasks (for example `changed_when: "'updated' in result.stdout"`) or `changed_when: false` for read-only checks; remove non-deterministic content from templates.
- Prove it: run twice; the second run must report `changed=0`. Add this idempotency check to CI (Molecule does it by default).
- Related: [Errors, rolling updates and quality](#ansible-8), [Variables, templates and handlers](#ansible-3).

**Example:**
```text
- name: Check queue length (read-only)
  ansible.builtin.command: /opt/ma/bin/queue-length
  register: q
  changed_when: false
```

**Watch out:** `ansible-lint` flags `command` and `shell` tasks without `changed_when` (rule `no-changed-when`); run it in CI so the problem cannot come back.

:::say
A playbook that always reports changed hides real changes and here restarts the service every run. I'd replace shell commands with proper modules, give the remaining command tasks a real changed_when, make templates deterministic, and prove idempotency by running twice and expecting changed equals zero, with ansible-lint and a second-run check in CI.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Idempotent**: running it twice gives the same result as running it once, and the second run changes nothing.
- **"changed"**: Ansible's report that a task modified the system. Handlers (like "restart service") run only when a task reports changed.
- **`command` / `shell` modules**: run any command. Ansible can't know whether it changed anything, so it reports "changed" every time unless you tell it otherwise.
- **`changed_when`**: a rule that tells Ansible when a task really changed something.

**How a person would answer it out loud**

"It's a problem for two reasons. Practically, the handler restarts the service on every run, so every Ansible run causes a small outage for no reason. And it destroys the signal: if everything always says 'changed', you can't see when something actually changed, which is the main way you'd notice drift or a real change.

The usual cause is `command` or `shell` tasks, which Ansible always reports as changed, because it can't know what the command did. The other common cause is a template that renders differently every time, like a timestamp in a header comment, or a dictionary printed in a different order.

The fix:
- use real modules where they exist, like `lineinfile`, `template`, `service` or `package`, because they check before changing;
- for commands that are genuinely needed, add `changed_when` with a real rule, or `changed_when: false` for read-only checks;
- or use the `creates` argument so the command is skipped when its output file already exists;
- for templates, remove anything that varies per run.

Then prove it: run the playbook twice, and the second run must show `changed=0`. I'd add that idempotency check to CI, which Molecule does by default, and turn on the `ansible-lint` rule that flags command tasks without `changed_when`."

**What they may ask next, and how to answer**

1. *When do handlers run?* Once, at the end of the play (or at `meta: flush_handlers`), and only if a task that notifies them reported changed; several notifications still mean one run.
2. *What does `--check --diff` do?* A dry run that reports what would change and shows file differences, useful before risky runs. Command tasks are skipped in check mode unless marked safe.
3. *How do you make a `command` task idempotent without parsing output?* `creates:` or `removes:` arguments, which skip the task if a path exists or doesn't.
4. *What is Molecule?* A testing framework for Ansible roles: it creates a test machine or container, applies the role, runs it again to check idempotency, and runs verification tests.
5. *Why is a restart on every run risky even if it's quick?* Dropped connections, cold caches, and if the new configuration is broken, every run can take the service down.

**How to prepare**

- In [Ansible lesson 8](#ansible-8), write a `command` task, run the play twice, then fix it with `changed_when` and see `changed=0` on the second run.
- Learn the definition of idempotent in one plain sentence.
- Know three ways to fix a command task: a real module, `changed_when`, `creates`.
- Prepare a story about making automation safe to re-run.
:::

## Design the CI/CD controls so that nobody can deploy infrastructure changes to production that were not reviewed. Which controls, at which step?

:::note In simple words
Code goes in only through reviewed pull requests, the plan that was reviewed is the exact plan that gets applied, and only the pipeline, not people, holds the production credentials.
:::

- **Source**: protected main branch, required reviews (with code owners for infrastructure folders), signed commits if required, no force-push.
- **Plan**: CI runs `fmt -check`, `validate`, `tflint`, policy checks (for example OPA or Checkov) and `terraform plan -out=tfplan`; the plan output is posted on the pull request.
- **Apply**: after merge, a job applies **that saved plan** (`terraform apply tfplan`), behind an environment approval for production; the apply fails if the state changed since the plan.
- **Access**: only the pipeline's identity (short-lived OIDC credentials) can change production; humans get read-only, with break-glass access audited.
- Related: [Workflow, testing and teams](#terraform-6), [Import, state surgery and debugging](#terraform-9), [Advanced pipelines: approvals](#jenkins-7).

**Example:**
```text
plan (on PR):  terraform plan -out=tfplan  -> artifact + comment on the PR
apply (main):  input/approval -> terraform apply tfplan     # applies exactly what was reviewed
```

**Watch out:** Re-planning at apply time defeats the review: the new plan can differ from the one people approved. Apply the saved plan or block when they differ.

:::say
I'd make the reviewed plan the only thing that can reach production: protected branches with required reviews, CI that lints, policy-checks and saves a plan posted on the pull request, and an approval-gated job that applies exactly that saved plan. Only the pipeline's short-lived OIDC identity can write to production; people get read-only and an audited break-glass path.
:::

:::answer Prepare from zero: what to learn, how to say it, what they ask next
**Learn these first**

- **Pull request with required review**: a change can only reach the main branch after someone else approves it.
- **Saved plan**: `terraform plan -out=tfplan` writes the exact list of changes to a file; `terraform apply tfplan` applies exactly that and nothing else.
- **OIDC credentials**: the pipeline proves its identity to the cloud and gets short-lived credentials, so no long-lived keys are stored anywhere.
- **Break-glass access**: an emergency way for humans to get admin access, logged and reviewed afterwards.

**How a person would answer it out loud**

"I'd make it so the only path to production is a reviewed plan applied by the pipeline, and build controls at each step.

At the source, the main branch is protected. Every change needs a pull request with review, code owners for the infrastructure folders, and no force-pushes.

At the plan stage, CI runs format and validation checks, a linter, and policy checks, for example 'no public storage buckets' or 'databases must be encrypted', with a tool such as OPA or Checkov. Then it runs `terraform plan -out` and posts the plan on the pull request, so reviewers approve the actual changes, not just the code.

At apply, after merge, a job applies that exact saved plan, behind a manual approval for production. If the state changed since the plan was made, Terraform refuses to apply the stale plan, which is what we want.

Access is the part people forget. Only the pipeline's identity can change production, using short-lived OIDC credentials. Engineers have read-only access, plus a break-glass role for emergencies that's logged and reviewed. Without that, all the pipeline controls can be bypassed from a laptop.

Finally, a scheduled drift check tells us if something changed outside the process."

**What they may ask next, and how to answer**

1. *Why is re-planning at apply time a problem?* The new plan may differ from the reviewed one (someone else merged, or something drifted), so you'd apply changes nobody reviewed.
2. *How does OIDC from CI to the cloud work?* The CI system issues a signed token describing the job (repository, branch); the cloud trusts that issuer and swaps the token for short-lived credentials, restricted to, say, the main branch of one repository.
3. *What would you put in policy as code?* Rules that must never be broken: encryption on, no public access, required tags, allowed regions and instance sizes, no deletion of protected resource types.
4. *What about urgent fixes at 3 a.m.?* Break-glass access, used rarely, logged, and followed by a pull request that brings the code back in line with reality.
5. *How does this map to compliance requirements?* It gives separation of duties (author ≠ approver), an audit trail (pull request, plan, approval, apply logs) and least privilege.

**How to prepare**

- In [Terraform lesson 6](#terraform-6), run `plan -out` and `apply tfplan`, then change state between them and see the stale-plan error.
- Draw the four boxes (source, plan, apply, access) on paper with one control each. Interviewers often ask you to sketch it.
- Read your CI platform's page on OIDC to your cloud.
- Prepare a story about adding a control (a review rule, a policy check) and the problem it prevented.
:::
