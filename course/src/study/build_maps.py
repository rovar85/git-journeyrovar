"""Authoring file for the per-track study material (map, tips, docs, round-2 drills).
Run:  python3 src/study/build_maps.py   -> writes src/study/maps.json
Lesson numbers refer to the lesson number inside the track (the lesson list on each track page)."""
import json, os
H = lambda label, text, *lessons: {"label": label, "text": text, "lessons": list(lessons)}
D = lambda label, url: {"label": label, "url": url}

M = {}

M["linux"] = dict(
 title="One command, from keyboard to running service",
 intro="Trace what happens when you type a command and when a service misbehaves. Every Linux topic sits on one of these hops.",
 hops=[
  H("Shell", "You type; the shell parses quotes, expands variables and globs, finds the program through PATH, runs it, returns an exit code.", 1),
  H("Files and paths", "One tree from /. Absolute vs relative paths, links, inodes, what lives in /etc /var /home /proc.", 2),
  H("Streams and pipes", "stdin, stdout, stderr, redirection and pipes connect small tools; grep sed awk sort cut shape the text.", 3, 4),
  H("Permissions", "User, group, other; rwx as 4-2-1; umask; sudo; setuid. Who may touch this file or run this program?", 5),
  H("Processes", "Every program is a PID with a parent; signals, jobs, priorities, /proc show and control them.", 6),
  H("Packages and services", "Install with apt/dnf; run with systemd units; read logs with journalctl.", 7),
  H("Disks", "Block devices, filesystems, mounts, df/du, archives and compression.", 8),
  H("Automation", "Scripts, cron, ssh keys, environment variables: make it repeatable.", 9, 10),
  H("Troubleshooting and containers", "Triage CPU, memory, disk, network in a fixed order; containers are namespaces plus cgroups.", 11, 12),
 ],
 tips=[
  "Look up before you google: man -k keyword (or apropos), then COMMAND --help | less. Searching inside man pages with /pattern is a skill worth ten minutes.",
  "Ctrl-R searches your shell history; sudo !! re-runs the last command with sudo; Alt-. pastes the last argument.",
  "Start every script with set -euo pipefail and run it through shellcheck. Most script bugs are unquoted variables.",
  "When a service fails: systemctl status NAME shows the last log lines, journalctl -u NAME -e jumps to the end, and -f follows.",
  "Turn the mouse on in Vim with :set mouse=a (and :set number). Know how to leave: :q! quits without saving, ZZ saves and quits.",
  "Read permissions as three numbers: 7=rwx, 6=rw-, 5=r-x, 4=r--. Check with stat -c '%a %U:%G' file.",
 ],
 docs=[D("Linux challenges in this course", "#linux-14"), D("Bandit wargame (OverTheWire)", "https://overthewire.org/wargames/bandit"), D("CMD Challenge", "https://cmdchallenge.com"), D("man pages online (man7.org)", "https://man7.org/linux/man-pages/"), D("GNU Bash manual", "https://www.gnu.org/software/bash/manual/bash.html"), D("systemd.service manual", "https://man7.org/linux/man-pages/man5/systemd.service.5.html")],
 round2=["Break a service on purpose (wrong path in the unit file, wrong permissions on a config) and fix it using only systemctl and journalctl.",
         "Explain out loud what happens for: cat access.log | grep ' 500 ' | sort | uniq -c > out.txt (which process writes where).",
         "Write a script that checks disk, memory and a service, exits non-zero on trouble, and runs from cron.",
         "Re-do the Troubleshooting lesson from a blank page, in the same order, without notes."],
)

M["networking"] = dict(
 title="One packet, from your app to another machine",
 intro="Follow a single request down the stack and across the wire. Each networking topic is a hop on the path.",
 hops=[
  H("Application name", "You use a name (service.example.com). DNS turns it into an IP address.", 6),
  H("Socket and port", "The app opens a TCP or UDP socket to IP:port; ports select the service.", 5),
  H("Transport (TCP)", "Three-way handshake, ordering, retransmission, timeouts; states you read with ss.", 5),
  H("IP and subnet decision", "Is the destination on my subnet? Masks and CIDR decide local delivery or gateway.", 1, 2),
  H("Routing", "The routing table picks the next hop (ip route); default gateway when nothing matches.", 4),
  H("Link layer", "ARP maps the next hop's IP to a MAC; switches forward frames on a LAN.", 1, 3),
  H("Firewall and NAT", "nftables/iptables filter and rewrite addresses on the way (chains, tables, SNAT/DNAT).", 7),
  H("TLS and verification", "Certificates, chains, SNI; ping, traceroute, curl -v, dig, tcpdump to prove each hop.", 8),
  H("APIs", "HTTP methods, status codes, JSON bodies, tokens; a real API called with curl.", 9),
 ],
 tips=[
  "Test in layers, bottom up: ip a (address), ip route (path), ping gateway, ping IP, dig name, curl -v URL. The first failing step names the layer.",
  "ss -tulpn shows what is listening and which process owns it; a service bound to 127.0.0.1 is not reachable from outside.",
  "A ping that works does not prove TCP works: use nc -vz host port or curl to test the real port.",
  "dig +short name, dig @server name (ask a specific resolver) and dig +trace separate a DNS problem from a network problem.",
  "tcpdump -ni any host X and port Y answers 'is the packet even arriving?' faster than guessing.",
 ],
 docs=[D("Mess With DNS", "https://messwithdns.net"), D("Network debugging mysteries", "https://mysteries.wizardzines.com"), D("ip(8) manual", "https://man7.org/linux/man-pages/man8/ip.8.html"), D("ss(8) manual", "https://man7.org/linux/man-pages/man8/ss.8.html"), D("Netfilter documentation", "https://www.netfilter.org/documentation/")],
 round2=["Given only an IP and a mask, say the network, broadcast, host range and whether two addresses can talk directly (do five by hand).",
         "Build a two-subnet lab with a router namespace, then break routing, DNS and firewall one at a time and diagnose each with the layered test.",
         "Explain what NAT does to a packet in both directions, using a table of source and destination before and after.",
         "Capture a TLS handshake with tcpdump and name each step."],
)

M["git"] = dict(
 title="One change, from edit to shared history",
 intro="A change moves through four places. Every Git command moves it between two of them.",
 hops=[
  H("Working tree", "Files you edit. git status and git diff show what changed.", 1),
  H("Staging area", "git add chooses exactly what goes into the next commit (git add -p for hunks).", 1),
  H("Local history", "Commits are snapshots linked in a graph; branches are movable labels.", 1, 2),
  H("Merge or rebase", "Combine histories: merge keeps the shape, rebase rewrites it. Conflicts are resolved by hand.", 2),
  H("Remote", "fetch downloads, pull = fetch + merge, push uploads; upstream tracking links branches.", 3),
  H("Review and teamwork", "Pull requests, small commits, good messages, protected branches.", 3, 5),
  H("Undo and rescue", "restore, reset, revert, reflog: pick the one that does not destroy shared history.", 4),
  H("GitHub and CI", "SSH keys, pull requests, branch protection, a GitHub Actions workflow that blocks a failing change.", 6),
  H("Clean up before review", "rebase -i to squash, reword, reorder and drop; --fixup with --autosquash; cherry-pick -x; push with --force-with-lease.", 7),
  H("Find and understand", "bisect (run) finds the bad commit in log2(n) steps; blame and log -S explain a line; objects, refs and worktrees.", 8),
 ],
 tips=[
  "reflog is the safety net: git reflog lists where HEAD has been, so almost any lost commit can be found and restored.",
  "Never rewrite history others have pulled. On shared branches use git revert, not reset or force-push.",
  "git log --oneline --graph --all --decorate is the map; alias it.",
  "git add -p and git commit -v make small, reviewable commits (review your own diff first).",
  "git stash is for interruptions; git switch -c for experiments; both beat 'copy the folder'.",
  "Rewrite only your own unshared commits; push the result with --force-with-lease, never plain --force.",
  "When a test breaks and you do not know why, git bisect run ./test.sh finds the commit while you get coffee.",
 ],
 docs=[D("GitHub branching strategy for multi-account environments (TechOps Examples)", "https://www.techopsexamples.com/p/github-branching-strategy-for-multi-account-environments"), D("Learn Git Branching", "https://learngitbranching.js.org"), D("Git Exercises", "https://gitexercises.fracz.com"), D("Git reference manual", "https://git-scm.com/docs"), D("Pro Git book", "https://git-scm.com/book/en/v2"), D("git-reflog", "https://git-scm.com/docs/git-reflog")],
 round2=["Create a conflict deliberately, resolve it, then do it again with rebase. Explain the difference in the resulting graph.",
         "Recover a deleted branch and a commit lost by git reset --hard, using only reflog.",
         "Split one big messy change into three clean commits with add -p.",
         "Turn a ten-commit branch with typos and debug commits into three clean commits with one interactive rebase, then prove nothing changed with git diff ORIG_HEAD.",
         "Plant a bug 70 commits back and find it with git bisect run; then walk HEAD to tree to blob with git cat-file -p.",
         "Explain fetch vs pull vs push by drawing the four places and the arrows."],
)

M["python"] = dict(
 title="One program, from idea to tested tool",
 intro="The coding track builds a tool in layers. Each layer adds one habit that real automation needs.",
 hops=[
  H("Run and read", "Variables, types, print, the REPL; read error messages from the last line up.", 2),
  H("Data", "Lists and dictionaries hold the state of a problem; loops and conditions process it.", 3, 4),
  H("Functions", "Name a step, pass inputs, return outputs; small functions are testable.", 5),
  H("Errors and data formats", "try/except, validation, JSON in and out; never trust input.", 6),
  H("Classes", "Group state and behaviour (an investigation, a lab) into objects.", 7),
  H("Simulation and diagnosis", "A fake lab plus a loop that observes and decides.", 8),
  H("Tests and measurement", "pytest-style checks, metrics, traces: prove it works and keep proving it.", 9, 10),
  H("Real models and tools", "Secrets, APIs, an MCP server, AI-assisted coding: the same habits, bigger scale.", 11, 12),
 ],
 tips=[
  "Read the traceback from the bottom: the last line is the error, the lines above show the path.",
  "Use python3 -m venv .venv and pip install -r requirements.txt; never install project packages globally.",
  "print() is fine; better is a failing test that reproduces the bug, then fix until it passes.",
  "json.dumps(obj, indent=2) and pprint make unknown data readable; type() and dir() tell you what you hold.",
  "f-strings with = (f'{x=}') print the name and value together while debugging.",
 ],
 docs=[D("Python tutorial", "https://docs.python.org/3/tutorial/"), D("Standard library reference", "https://docs.python.org/3/library/"), D("pytest documentation", "https://docs.pytest.org/")],
 round2=["Rewrite one lesson's program from memory with a function per step, then add three tests.",
         "Feed your tool bad input (empty file, wrong types, huge numbers) and make it fail clearly, not mysteriously.",
         "Add logging and a --dry-run flag to a script that changes things.",
         "Explain a class you wrote in two sentences: what state, what behaviour."],
)

