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

## `terraform plan` suddenly wants to replace the production database, and nobody changed its code. What do you do?

:::note In simple words
Stop. Find out what Terraform thinks changed before anything is applied, because "replace" on a database means deleting it.
:::

- Read the plan line marked `# forces replacement`: it names the exact argument. Typical causes: someone changed the resource in the console (drift), a provider upgrade changed a default, a variable changed (an engine version, a subnet), or a module version moved.
- `terraform plan -refresh-only` shows what changed outside Terraform without proposing changes.
- Fix the cause: update the code to match reality, pin the provider or module version back, or use `lifecycle { ignore_changes = [...] }` for attributes another system legitimately manages.
- Guard rails: `prevent_destroy = true` on databases, plans reviewed in pull requests, and CI that fails when a plan contains a delete of a protected resource type.
- Related: [Import, state surgery and drift](#terraform-9), [Guard rails](#terraform-8).

**Example:**
```text
  # aws_db_instance.archive must be replaced
-/+ resource "aws_db_instance" "archive" {
      ~ engine_version = "15.4" -> "16.1" # forces replacement
```

**Watch out:** Never run `apply -auto-approve` in a pipeline for production without a reviewed, saved plan (`plan -out=tfplan`, then `apply tfplan`). The saved plan is what makes "I reviewed it" mean something.

:::say
I don't apply anything. I read the forces-replacement line to see which argument changed and run a refresh-only plan to see whether it's drift from the console, a provider default or a variable change, then fix the code or pin the version so the plan is clean. Databases also get prevent_destroy, and production applies only ever run a reviewed saved plan.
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