M["docker"] = dict(
 title="One container, from Dockerfile to production",
 intro="Follow an image from instructions to a running, networked, persistent, observable container.",
 hops=[
  H("Dockerfile", "Instructions build layers: FROM, COPY, RUN, USER, CMD; order controls cache and size.", 4),
  H("Image and registry", "Layers are content-addressed and shared; tags name them, digests pin them.", 2),
  H("Container runtime", "A running image: its own process tree, filesystem, network (namespaces) and limits (cgroups).", 1, 3),
  H("Ports and config", "Publish ports, pass environment variables, set CPU and memory limits.", 3),
  H("Volumes", "Data that must outlive the container lives in volumes or bind mounts.", 5),
  H("Networking", "User-defined networks give DNS between containers; bridge, host, none.", 6),
  H("Compose", "Several containers as one app described in a file.", 7),
  H("Production and debugging", "Healthchecks, logs, exec, inspect, restart policies, image scanning and slimming.", 8, 9),
 ],
 tips=[
  "docker logs -f NAME, docker exec -it NAME sh and docker inspect NAME answer 90% of 'why is it not working'.",
  "Order Dockerfile steps from least to most frequently changing (dependencies before source) to keep the build cache.",
  "Run as a non-root USER, and pin base images by tag (better: digest).",
  "docker system df shows what is eating disk; docker system prune cleans up (read the prompt).",
  "A container exits when its main process exits: a container 'Exited (0)' immediately usually has the wrong CMD.",
 ],
 docs=[D("Dockerfile vs Docker Compose (TechOps Examples)", "https://www.techopsexamples.com/p/dockerfile-vs-docker-compose-what-you-should-know"), D("Reduce Docker image size (TechOps Examples)", "https://www.techopsexamples.com/p/how-to-reduce-docker-image-size"), D("Docker build cache explained (TechOps Examples)", "https://www.techopsexamples.com/p/docker-build-cache-explained"), D("Docker stats (TechOps Examples)", "https://www.techopsexamples.com/p/container-resource-monitoring-with-docker-stats"), D("Docker Scout (TechOps Examples)", "https://www.techopsexamples.com/p/detecting-and-mitigating-image-vulnerabilities-with-docker-scout"), D("Killercoda scenarios", "https://killercoda.com"), D("iximiuz Labs", "https://labs.iximiuz.com"), D("Dockerfile reference", "https://docs.docker.com/reference/dockerfile/"), D("docker CLI reference", "https://docs.docker.com/reference/cli/docker/"), D("Docker Compose", "https://docs.docker.com/compose/")],
 round2=["Shrink an image by half (multi-stage build, slim base) and explain each saving.",
         "Break a Compose stack (wrong network, missing volume, bad env) and diagnose with logs, exec and inspect.",
         "Explain why data vanished when a container was removed, and how to prevent it.",
         "Describe namespaces and cgroups in one sentence each, and show one of each from the host."],
)

M["jenkins"] = dict(
 title="One commit, from push to deployed",
 intro="A pipeline is a conveyor belt. Each Jenkins topic is a station on it.",
 hops=[
  H("Trigger", "A push, a schedule or a manual run starts a build.", 1),
  H("Agent", "Where the work runs: controller, node, container; labels choose the machine.", 5),
  H("Job and parameters", "Freestyle jobs, parameters and chained jobs: the basics of automation.", 1, 2),
  H("Pipeline as code", "Jenkinsfile: stages, steps, post actions, declarative syntax, kept in Git.", 3),
  H("Build, test, package", "Compile, unit tests, build an image, archive artefacts, publish reports.", 4),
  H("Deploy", "Promote the same artefact through environments with approvals and checks.", 4),
  H("Credentials and security", "Credentials store, least privilege, folders and roles, script approval.", 5),
  H("Operations", "Backups, plugins, upgrades, monitoring the CI itself, and when alternatives fit better.", 6),
  H("Advanced declarative pipelines", "Parallel and matrix branches, when conditions, input approval inside a timeout, post conditions, retry and timeout, stash and unstash, credentials binding, JUnit test reports.", 7),
  H("Shared libraries and pipeline testing", "A library repo with vars/, src/ and resources/, registered with Configuration as Code, loaded with @Library at a version tag; lint, Replay and unit tests with fake steps.", 8),
 ],
 tips=[
  "Keep the pipeline in Git (Jenkinsfile) and treat it like code: review it, test it, version it.",
  "Build once, deploy many: the artefact tested in staging must be the one promoted to production.",
  "Never echo secrets: use the credentials binding, and know that masking is not a security boundary.",
  "Use the 'Replay' feature and the Pipeline Syntax snippet generator instead of guessing step syntax.",
  "A flaky test is a bug in the test or the code: fix or quarantine with a ticket, do not just re-run.",
  "Wrap every input step in a timeout, and put junit in post { always } so failing tests still publish a report.",
  "Secrets in sh steps go in single quotes so the shell expands them; Jenkins warns about Groovy interpolation, and masking is no security boundary.",
  "Pin shared libraries to version tags (@Library('lib@v2.1') _); a branch name means every merge changes every pipeline.",
  "Lint a Jenkinsfile with the pipeline-model-converter/validate endpoint before pushing; commit what you tried with Replay.",
 ],
 docs=[D("GitHub Actions workflow for Terraform workspaces (TechOps Examples)", "https://www.techopsexamples.com/p/github-actions-workflow-for-terraform-workspaces"), D("GitHub Actions optimization techniques (TechOps Examples)", "https://www.techopsexamples.com/p/github-actions-optimization-techniques"), D("Pipeline syntax reference", "https://www.jenkins.io/doc/book/pipeline/syntax/"), D("Using a Jenkinsfile", "https://www.jenkins.io/doc/book/pipeline/jenkinsfile/"), D("Securing Jenkins", "https://www.jenkins.io/doc/book/security/")],
 round2=["Write a Jenkinsfile from memory: checkout, build, test, publish report, deploy with an approval, post-failure notify.",
         "Make a build fail in each stage on purpose and read the log to find the cause quickly.",
         "Explain where each secret lives and who can read it.",
         "List what you would back up and monitor on the Jenkins server.",
         "Build a pipeline with parallel checks, a matrix, an approval that times out and post conditions for every outcome; run each outcome once on purpose.",
         "Move two repeated steps into a shared library with a src/ class, register it with Configuration as Code, release v1.0 and v2.0 (breaking), and unit test both steps with fake sh and echo."],
)

M["ansible"] = dict(
 title="One playbook run, from inventory to changed hosts",
 intro="Ansible describes the desired state; each topic is a part of how it reaches it.",
 hops=[
  H("Inventory", "Which hosts, in which groups, with which variables.", 1),
  H("Connection", "SSH, users, become (sudo); ansible -m ping proves the path.", 1),
  H("Modules and tasks", "Idempotent modules (package, service, copy, template) describe state, not commands.", 1, 2),
  H("Playbooks", "Plays map groups to tasks; handlers react to changes; check mode previews.", 2),
  H("Variables and templates", "Precedence, facts, Jinja2 templates, conditionals and loops.", 3),
  H("Roles", "Reusable, structured bundles of tasks, defaults, templates.", 4),
  H("Vault and secrets", "Encrypt sensitive vars; keep keys out of Git.", 5),
  H("Real-world use", "Tags, limits, serial rollouts, testing, running from CI.", 6),
  H("Variables in depth", "Full precedence order, ansible-inventory --host to check it, Jinja2 filters, lookups, hostvars and set_fact.", 7),
  H("Failure and rollout control", "failed_when/changed_when, block/rescue/always, assert, serial with max_fail_percentage, delegate_to, until and wait_for, ansible-lint.", 8),
 ],
 tips=[
  "Use --check --diff before changing anything real; idempotent playbooks report changed=0 on the second run.",
  "ansible-doc MODULE shows module options and examples offline; you rarely need a browser.",
  "Prefer modules over shell/command; if you must, add creates/changed_when so it stays idempotent.",
  "-vvv shows the SSH command and the module arguments: the answer to 'why did it do that'.",
  "Limit blast radius with --limit host and serial: 1 for rolling changes.",
  "When a value surprises you, ansible-inventory --host NAME shows what that host really sees before anything runs.",
  "ignore_errors hides failures; failed_when states the rule and block/rescue recovers properly.",
 ],
 docs=[D("Ansible ping-pong architecture (TechOps Examples)", "https://www.techopsexamples.com/p/ansible-ping-pong-architecture"), D("Ansible roles directory structure (TechOps Examples)", "https://www.techopsexamples.com/p/ansible-roles-directory-structure-breakdown"), D("Dynamic inventory in Ansible (TechOps Examples)", "https://www.techopsexamples.com/p/how-to-set-up-dynamic-inventory-in-ansible"), D("Playbook guide", "https://docs.ansible.com/ansible/latest/playbook_guide/index.html"), D("Builtin modules", "https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html"), D("Vault guide", "https://docs.ansible.com/ansible/latest/vault_guide/index.html")],
 round2=["Take a manual server setup you know and turn it into a role with defaults, a template and a handler.",
         "Run it twice and prove idempotency; then change one variable and read the diff.",
         "Encrypt a secret with vault and use it in a template without printing it.",
         "Break the connection (wrong user, key, become) and diagnose from the error.",
         "Define one variable at five precedence levels, predict each host's value, and prove it with ansible-inventory --host.",
         "Write a serial: 1 rollout that removes each host from a pool on the controller, fails on the second host, and leaves the first one serving."],
)

M["terraform"] = dict(
 title="One plan, from code to real infrastructure",
 intro="Terraform compares code, state and reality. Everything you learn hangs from that triangle.",
 hops=[
  H("Configuration", "HCL blocks: providers, resources, variables, outputs, locals.", 1, 2),
  H("Init", "Downloads providers and modules and sets the backend; lock file pins versions.", 1),
  H("Graph", "References create dependencies; count/for_each create many; depends_on for hidden ones.", 3),
  H("Plan", "Refresh, compare code with state, show create/update/replace/destroy.", 1, 6),
  H("Apply", "Executes the plan, records results; locking prevents two writers.", 1, 4),
  H("State", "The map from code to real objects: remote backend, locking, import, moved, drift.", 4),
  H("Modules", "Reusable units with inputs and outputs; version and test them.", 5),
  H("Workflow and cloud patterns", "fmt/validate/test, CI plan on PR, apply the saved plan, multi-environment layouts.", 6, 7),
  H("Guard rails", "Variable validation, preconditions and postconditions, check blocks that warn, sensitive values (still plain text in state), dynamic blocks.", 8),
  H("State surgery and debugging", "import blocks with generated config, moved, removed, -replace, refresh-only drift, TF_LOG, console, tflint.", 9),
 ],
 tips=[
  "terraform plan -out=tfplan then terraform apply tfplan: apply exactly what was reviewed.",
  "sensitive = true hides values from output only; the state file still holds them, so protect the backend.",
  "To stop managing something, use a removed block with destroy = false, never just delete the resource block.",
  "terraform console evaluates expressions; terraform state list/show tells you what Terraform believes exists.",
  "Read replacement warnings ('must be replaced', 'forces replacement') before typing yes, every time.",
  "Never edit state by hand; use terraform state mv/rm, moved blocks and import blocks.",
  "Commit .terraform.lock.hcl; pin module and provider versions; keep secrets out of variables files in Git.",
 ],
 docs=[D("Well-structured Terraform project (TechOps Examples)", "https://www.techopsexamples.com/p/guide-to-a-well-structured-terraform-project"), D("Prevent and recover lost Terraform state (TechOps Examples)", "https://www.techopsexamples.com/p/steps-to-prevent-and-recover-lost-terraform-state-files"), D("Terraform graphs explained (TechOps Examples)", "https://www.techopsexamples.com/p/terraform-graphs-explained"), D("Overusing dynamic blocks (TechOps Examples)", "https://www.techopsexamples.com/p/the-problem-with-overusing-terraform-dynamic-blocks"), D("HashiCorp Terraform tutorials", "https://developer.hashicorp.com/terraform/tutorials"), D("Terraform language", "https://developer.hashicorp.com/terraform/language"), D("CLI commands", "https://developer.hashicorp.com/terraform/cli/commands"), D("State", "https://developer.hashicorp.com/terraform/language/state")],
 round2=["Draw code, state and reality on paper and mark what each command reads and writes.",
         "Cause drift, a replacement, a dependency error and a state lock, and fix each (see the scenarios track).",
         "Turn a copy-pasted configuration into a module with validated inputs and a test.",
         "Explain what happens if two people run apply at once, and how to prevent it.",
         "Import a hand-made object, rename it with moved, then hand it over with removed, proving its value never changed.",
         "Write validation, a precondition and a check block for one module, and trigger each one on purpose."],
)

M["kubernetes"] = dict(
 title="One kubectl command, through the whole cluster",
 intro="Trace a request from kubectl to a running container, then to the network. Every Kubernetes topic, including security and troubleshooting, sits on one of these hops.",
 hops=[
  H("kubectl", "Reads kubeconfig (cluster, user, context) and sends an HTTPS request to the API server.", 1, 8, 17),
  H("API server", "Authenticates, authorizes (RBAC), runs admission, validates and persists. The only component that talks to etcd.", 1, 8, 11, 17),
  H("etcd", "The store of all cluster state: backup, restore, quorum, encryption at rest.", 1, 11, 17),
  H("Controllers and scheduler", "Controllers reconcile desired vs actual (Deployments, ReplicaSets); the scheduler places pods using requests, taints, affinity.", 3, 7, 13),
  H("Kubelet and runtime", "The node agent pulls images, starts containers through the runtime, runs probes, reports status; its own API must not be open.", 2, 7, 9, 17),
  H("Pod and container", "Pod spec: containers, resources, probes, securityContext, volumes, config and secrets; the lifecycle from Pending to Terminated.", 2, 5, 6, 17, 18),
  H("Service networking", "Services, kube-proxy, DNS, Ingress, NetworkPolicy give stable names and paths to pods.", 4, 14, 17),
  H("Detection and audit", "Audit logs, events, Falco-style runtime rules and alerts tell you what happened and who did it.", 17),
  H("GitOps and policy at scale", "Pull-based agents, one template for many clusters, Kyverno policies in Git, Crossplane for cloud resources.", 19),
  H("Operations and troubleshooting", "Rollouts, upgrades, node failure, logs, events, describe, a repeatable triage order.", 9, 10, 11, 15, 16),
  H("Extending Kubernetes", "CRDs and operators add new object types and controllers.", 12),
 ],
 tips=[
  "Set the exam aliases first: alias k=kubectl; export do='--dry-run=client -o yaml'. Generate YAML with k run/create ... $do and edit it instead of typing from scratch.",
  "kubectl explain pod.spec.containers.securityContext --recursive finds field names and types offline, which is faster than searching the docs.",
  "When something is not working: k get events --sort-by=.lastTimestamp, k describe, then k logs (add --previous for crashed containers).",
  "If the API server will not come back after you edited its static pod manifest, read the kubelet's view: journalctl -u kubelet | grep -i manifest, and crictl ps -a for the container.",
  "kubectl auth can-i VERB RESOURCE --as USER -n NS tests RBAC from the outside; use it before and after every role change.",
  "In Vim, :set mouse=a and :set expandtab tabstop=2 shiftwidth=2 save you from YAML indentation mistakes.",
  "For every scenario, know which documentation page answers it (or practise until you do not need it): kubernetes.io/docs/tasks is organised by job.",
 ],
 docs=[D("Kubernetes architecture crash course (TechOps Examples)", "https://www.techopsexamples.com/p/kubernetes-architecture-crash-course"), D("Pod lifecycle, behind the scenes (TechOps Examples)", "https://www.techopsexamples.com/p/kubernetes-pod-lifecycle-behind-the-scenes"), D("Pod YAML breakdown (TechOps Examples)", "https://www.techopsexamples.com/p/pod-yaml-file-structure-breakdown"), D("GitOps push vs pull (TechOps Examples)", "https://www.techopsexamples.com/p/gitops-push-vs-pull-architecture-which-one-to-choose"), D("Kyverno policies with Argo CD (TechOps Examples)", "https://www.techopsexamples.com/p/using-kyverno-policies-with-argocd"), D("Multi-cloud GitOps for Kubernetes (TechOps Examples)", "https://www.techopsexamples.com/p/multi-cloud-gitops-workflow-for-kubernetes-management"), D("Crossplane with Argo CD (TechOps Examples)", "https://www.techopsexamples.com/p/why-crossplane-with-argocd-is-the-best-gitops"), D("Killercoda Kubernetes scenarios", "https://killercoda.com"), D("Kubernetes The Hard Way", "https://github.com/kelseyhightower/kubernetes-the-hard-way"), D("kubectl quick reference", "https://kubernetes.io/docs/reference/kubectl/quick-reference/"), D("Kubernetes tasks (how-to by job)", "https://kubernetes.io/docs/tasks/"), D("Kubernetes security concepts", "https://kubernetes.io/docs/concepts/security/")],
 round2=["Redo the CKA practice set against a clock, then redo only the ones you needed the docs for until they are boring.",
         "Practise the long procedures: etcd backup and restore, kubeadm-style upgrade order, RBAC for a user, NetworkPolicy, PV/PVC with a StorageClass.",
         "Break the cluster on purpose (stop the kubelet, corrupt a manifest, taint a node) and recover using only node-level tools.",
         "Trace one request through the map above out loud, naming the component and the log or command that proves each hop."],
)

M["monitoring"] = dict(
 title="One signal, from the code to a page at 3 a.m.",
 intro="Follow a measurement from instrumentation to an alert someone acts on.",
 hops=[
  H("Instrument", "The code exposes counters, gauges and histograms with a few well-chosen labels.", 3),
  H("Scrape and store", "Prometheus pulls /metrics on an interval and stores time series.", 1, 2),
  H("Query", "PromQL: selectors, rate(), sum by, histogram_quantile for percentiles.", 2),
  H("Visualise", "Dashboards answer 'is it healthy' with the golden signals: latency, traffic, errors, saturation.", 1, 4),
  H("Alert", "Rules fire on symptoms users feel; routing, grouping and silences decide who is paged.", 3),
  H("Logs and traces", "Logs explain why; traces show where in the request path.", 4),
  H("SLOs", "Targets, error budgets and burn-rate alerts turn monitoring into decisions.", 4, 8),
  H("PromQL that holds up", "rate/irate/increase, by and without, histogram_quantile by le, joins with group_left, absent, cardinality, promtool test rules.", 5),
  H("Alertmanager", "Routing tree, group_by and timers, silences, inhibition with equal; amtool config routes test.", 6),
  H("Exporters and discovery", "node_exporter and USE, textfile last-success timestamps, blackbox probes and cert expiry, file_sd, relabeling, Kubernetes equivalents.", 7),
  H("Logs and traces in practice", "Loki and LogQL, OpenTelemetry spans and traceparent, trace ID in every log line, multi-window burn-rate alerts.", 8),
 ],
 tips=[
  "Use rate() on counters, never raw counters; histogram_quantile(0.99, sum by (le) (rate(x_bucket[5m]))) for p99.",
  "A dead service sends no data, so rate-based alerts stay silent: also alert on up == 0 and absent().",
  "Batch jobs: alert on the age of the last success, not on failures.",
  "Test alert rules with promtool test rules and routing with amtool config routes test, in CI.",
  "Alert on symptoms (error rate, latency) not causes (CPU high); keep causes for dashboards.",
  "Labels multiply series: never put user IDs, URLs or timestamps in labels (cardinality).",
  "up == 0 is the first query when a target seems missing; the Targets page tells you why.",
  "Every alert needs an owner, a runbook link and a clear action; delete alerts nobody acts on.",
 ],
 docs=[D("Grafana Play", "https://play.grafana.org"), D("SadServers", "https://sadservers.com"), D("Prometheus querying basics", "https://prometheus.io/docs/prometheus/latest/querying/basics/"), D("Metric and label naming", "https://prometheus.io/docs/practices/naming/"), D("Google SRE book", "https://sre.google/sre-book/table-of-contents/")],
 round2=["Write the four golden-signal queries for a service you know, from memory.",
         "Compute an error budget and a burn-rate alert for a 99.9% SLO.",
         "Find and fix a high-cardinality label in a metric.",
         "Take an alert that fires too often and decide: tune, delete or turn into a ticket.",
         "Write a routing tree with a database team, a pager and an inhibit rule, and prove every path with amtool.",
         "Follow one failing request from a burn-rate alert to its trace to its log lines."],
)

M["windows"] = dict(
 title="One PowerShell pipeline, from object to action",
 intro="PowerShell passes objects, not text. Every topic is a way to find, shape or act on objects.",
 hops=[
  H("Cmdlets and help", "Verb-Noun commands; Get-Help, Get-Command and Get-Member discover everything.", 1),
  H("Pipeline of objects", "Where-Object, Select-Object, Sort-Object, ForEach-Object work on properties.", 1, 2),
  H("Files and data", "Providers, CSV/JSON/XML in and out, Import/Export.", 2),
  H("Scripts and functions", "Parameters, error handling (try/catch, -ErrorAction), modules.", 3),
  H("Windows administration", "Services, processes, event logs, registry, scheduled tasks, remoting.", 4),
 ],
 tips=[
  "Get-Command *noun* and Get-Help cmd -Examples are faster than searching the web; | Get-Member shows what an object can do.",
  "Use -WhatIf and -Confirm on anything that changes or deletes.",
  "Filter early (-Filter on the cmdlet) before piping to Where-Object for speed.",
  "$ErrorActionPreference='Stop' with try/catch makes scripts fail loudly.",
  "ConvertTo-Json -Depth 5 and Format-List * reveal everything inside an object.",
 ],
 docs=[D("PowerShell overview", "https://learn.microsoft.com/powershell/scripting/overview"), D("PowerShell module reference", "https://learn.microsoft.com/powershell/module/"), D("about_ topics", "https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about")],
 round2=["Rebuild a Linux text pipeline you know as a PowerShell object pipeline.",
         "Write a script with parameters, validation, -WhatIf support and a log file.",
         "Query the event log for the last hour of errors and export a summary CSV.",
         "Explain why Select-String and Where-Object are different tools."],
)

M["cloud"] = dict(
 title="One workload, from account to production",
 intro="The shared responsibility stack: you move up or down it when you choose IaaS, PaaS or serverless.",
 hops=[
  H("Account and organisation", "Accounts, subscriptions, regions, billing and guardrails.", 1),
  H("Identity", "Users, roles, policies, least privilege, short-lived credentials.", 2),
  H("Network", "Virtual networks, subnets, security groups, gateways, private connectivity.", 2),
  H("Compute", "VMs, containers, serverless: who patches what.", 1, 3),
  H("Storage and data", "Object, block, file, databases; durability vs availability.", 1, 3),
  H("Operate", "Monitoring, backup, cost control, automation, resilience across zones and regions.", 3),
  H("Delivery", "DevOps culture, CI and CD, DORA metrics, shift-left and DevSecOps.", 4),
 ],
 tips=[
  "Draw the shared-responsibility line for every service you use: what is the provider's job, what is yours?",
  "Never use the root account day to day; use roles, MFA and short-lived credentials.",
  "Tag every resource with owner, environment and cost centre on day one.",
  "Prefer managed services unless you have a reason; operations is the expensive part.",
  "Set budgets and alerts before you create anything.",
 ],
 docs=[D("AWS VPC network segmentation (TechOps Examples)", "https://www.techopsexamples.com/p/aws-vpc-network-segmentation-break-down"), D("AWS Lambda integration patterns with SQS and SNS (TechOps Examples)", "https://www.techopsexamples.com/p/aws-lambda-integration-patterns-sqs-sns"), D("Serverless architecture for SaaS authentication on AWS (TechOps Examples)", "https://www.techopsexamples.com/p/designing-an-aws-serverless-architecture-for-saas-user-authentication"), D("Cloud Resume Challenge", "https://cloudresumechallenge.dev"), D("AWS Well-Architected", "https://aws.amazon.com/architecture/well-architected/"), D("Azure Well-Architected", "https://learn.microsoft.com/azure/well-architected/"), D("Google Cloud Architecture Framework", "https://cloud.google.com/architecture/framework")],
 round2=["Compare the same three services across two providers in a table.",
         "Design a two-tier app on paper: network, identity, compute, data, monitoring, cost.",
         "List five ways an account can be compromised and the control that stops each.",
         "Then continue with the senior cloud and scenarios tracks."],
)

M["cloudsenior"] = dict(
 title="One answer structure for senior cloud questions",
 intro="Every senior question wants the same shape: clarify, frame, design, trade off, prove, prevent.",
 hops=[
  H("Clarify", "Requirements, constraints, RTO/RPO, budget, compliance, who owns it.", 1, 2),
  H("Frame", "Name the principle (resilience, least privilege, build once deploy many, governance as platform).", 3, 4, 13),
  H("Design", "Accounts and networks, data, compute choice, pipelines, security, observability.", 3, 6, 8, 10),
  H("Trade off", "Cost vs availability, speed vs control, build vs buy; say what you give up.", 2, 5, 7),
  H("Prove", "Tests, drills, metrics, SLOs, a worked example or a real incident.", 9, 12),
  H("Prevent and improve", "Automation, guardrails, post-incident learning, standards and ADRs.", 9, 14, 15),
 ],
 tips=[
  "Open with the requirements you assume and ask one clarifying question; seniors scope first.",
  "Always give trade-offs: 'I chose X because Y; the cost is Z; I would revisit if W'.",
  "Use your own real story for Q9 and Q15; these lessons give the structure, not your experience.",
  "Quantify: RTO/RPO, error budgets, cost per month, burn rate: numbers signal seniority.",
  "End each answer with how you would detect failure and how you would improve next time.",
 ],
 docs=[D("AWS Well-Architected", "https://aws.amazon.com/architecture/well-architected/"), D("Google SRE workbook", "https://sre.google/workbook/table-of-contents/"), D("FinOps Framework", "https://www.finops.org/framework/")],
 round2=["Answer each question out loud in under two minutes, then under five, recording yourself.",
         "For each answer write the follow-up you fear most and answer it.",
         "Pair a design question with a scenario from the scenarios track and tell them as one story.",
         "Keep a one-page 'my real examples' sheet: incident, migration, cost saving, standard."],
)

M["scenarios"] = dict(
 title="One troubleshooting method for scenario questions",
 intro="Scenario questions reward a method, not a guess. The same loop solves all nine.",
 hops=[
  H("Define the symptom", "What exactly fails, for whom, since when, what changed?", 9),
  H("Draw the path", "List the components the request crosses (DNS, Service, Endpoints, pod, policy; or code, state, reality).", 2, 5),
  H("Split the path", "Test at the middle: bypass a layer to find which half is broken.", 2, 3),
  H("Read the evidence", "Events, conditions, plans, traces: let the system say why (describe, plan, logs).", 4, 6),
  H("Fix the cause", "Change the smallest thing that explains the evidence; avoid fixing symptoms.", 1, 7),
  H("Verify and prevent", "Measure the fix, add a guardrail, test, alert or runbook.", 7, 8),
  H("Security, cost and monitoring scenarios", "Contain before you analyse; group the bill and find the day; page on symptoms and budget burn.", 10, 11, 12),
 ],
 tips=[
  "State the model before the commands: how it should work, then where it deviates.",
  "Bypass one layer at a time (pod IP instead of Service, plan instead of apply, curl instead of the browser).",
  "Read 'Events' and 'Conditions' first; Kubernetes and Terraform usually tell you why.",
  "Never apply or restart to 'see what happens' in production.",
  "Close with prevention: a test, an alert or a policy so it cannot recur.",
 ],
 docs=[D("Kubernetes: debug applications", "https://kubernetes.io/docs/tasks/debug/debug-application/"), D("Kubernetes: debug clusters", "https://kubernetes.io/docs/tasks/debug/debug-cluster/"), D("Terraform: refresh-only and drift", "https://developer.hashicorp.com/terraform/cli/commands/plan")],
 round2=["Recreate each scenario from scratch on the lab without looking, then explain the fix.",
         "Mix them: break two things at once and separate them with the method.",
         "Teach one scenario to someone else in five minutes.",
         "Time yourself on the triage ladder for S2 and S6."],
)

M["capstone"] = dict(
 title="One lab as code, end to end",
 intro="The capstone ties tracks together: one description builds the whole lab.",
 hops=[
  H("Infrastructure", "Provision machines and networks as code.", 1),
  H("Configuration", "Configure them with automation.", 1),
  H("Delivery", "Build, test and deploy through a pipeline.", 1),
  H("Run and observe", "Containers or Kubernetes plus monitoring and alerts.", 1),
  H("Skills plan", "Map what you can do, what is missing, and a learning plan.", 2),
 ],
 tips=["Rebuild the lab from zero twice; the second time should be boring.", "Write down every manual step you took; each one is a missing automation.", "Keep a README that a stranger could follow.", "Break something and recover from backups.", "Show the pipeline green and the dashboards live."],
 docs=[D("Terraform language", "https://developer.hashicorp.com/terraform/language"), D("Ansible playbook guide", "https://docs.ansible.com/ansible/latest/playbook_guide/index.html"), D("Kubernetes tasks", "https://kubernetes.io/docs/tasks/")],
 round2=["Rebuild everything from a clean machine using only your repository.", "Add a failing test and see the pipeline stop the bad change.", "Add one new service end to end (code, container, pipeline, monitoring).", "Present the lab in five minutes."],
)

M["reference"] = dict(
 title="One habit: look it up the fast way",
 intro="The reference is for recall under pressure. Practise searching it before you need it.",
 hops=[
  H("Find", "Use the search box with the verb you want (list, delete, copy).", 1),
  H("Understand", "Read what it does and when to use it, not just the flags.", 1),
  H("Try", "Run it on something safe and read the output.", 2),
  H("Drill", "Use the practice bank until the common commands are automatic.", 2),
 ],
 tips=["Flashcards on commands beat re-reading them: use the Drill view and pick 'commands'.", "Group commands by job (find, change, inspect) not by tool.", "Know three flags well for each command rather than thirty badly.", "When stuck, run it with --help first.", "Keep your own cheat sheet of what you actually used this week."],
 docs=[D("man pages online", "https://man7.org/linux/man-pages/"), D("kubectl quick reference", "https://kubernetes.io/docs/reference/kubectl/quick-reference/"), D("Git reference", "https://git-scm.com/docs")],
 round2=["Do the practice bank without opening the reference.", "Explain five commands you have never typed.", "Rewrite one long pipeline in two ways.", "Teach someone the three commands you use most."],
)

M["ai"] = dict(
 title="One question, from prompt to agent",
 intro="Follow a request through a language model, then through the loop that makes it an agent.",
 hops=[
  H("Tokens and embeddings", "Text becomes tokens, then vectors that carry meaning.", 1, 2),
  H("Model", "A Transformer predicts the next token from the whole context using attention.", 2),
  H("Training", "Pre-training learns language; fine-tuning and preference tuning shape behaviour.", 3, 4),
  H("Prompting", "Instructions, examples and context steer the model without changing weights.", 5),
  H("Knowledge and tools", "Retrieval adds facts; tools let it act; both fix a model's weaknesses.", 6),
  H("Agent loop", "Observe, decide, act, repeat, with memory, budgets and stop conditions.", 7, 8),
  H("Evaluate", "Test cases, trajectories, pass@k, cost; do not trust demos.", 9),
  H("Connect, secure, ship", "MCP, safety against injection, production architecture, design and defend.", 10, 11, 12, 13, 14),
 ],
 tips=[
  "Write the evaluation before the agent; a test set of 20 real cases beats opinions.",
  "Treat all model output as untrusted input: validate before acting.",
  "Start with the simplest thing that could work (a prompt, then a workflow, then an agent).",
  "Log every model call with inputs, outputs, tokens and cost; you cannot debug what you cannot see.",
  "Keep a budget (steps, tokens, money) and a human approval step for risky actions.",
 ],
 docs=[D("Attention Is All You Need", "https://arxiv.org/abs/1706.03762"), D("Anthropic: Building effective agents", "https://www.anthropic.com/engineering/building-effective-agents"), D("Model Context Protocol", "https://modelcontextprotocol.io/")],
 round2=["Explain next-token prediction, attention and temperature to a friend without jargon.",
         "Build a tiny agent with a step budget and three tools, and write ten tests for it.",
         "Attack your own agent with a prompt injection and fix it.",
         "Defend your design in five minutes against the review-board questions."],
)

M["aideep"] = dict(
 title="One model, with the maths and code behind each hop",
 intro="The deep-dive companions: each lesson opens one hop of the AI map with runnable code.",
 hops=[
  H("Probabilities", "Logits, softmax, sampling, cross-entropy, perplexity.", 1),
  H("Transformer", "BPE, embeddings, positions, attention by hand, context cost.", 2),
  H("Learning", "Gradient descent, scaling arithmetic, data quality.", 3),
  H("Post-training", "Chat format, reward models, DPO, honest evaluation.", 4),
  H("Prompting and RAG", "Prompt anatomy, validation, retrieval metrics, tools.", 5, 6),
  H("Agents", "Loop, state, patterns, evaluation harness, MCP.", 7, 8, 9, 10),
  H("Engineering", "Build, test, trace, secure and operate an agent; design and defend.", 11, 12, 13, 14),
  H("Roadmap", "The ten-topic GenAI engineer roadmap mapped to every lesson.", 15),
  H("Vectors", "Dot product, cosine and Euclidean distance; IVF and HNSW indexes; filters; where vectors live.", 16),
  H("Frameworks", "LangChain chains, structured output and tools; LangGraph state, memory, human-in-the-loop, supervisors.", 17, 18),
  H("Platforms and measurement", "Azure AI Foundry and AWS Bedrock concepts; RAG metrics and guardrails in code.", 19, 20),
  H("Projects", "A post generator, a support bot and a multi-agent planner, with tests.", 21),
  H("Agent middleware", "Hooks before and after the model and around tools: summarise, limit, redact, approve.", 22),
  H("Beyond chunks", "Vectorless (tree-index) RAG that navigates a document like a reader.", 23),
  H("Long tasks", "Deep agents: a to-do plan, a file system and sub-agents with their own context.", 24),
  H("Gateways", "One door to every model: routing, fallbacks, caching, budgets, cost logs.", 25),
 H("Build a chatbot", "Roles and a system prompt, resent history, streaming and time to first token, token budgets, cost, a Streamlit UI.", 26),
 H("Web research tools", "search and fetch tools, the tool-call loop, verified citations, indirect prompt injection blocked in code.", 27),
 H("RAG over PDFs", "Per-page extraction, header removal, tables as rows, OCR for scans, page citations, a calibrated not-found threshold.", 28),
 ],
 tips=["Run each script, then change one number and predict the result before you rerun.", "Do the 'Practice' answers last, after writing yours.", "Keep a glossary of every symbol (d_model, d_k, temperature).", "When a formula is confusing, compute it with tiny numbers by hand.", "Link each deep dive back to its overview chapter and write one sentence of what it added.", "Build the seven-project ladder in order (chatbot, tools, RAG, memory, workflows, evaluation, multi-agent): each one reuses the last.", "The model never reads PDFs or browses: your code extracts and fetches, so that is where quality and security are won."],
 docs=[D("Attention Is All You Need", "https://arxiv.org/abs/1706.03762"), D("LoRA", "https://arxiv.org/abs/2106.09685"), D("Chinchilla scaling laws", "https://arxiv.org/abs/2203.15556")],
 round2=["Re-derive softmax with temperature and cross-entropy by hand.", "Implement attention from scratch without looking.", "Explain DPO in four sentences.", "Build and run a small evaluation harness for any prompt.", "Build a chatbot that stays inside a token budget and prove it remembers the first exchange after 40 turns.", "Answer questions over five of your own PDFs with page citations and a recall@3 test set, including unanswerable questions."],
)

M["lectures"] = dict(
 title="One LLM, from tokens to evaluation and trends",
 intro="The nine lectures follow the life of a model: input, architecture, generation, training, alignment, reasoning, tools, evaluation, what is next.",
 hops=[
  H("Tokens and attention", "BPE, embeddings, self-attention, the Transformer.", 1),
  H("Variants", "RoPE, RMSNorm, pre-norm, GQA, sliding window; BERT, T5, GPT.", 2),
  H("Generation", "Decoder-only LLMs, MoE, decoding, prompting, KV cache, speculative decoding.", 3),
  H("Training", "Pre-training, scaling laws, parallelism, FlashAttention, quantisation, SFT, LoRA.", 4),
  H("Alignment", "Reward models, PPO, DPO, reward hacking.", 5),
  H("Reasoning", "Thinking chains, verifiable rewards, pass@k, GRPO.", 6),
  H("Tools and agents", "RAG, tool calling, ReAct, MCP.", 7),
  H("Evaluation", "Kappa, LLM-as-a-judge, factuality, pass^k, benchmarks.", 8),
  H("Trends", "Vision transformers, diffusion LLMs, model collapse, small models.", 9),
 ],
 tips=["After each lecture lesson, write the one-page map in your own words, then compare with the lesson.", "Run every script and change a constant; predict the effect first.", "Make flashcards from the 'Interview-style questions' sections.", "Read the cited paper's abstract and one figure, not the whole paper.", "Re-do the lectures a second time with only the quizzes and the practice."],
 docs=[D("Attention Is All You Need", "https://arxiv.org/abs/1706.03762"), D("DPO paper", "https://arxiv.org/abs/2305.18290"), D("DeepSeek-R1", "https://arxiv.org/abs/2501.12948")],
 round2=["Explain RoPE, GQA and FlashAttention each in two sentences.", "Draw the training pipeline and mark where PPO, DPO and GRPO fit.", "Derive the pass@k estimator.", "Design an LLM-judge evaluation with its biases and mitigations."],
)

M["aifield"] = dict(
 title="One research idea, from paper to practice",
 intro="Each paper adds one capability to the agent loop. Map them onto it.",
 hops=[
  H("Reason", "Chain of thought, self-consistency, tree of thoughts: think before answering.", 1),
  H("Act", "ReAct and Toolformer: interleave thinking with tool calls.", 2),
  H("Reflect", "Reflexion: learn from failed attempts.", 3),
  H("Remember", "Generative agents and memory: store, retrieve, reflect.", 4, 9),
  H("Retrieve", "RAG surveys: chunking, retrieval, ranking.", 5),
  H("Code", "Agentic coding practices and tool design (ACI).", 6, 7),
  H("Compare and plan", "Vendor guides compared; crews, browsers; a study map.", 8, 9, 10),
 ],
 tips=["Read abstract, figure 1 and the results table first; decide if the rest is worth it.", "For every paper write: problem, idea, evidence, limits.", "Reproduce one idea in 30 lines of code.", "Compare papers by what they cost (tokens, time) not just accuracy.", "Keep a running list of terms in your glossary."],
 docs=[D("ReAct", "https://arxiv.org/abs/2210.03629"), D("Anthropic: Building effective agents", "https://www.anthropic.com/engineering/building-effective-agents"), D("Model Context Protocol", "https://modelcontextprotocol.io/")],
 round2=["Summarise five papers in one table: problem, idea, cost, limit.", "Implement ReAct in 50 lines.", "Design the memory for an agent that works for a week.", "Write your own reading plan for the next month."],
)

M["aibasics"] = dict(
 title="From one neuron to a GPU data centre",
 intro="Each stop builds on the one before: what generative AI is, how learning works, training and shipping models, and the infrastructure under them.",
 hops=[
  H("Generative AI", "Models that learn the patterns of data and sample new content; temperature trades safe for varied; prompt, retrieve, fine-tune or use a classic model.", 1),
  H("The AI map", "AI contains ML contains deep learning contains GenAI; supervised, unsupervised and reinforcement learning; always judge on unseen data.", 2),
  H("How learning works", "A neuron is a weighted sum and an activation; gradient descent and backpropagation; hidden layers solve what one neuron cannot.", 3),
  H("First models", "Baseline, train/validation/test, confusion matrix, label quality, augmentation, regression errors in real units.", 4),
  H("Edge AI", "Export to ONNX, verify against the original, quantise to INT8, benchmark one frame at a time against the frame budget; TensorRT on Jetson.", 5),
  H("Video AI", "Detection outputs, IoU and NMS, tracking IDs, counting line crossings, precision and recall, DeepStream pipelines.", 6),
  H("Accelerated data science", "Vectorised columnar code, Parquet, Polars; RAPIDS cuDF and cuML with zero code changes; profile first.", 7),
  H("AI data-centre operations", "GPU servers and networks, power and cooling, MIG and scheduling, DCGM metrics and alerts, failure handling.", 8),
 ],
 tips=[
  "Before choosing GenAI, ask which column the problem belongs to: a label or number (classic ML), your documents (RAG), a style (fine-tuning) or a multi-step task (an agent).",
  "Always beat a trivial baseline and report results on a test set you touched once.",
  "Most deployment bugs are preprocessing mismatches: same scaling, colour order and layout on the device as in training.",
  "Count tracks, not boxes; and test detectors on crowded, dark and blurry footage.",
  "Profile before buying GPUs: per-row Python and slow file formats are not fixed by hardware.",
  "In a GPU cluster, power, cooling and idle allocated GPUs are where the money goes; alert on all three.",
  "Retrieval-augmented generation (RAG) agents are covered in depth in the AI deep dives track (RAG and tools, vector search, RAG evaluation) and served at scale in AI infrastructure.",
 ],
 docs=[D("NVIDIA training and free self-paced courses", "https://www.nvidia.com/en-us/training/"), D("scikit-learn user guide", "https://scikit-learn.org/stable/user_guide.html"), D("ONNX Runtime documentation", "https://onnxruntime.ai/docs/"), D("Jetson AI Lab", "https://www.jetson-ai-lab.com/"), D("DeepStream SDK documentation", "https://docs.nvidia.com/metropolis/deepstream/dev-guide/"), D("RAPIDS documentation", "https://docs.rapids.ai/"), D("DCGM exporter", "https://github.com/NVIDIA/dcgm-exporter")],
 round2=["Explain to a non-technical friend, without jargon, how a chat model writes a sentence, then check your explanation against lessons 1 and 3.",
         "Collect 200 photos of two objects with your phone, train a classifier, and report a confusion matrix on a held-out set.",
         "Export one of your models to ONNX, quantise it, and report size, accuracy and p99 latency before and after.",
         "Sketch a camera-counting pipeline for a shop entrance and estimate how many cameras one GPU can serve.",
         "Take a slow notebook you have, profile it, and remove one row-by-row operation.",
         "Size the racks, power and MIG layout for 40 small inference services and 2 large ones."],
)

M["aiinfra"] = dict(
 title="One inference request, from GPU to platform",
 intro="Follow a request through the hardware and the serving stack, then through the platform that ships it.",
 hops=[
  H("GPU and memory", "Compute vs memory bandwidth, HBM, what fits where.", 1),
  H("Prefill and decode", "Two phases with different bottlenecks; the KV cache stores the past.", 2),
  H("Measure", "TTFT, tokens per second, throughput vs latency, percentiles.", 3),
  H("Serve", "vLLM-style engines, continuous batching, paged attention.", 4),
  H("Scale out", "Tensor, pipeline and data parallelism, sharding, routing.", 5, 6),
  H("Platform", "GitOps, Argo CD, KEDA autoscaling, MLflow and Kubeflow.", 7, 8),
  H("Observe and plan", "Metrics for GPUs and models, benchmarks, a reference architecture.", 9, 10),
 ],
 tips=["Decide the SLO (TTFT and tokens/s) before choosing hardware.", "Measure p95/p99, not averages; load-test with realistic prompt lengths.", "Memory, not compute, usually limits concurrency: do the KV-cache arithmetic.", "Autoscale on queue depth or tokens/s, not CPU.", "Keep model, config and prompts in Git and deploy through GitOps."],
 docs=[D("vLLM documentation", "https://docs.vllm.ai/"), D("Argo CD", "https://argo-cd.readthedocs.io/"), D("KEDA", "https://keda.sh/docs/")],
 round2=["Compute KV-cache size for a model and context length and the concurrency that fits on a GPU.", "Explain prefill vs decode and why batching helps decode.", "Sketch the reference architecture and mark each failure mode.", "Design an autoscaling policy and its alerts."],
)


M["systems"] = dict(
 title="One request, from the client to the disk and back, and everything that can go wrong",
 intro="Follow a single write through the system. Each hop has one idea that decides whether it is fast, safe and correct.",
 hops=[
  H("Client", "A timeout leaves the outcome unknown; retry with backoff and jitter, inside a budget and a deadline.", 6),
  H("Safe to repeat", "An idempotency key saved atomically with the work turns at-least-once into effectively-once.", 7),
  H("Fan-out", "Every extra service multiplies the chance of a slow call; hedge and set deadlines to protect p99.", 5),
  H("Placement", "Hash ring or logical shards decide which machine owns a key; hot shards and resharding are the costs.", 8, 9),
  H("Replication", "No shared clock; leader-follower lag; quorums R+W>N; consensus needs a majority.", 4, 8),
  H("The database", "Pages, B-trees and a buffer pool; indexes only help when the query can use them.", 2, 3),
  H("Correctness", "Name the consistency model; test for stale reads and write skew under failure.", 10),
  H("Write it down", "A design doc with testable goals, non-goals, real options and a rollback plan.", 11),
 ],
 tips=[
  "For any slow query: read the plan first, then ask how many rows are read versus returned.",
  "For any retry: ask what happens if the first attempt actually succeeded.",
  "For any 'it is eventually consistent': ask what a reader sees in the meantime and who is hurt by it.",
  "For any fan-out: compute 1 - (1 - p)^n before you build it.",
  "Write the design doc's non-goals first; they stop most scope arguments.",
 ],
 docs=[D("CMU 15-445 Database Systems", "https://15445.courses.cs.cmu.edu/"), D("Use The Index, Luke", "https://use-the-index-luke.com/"), D("Dynamo paper", "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf"), D("Jepsen analyses", "https://jepsen.io/analyses")],
 round2=[
  "Re-run the retry simulation with a different capacity and explain why jitter helped or did not.",
  "Pick a table you know, list its queries, and say which index each one needs.",
  "Explain R + W > N, vector clocks and Merkle trees in two sentences each.",
  "Write a one-page design doc for a rate limiter and have someone answer the review questions.",
 ],
)

_ab = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "aibank_lessons.json")))["lessons"]
def _a(*cards): return [l["n"] for l in _ab if l["card"] in cards]
M["aibank"] = dict(
 title="One AI interview answer, from the concept to the evidence",
 intro="Interview questions in this bank test four things: you know the concept, you can estimate with numbers, you can read evidence, and you can design and explain trade-offs.",
 hops=[
  H("Foundations", "Math, deep learning, the transformer, tokenisation and decoding: be able to derive and estimate, not only define.", *_a("math-classical-ml", "deep-learning", "transformers", "tokenization-decoding")),
  H("Models", "Post-training, inference and serving, GPU memory and quantisation: prefill and decode, KV cache, batching, memory arithmetic.", *_a("post-training", "inference-serving", "gpu-memory-quantization")),
  H("Applications", "RAG, prompting and structured output, evaluation, multimodal: measure before you tune.", *_a("rag", "prompting-structured-output", "evaluation", "multimodal")),
  H("Agents", "Agent loops, MCP, A2A and skills, multi-agent systems, sandboxes: tools, state, trust boundaries.", *_a("agents", "protocols", "multi-agent", "sandboxes", "evidence-reverse-engineering")),
  H("Production", "Releases, observability, cost and capacity, safety: how a model service is operated.", *_a("production-mlops", "cost-capacity", "safety")),
  H("Rounds", "System design, coding and behavioural rounds: structure your answer, state assumptions and trade-offs.", *_a("system-design", "coding", "behavioral")),
  H("Incidents", "Read the evidence first, form a hypothesis, find the root cause, then say what you would change.", *_a("scenarios")),
  H("Applied AI and GPU operations", "Chatbots in production, tool-using agents, PDF RAG, edge and video AI, accelerated data science and GPU clusters: work from numbers and evidence.", 55),
 ],
 tips=[
  "Cover the answer, say yours, then open it. Note the wrong answers: interviewers hear them often.",
  "Do levels 1 and 2 for your target topics first, then 3; level 4 is for staff-level interviews.",
  "For estimation questions, write the formula and units before the numbers.",
  "For incident scenarios, read every listing before forming a hypothesis, and say what evidence would change your mind.",
  "Re-derive the key formulas (attention cost, KV cache size, memory per parameter) until you can do them on a whiteboard.",
 ],
 docs=[D("Source repository (MIT licence)", "https://github.com/rohitg00/ai-engineering-from-scratch"), D("Attention Is All You Need", "https://arxiv.org/abs/1706.03762"), D("vLLM documentation", "https://docs.vllm.ai/")],
 round2=[
  "Redo the questions you missed, then answer the follow-ups out loud.",
  "Pick five estimation questions and solve them on paper without the answer.",
  "Take two incident scenarios and write the root cause in three sentences each before opening the walkthrough.",
  "Pair a system-design question with an incident scenario from the same system and tell them as one story.",
 ],
)

M["seniorqa"] = dict(
 title="One senior question, from the clarifying question to the follow-up",
 intro="Every senior design or incident answer follows the same route: clarify, fix the numbers, design, walk the failures, name the trade-offs and say how you will measure.",
 hops=[
  H("Map", "Which of the 20 questions are answered where; the six moves of a senior answer.", 1),
  H("Platform design", "Multi-region availability, zero-downtime upgrades and stateful migration: targets, order of steps, failure modes.", 2, 3, 4),
  H("Delivery", "GitOps for many teams, a fast pipeline, rollbacks that do not depend on the pipeline, and no config drift.", 5, 6, 7, 8),
  H("Infrastructure as code", "A half-failed Terraform apply: state, import, taint, locks and restores.", 9),
  H("Reliability", "Self-healing with bounds, and cascading failures with timeouts, bulkheads and breakers.", 10, 11),
  H("Incident", "A latency regression after a deploy: confirm, protect users, narrow by endpoint and hop, root-cause.", 12),
 ],
 tips=[
  "Say your assumptions and the numbers (availability, RTO, RPO, latency) in the first 30 seconds.",
  "For any 'rollback' or 'recovery' question, ask what path still works when the normal path is the thing that broke.",
  "For any 'at scale' question, name who owns what and what limits the blast radius.",
  "For any incident, stop the harm first, then find the cause.",
  "Finish with how you would know it works: the metric, the alert, the drill.",
 ],
 docs=[D("Google SRE Book: Addressing Cascading Failures", "https://sre.google/sre-book/addressing-cascading-failures/"), D("Argo CD ApplicationSet", "https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/"), D("Kubernetes: Safely drain a node", "https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/"), D("Terraform: import existing resources", "https://developer.hashicorp.com/terraform/cli/import"), D("AWS Well-Architected: Reliability pillar", "https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html")],
 round2=[
  "Pick a question, set a two-minute timer and answer out loud; then check which of the six moves you skipped.",
  "Change one number in a model (for example the failover time or the retry count) and predict the result before you run it.",
  "Pair Q16 (cascading failure) with Q19 (latency) and tell them as one incident story.",
  "Write your own answer to question 20 using the skeleton in lesson 1.",
 ],
)

M["dataeng"] = dict(
 title="One order, from the source system to the dashboard",
 intro="Follow one record through a data platform. Each hop has one idea that decides whether the number on the dashboard is right and on time.",
 hops=[
  H("Path", "The five stages and how to study.", 1),
  H("Languages", "Python from variables to classes, then reading messy files safely; SQL to ask and transform: joins, windows, de-duplication, upserts.", 2, 3, 4, 5, 6),
  H("Get and store", "pandas for tables in memory, APIs with pagination and retries, Parquet for analytics.", 7, 8, 9),
  H("Pipeline", "Incremental, idempotent, observable loads; write dispositions, schema contracts and backfills.", 10, 11),
  H("Model and trust", "Facts, dimensions and history; checks on every load; write, audit, publish.", 12, 13),
  H("Run", "A DAG with retries, re-runs and backfills, parameterised by date.", 14),
  H("Scale", "Partitions, shuffles and skew; logs, offsets and windows; the warehouse, ELT and dbt.", 15, 16, 17),
  H("Professional", "Tests, containers, CI, monitoring, cost and privacy; the capstone and the interview.", 18, 19),
 ],
 tips=[
  "For any pipeline: what happens if it runs twice, and what happens if it crashes halfway?",
  "For any join: which side is unique on the key? Compare row counts before and after.",
  "For any number that looks wrong: trace the lineage backwards and compare counts at each step.",
  "For any slow job: read less, shuffle less, then look for skew.",
  "For any new tool: which of the ideas in this track does it automate?",
 ],
 docs=[D("PostgreSQL tutorial: window functions", "https://www.postgresql.org/docs/current/tutorial-window.html"), D("pandas: 10 minutes to pandas", "https://pandas.pydata.org/docs/user_guide/10min.html"), D("Apache Parquet documentation", "https://parquet.apache.org/docs/"), D("Apache Airflow: core concepts", "https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/index.html"), D("dbt documentation", "https://docs.getdbt.com/"), D("Apache Spark: SQL performance tuning", "https://spark.apache.org/docs/latest/sql-performance-tuning.html"), D("Data Engineering Zoomcamp (DataTalks.Club)", "https://github.com/DataTalksClub/data-engineering-zoomcamp")],
 round2=[
  "Rewrite the keep-the-latest-row query and the upsert from memory, then run them.",
  "Run the ETL pipeline twice and explain, line by line, why the second run changes nothing.",
  "Explain a shuffle, skew and salting to someone in two minutes.",
  "Take the stream model and say what at-most-once would lose.",
  "Do milestone 1 of the capstone today.",
 ],
)

M["sqlprac"] = dict(
 title="One SQL answer, from the question to a checked result",
 intro="Every SQL problem is solved the same way: name the grain, look at the data, build the query in steps, check the edges, check the result.",
 hops=[
  H("Practise", "The shop database, the query runner and the checker; a method for any problem.", 1),
  H("Rows and columns", "SELECT, WHERE, ORDER BY, LIMIT; IN, BETWEEN, LIKE, IS NULL.", 2),
  H("Summaries", "GROUP BY, HAVING, CASE and conditional aggregation.", 3),
  H("Combining", "Inner, left, anti and self joins; avoid fan-out by aggregating first.", 4),
  H("Steps", "Subqueries, EXISTS, CTEs and recursive CTEs.", 5),
  H("Across rows", "ROW_NUMBER, RANK, running totals, LAG, moving averages, top N per group.", 6),
  H("Messy values", "Dates, text, COALESCE, pivots and NULL traps.", 7),
  H("Interview patterns", "Nth highest, duplicates, gaps and islands, retention, median, year to date.", 8),
  H("Changing data", "INSERT, UPDATE, DELETE, upserts, summary tables and query plans.", 9),
  H("Under pressure", "Six mixed problems against the clock.", 10),
 ],
 tips=[
  "Say what one row of the answer represents before writing anything.",
  "Check the row count after every join.",
  "Ties, NULLs and groups with zero are where most wrong answers come from.",
  "Write long queries as CTE steps and run each step on its own.",
  "Try for ten minutes before opening a hint, and write your own answer before reading a solution.",
 ],
 docs=[D("SQLite: SELECT", "https://www.sqlite.org/lang_select.html"), D("SQLite: window functions", "https://www.sqlite.org/windowfunctions.html"), D("PostgreSQL tutorial", "https://www.postgresql.org/docs/current/tutorial.html"), D("SQLite: date and time functions", "https://www.sqlite.org/lang_datefunc.html")],
 round2=[
  "Redo every problem you needed the solution for, a day later, without looking.",
  "Solve 8.4 (three days in a row) and 6.3 (top earner per department) from a blank file in under ten minutes each.",
  "Rewrite 5.4 with a window function instead of a correlated subquery.",
  "Pick any three problems and explain your solution out loud as if to an interviewer.",
 ],
)

M["dsa"] = dict(
 title="One coding question, from the brute force to a checked fast answer",
 intro="Every coding question follows the same route: understand it, work an example, state the brute force, remove the repeated work with the right structure, code it, then test and state the complexity.",
 hops=[
  H("Method", "The checker, Big-O, the cost of Python operations, and six steps for any problem.", 1),
  H("Lists", "Hash map of what you have seen, two pointers, running best, prefix sums.", 2),
  H("Lookups", "Counter, defaultdict, canonical keys, sets for runs, prefix sums with a map.", 3),
  H("Windows", "Fixed and variable sliding windows; two pointers on sorted data.", 4),
  H("Order of work", "Stacks, monotonic stacks and queues.", 5),
  H("Order of data", "Sorting, binary search on values and on answers, heaps.", 6),
  H("Nodes", "Linked lists, trees, recursion, depth-first and breadth-first traversal.", 7),
  H("Connections", "BFS, shortest paths, topological sort, Dijkstra.", 8),
  H("Smaller problems", "Dynamic programming tables and backtracking.", 9),
  H("Practice round", "Sessions, top per group, validation, k-way merge, an LRU cache.", 10),
  H("More connections", "Union-find, two-colouring, loops in directed graphs, minimum spanning trees, Bellman-Ford and multi-source BFS.", 11),
  H("More trees", "Diameter, lowest common ancestor, distances, tree DP, path sums, rebuilding a tree, rerooting and binary lifting.", 12),
 ],
 tips=[
  "Say the brute force and its Big-O before optimising.",
  "Ask about input size: it tells you which complexity is needed.",
  "Test the empty input, one item, duplicates and negatives before saying you are done.",
  "Most speed-ups come from a dictionary, sorting, two pointers, a window, a stack, a heap or a table.",
  "State the time and memory complexity at the end, unprompted.",
 ],
 docs=[D("Python: time complexity of built-in operations", "https://wiki.python.org/moin/TimeComplexity"), D("Python: collections", "https://docs.python.org/3/library/collections.html"), D("Python: heapq", "https://docs.python.org/3/library/heapq.html"), D("Python: bisect", "https://docs.python.org/3/library/bisect.html")],
 round2=[
  "Redo every problem you needed the solution for, a day later, from a blank file.",
  "Solve 4.2, 5.2 and 8.3 in under 15 minutes each while talking out loud.",
  "Write 9.3 top-down with functools.lru_cache, then compare with the table version.",
  "Implement the LRU cache of 10.5 without OrderedDict, using a dict and a doubly linked list.",
 ],
)

M["sysdesign"] = dict(
 title="One request through a large system, and the pattern that protects each hop",
 intro="Follow a request from the user to the data and back. At each hop one pattern decides whether the system stays fast and available as it grows.",
 hops=[
  H("Frame it", "Requirements, estimates, API, data model, design, deep dives, trade-offs.", 1),
  H("Front door", "Stateless services behind a load-aware balancer; rate limits and a gateway at the edge.", 2, 6),
  H("Fast reads", "Caches at every layer; cache-aside, TTL with jitter, stampede protection.", 3),
  H("Data", "Replicas for reads, partitions for writes, the right store for each shape.", 4),
  H("Slow work", "Queues, competing consumers, dead letters, the outbox.", 5),
  H("Consistency across services", "CQRS read models, event sourcing, sagas with compensation.", 7),
  H("Staying up", "Availability maths, redundancy, timeouts, breakers, graceful degradation.", 8),
  H("Put together", "A URL shortener and a social feed, step by step.", 9, 10),
 ],
 tips=[
  "Ask about scale before drawing a single box.",
  "Do the arithmetic out loud: per day to per second, item size to storage.",
  "For every component, say what happens when it fails.",
  "Name one trade-off for every choice you make.",
  "Finish with what you would monitor.",
 ],
 docs=[D("Azure Architecture Center: cloud design patterns", "https://learn.microsoft.com/en-us/azure/architecture/patterns/"), D("AWS Well-Architected Framework", "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html"), D("The System Design Primer", "https://github.com/donnemartin/system-design-primer"), D("Google SRE book", "https://sre.google/sre-book/table-of-contents/")],
 round2=[
  "Design a chat application in 40 minutes using the seven steps, then compare with lessons 5 and 10.",
  "Redo the estimates of lesson 1 for 100 million daily users and say what changes in the design.",
  "Change the load balancer model to 95% load and explain the result.",
  "List the dependencies of a product page and write what the page does without each one.",
 ],
)

M["secops"] = dict(
 title="One web shop, attacked and defended layer by layer",
 intro="Follow a single shop from design to an incident: model the threats, protect the logins and data, keep code and dependencies clean, lock down the infrastructure, gate every change, then detect and respond.",
 hops=[
  H("Think like an attacker", "CIA, threat vs vulnerability vs risk, STRIDE, least privilege, defence in depth.", 1),
  H("Protect identities", "Salted slow hashes, MFA, tokens, authorisation on every request.", 2, 5),
  H("Protect data", "Hashes, symmetric and public-key encryption, signatures, certificates, TLS.", 3),
  H("Protect the code", "Injection fixes, SAST with Bandit, human review of what scanners miss.", 4, 8),
  H("Protect the inputs", "Secrets out of code and history; dependencies, typosquats, hashes, SBOMs, signing.", 6, 7),
  H("Protect the platform", "Policy as code for Dockerfiles, Pods and cloud plans.", 9),
  H("Gate every change", "One CI gate with reviewed, expiring exceptions.", 10),
  H("Detect and respond", "Log detections, timelines, the incident lifecycle, interview answers.", 11),
  H("The 2025 list", "OWASP Top 10 2025 mapped to lessons; fail closed on exceptional conditions.", 12),
  H("Identity in depth", "OAuth, OIDC, SSO, passkeys; RBAC, ABAC, ACL; never one layer of checks.", 13, 14),
  H("API doors", "Rate limits, CORS, CSRF, XSS, SSRF and cloud metadata.", 15),
  H("Real attacks", "Phished maintainers, package worms, dependency confusion, AI as a supplier.", 16),
  H("No implicit trust", "Zero trust gateways; containers as Linux processes; cluster security layers.", 17, 18),
 ],
 tips=["Run the attack first, then the fix, and say in one sentence why the fix works.", "Keep a list of every control with the threat it stops.", "Re-run the pipeline lesson after changing any earlier script.", "Only ever test systems you own or have written permission to test.", "For interviews, practise the four answers in the last lesson out loud."],
 docs=[D("OWASP Top 10", "https://owasp.org/Top10/"), D("OWASP Cheat Sheet Series", "https://cheatsheetseries.owasp.org/"), D("NIST SP 800-63B (passwords)", "https://pages.nist.gov/800-63-3/sp800-63b.html"), D("SLSA", "https://slsa.dev/"), D("NIST SP 800-61 (incident handling)", "https://csrc.nist.gov/pubs/sp/800/61/r3/final")],
 round2=["Threat model an app you use with STRIDE and rank five risks.", "Explain salting and slow hashing to a non-technical friend.", "Find and fix an IDOR in a small API you write.", "Add a new rule to each scanner in this track and a test case that triggers it.", "Write the incident timeline for a leaked cloud key."],
)

M["aws"] = dict(
 title="One web shop on AWS, from an empty account to a deployed stack",
 intro="Each lesson adds one layer to the same shop: identity, storage, network, servers, scaling, data, functions, events, containers, monitoring, and finally everything as code.",
 hops=[
  H("Account", "Regions and zones, CLI and SDK, credentials, a budget first.", 1),
  H("Identity", "Policies, evaluation, groups, roles, temporary credentials.", 2),
  H("Storage", "Private, encrypted, versioned buckets; lifecycle; presigned links.", 3),
  H("Network and servers", "Public and private subnets in two zones, NAT, chained security groups, EC2, Session Manager.", 4),
  H("Scale", "Load balancer, health checks, auto scaling, target tracking.", 5),
  H("Data", "RDS done right; DynamoDB designed from its queries.", 6),
  H("Serverless and events", "Lambda handlers, versions and canaries; SQS, SNS, EventBridge.", 7, 8),
  H("Containers", "ECR, Fargate task definitions, ECS services, which compute to pick.", 9),
  H("Operate", "Logs, metrics, alarms, CloudTrail, cost.", 10),
  H("As code", "A CloudFormation pipeline deployed, verified and torn down.", 11),
 ],
 tips=["Create a budget alert before anything else in a real account.", "Run each script, then delete the moto lines only when you have a sandbox account and a budget.", "Tear down after every session; check the NAT gateway twice.", "Say the CLI equivalent of each boto3 call out loud.", "Draw the shop's architecture from memory after the last lesson."],
 docs=[D("AWS Well-Architected Framework", "https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html"), D("IAM policy evaluation logic", "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html"), D("boto3 documentation", "https://boto3.amazonaws.com/v1/documentation/api/latest/index.html"), D("AWS CLI command reference", "https://awscli.amazonaws.com/v2/documentation/api/latest/index.html"), D("moto", "https://docs.getmoto.org/")],
 round2=["Rebuild the VPC from lesson 4 as a CloudFormation template.", "Add the Lambda function and alarms to the project stack.", "Write a least-privilege policy for the ECS task role from scratch.", "Explain multi-AZ vs read replica vs backup in one minute.", "Estimate the monthly cost of the project with the AWS pricing calculator."],
)

M["aisec"] = dict(
 title="One agent, attacked through every door it has",
 intro="Follow a single AI agent from the text it reads to the actions it takes, and put a control at every step: input, context, tools, identity, memory, other agents, output and the data it leaves behind.",
 hops=[
  H("Why AI is different", "Instructions and data share one stream; agents act; three OWASP lists.", 1),
  H("Text that steers", "Direct, indirect and hidden prompt injection; structure beats persuasion.", 2),
  H("The LLM list", "Ten LLM risks; output handling, prompt leakage, tenant isolation, budgets.", 3),
  H("Three legs", "Private data + untrusted content + a way out; cut a leg.", 4),
  H("Agents acting", "Identity, delegation, memory provenance, cascades, approvals.", 5),
  H("Tools and servers", "MCP Top 10: poisoning, rug pulls, token passthrough, shadow servers.", 6),
  H("Contain", "Own identities, just-in-time access, egress allow-lists, sandboxes.", 7),
  H("Review", "Threat model an agent and mitigate proactively, reactively, detectively.", 8),
  H("Leftovers", "Shadow data, embedding inversion, retention and encryption.", 9),
  H("Both sides", "AI finding bugs and exploits; fuzzing; patch faster.", 10),
 ],
 tips=["For every agent you build, make the trifecta table before writing code.", "Turn each attack in this track into a test that must fail in CI.", "Read tool descriptions of every MCP server you install, as the model will.", "Practise explaining prompt injection to a non-technical manager in one minute.", "Only test systems you own or are authorised to test."],
 docs=[D("OWASP Top 10 for LLM Applications", "https://genai.owasp.org/llm-top-10/"), D("OWASP GenAI Security Project (agentic)", "https://genai.owasp.org/"), D("The lethal trifecta (Simon Willison)", "https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/"), D("MCP security best practices", "https://modelcontextprotocol.io/specification/draft/basic/security_best_practices"), D("CaMeL: defeating prompt injections by design", "https://arxiv.org/abs/2503.18813")],
 round2=["Threat-model an agent you use daily and rank five risks.", "Build the planner plus quarantined reader for an email assistant.", "Write an MCP client check that pins tool hashes.", "Design just-in-time access for a coding agent.", "Explain embedding inversion and its controls in two minutes."],
)

_ql = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qbank_lessons.json")))["lessons"]
def _q(topic): return [l["n"] for l in _ql if l["topic"] == topic]
M["qbank"] = dict(
 title="One answer shape for every interview question",
 intro="Whatever the topic, a strong answer has the same four beats. Use the topic lessons as the raw material.",
 hops=[
  H("Say it simply", "One everyday picture so the interviewer hears you understand the idea, not just the words.", 1),
  H("Name the parts", "List the components or steps in order. For scenario questions, list the request path or the triage order.", *_q("01")[:2], *_q("02")[:1]),
  H("Show the evidence", "Name the exact command or metric you would check first, and what a bad result looks like.", *_q("03")[:2], *_q("08")[:1]),
  H("Give the fix and the trade-off", "A fix without a trade-off sounds junior. Say what it costs and when you would not use it.", *_q("04")[:2], *_q("05")[:1], *_q("06")[:1]),
  H("Close with the sentence", "Finish with the two or three sentences from 'What to say to the interviewer', in your own words.", *_q("07")[:1], *_q("09")[:1], *_q("10")[:1]),
  H("Senior scenarios", "Git, Terraform, Ansible, Jenkins and monitoring at senior level: recovery, safe refactors, rollouts, alert design and SLOs.", 45),
 ],
 tips=[
  "Cover the answer, say yours out loud, then compare. Reading is not remembering.",
  "Do Basic first for your stack, then Scenario-based: most interviews are troubleshooting.",
  "Prepare two real stories (an incident, a migration) from your own work; the behavioural lessons show the shape.",
  "If you do not know, say how you would find out: the command, the doc page, who you would ask.",
  "Run the examples in the Lab or a free real machine; hands-on answers sound different.",
 ],
 docs=[D("Source repository (CC BY 4.0)", "https://github.com/priyankagupta7679/devops-interview-question-bank"), D("Kubernetes documentation: Tasks", "https://kubernetes.io/docs/tasks/"), D("Terraform documentation", "https://developer.hashicorp.com/terraform/docs")],
 round2=[
  "Redo only the cards you missed, then answer the Scenario lessons for your stack without looking.",
  "Pick five questions at random and answer each in 60 seconds, out loud, then compare.",
  "Pair a scenario question with a real incident from your own history and tell them as one story.",
 ],
)
json.dump(M, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "maps.json"), "w"), indent=1, ensure_ascii=False)
print("wrote", len(M), "tracks")
