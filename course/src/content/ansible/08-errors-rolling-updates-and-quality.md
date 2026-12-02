---
track: ansible
title: "When things fail: error handling, rolling updates, delegation and linting"
short: Errors and rollouts
sub: Decide what counts as failure and change, recover with block and rescue, check preconditions with assert, roll a change through servers one at a time and stop on the first failure, run a step on another machine, and catch mistakes before they run with ansible-lint.
---

:::goals
- define failure and change yourself with `failed_when` and `changed_when`
- handle errors with `block`, `rescue` and `always` instead of `ignore_errors`
- stop early with `assert` when a precondition is not met
- roll out to a few hosts at a time with `serial` and `max_fail_percentage`
- run a task somewhere else with `delegate_to` and only once with `run_once`
- wait for real conditions with `until` and `wait_for`, know when to use `async`, and lint playbooks with `ansible-lint`
:::

## Who decides what "failed" means

By default a task fails when the module says so: for `command` and `shell`, a non-zero exit code. That is often wrong in both directions. `grep` exits 1 when it finds nothing, which is not an error. A health script may exit 0 while printing `ERROR`. And `command` always reports "changed", even when it only read something, which ruins your change report and triggers handlers for nothing.

`failed_when` and `changed_when` replace Ansible's guess with your rule.

@setup sshlab

```run
rm -rf ~/lab/ans8 && mkdir -p ~/lab/ans8 && cd ~/lab/ans8
cat > inventory.ini <<'EOF'
[maservers]
ma01 ansible_host=127.0.0.1 ansible_port=2222
ma02 ansible_host=127.0.0.1 ansible_port=2223
[all:vars]
ansible_user=student
ansible_ssh_private_key_file=~/sshlab/client_key
ansible_ssh_common_args=-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR
EOF
printf '[defaults]\ninventory = inventory.ini\ninterpreter_python = auto_silent\nretry_files_enabled = False\n[ssh_connection]\npipelining = True\n' > ansible.cfg
mkdir -p /tmp/lab-hosts/ma01 /tmp/lab-hosts/ma02
printf 'status=OK\nqueue=12\n' > /tmp/lab-hosts/ma01/health.txt
printf 'status=ERROR disk full\nqueue=980\n' > /tmp/lab-hosts/ma02/health.txt
cat > check.yml <<'EOF'
- hosts: maservers
  gather_facts: false
  tasks:
    - name: Read the health file (reading never changes anything)
      ansible.builtin.command: cat /tmp/lab-hosts/{{ inventory_hostname }}/health.txt
      register: health
      changed_when: false
      failed_when: "'ERROR' in health.stdout or (health.stdout | regex_findall('queue=(\\d+)') | first | int) > 500"
EOF
ansible-playbook check.yml | grep -E '^(ok|fatal|changed):|ok=' | sed 's/=> {.*//' | sed 's/ \+/ /g'
```

`ma01` is fine. `ma02` failed by **our** rule (an `ERROR` line or a queue over 500), even though `cat` itself succeeded. And nothing reported "changed", because `changed_when: false` told the truth: reading a file changes nothing.

## block, rescue, always

`ignore_errors: true` hides a failure and carries on as if nothing happened, which is rarely what you want. A `block` groups tasks; if any task in it fails, Ansible runs the `rescue` tasks instead of stopping, and `always` runs in every case. It is try, catch, finally for infrastructure.

```run
cd ~/lab/ans8
cat > deploy.yml <<'EOF'
- hosts: maservers
  gather_facts: false
  tasks:
    - name: Deploy a new config, roll back if the check fails
      block:
        - name: Keep a copy of the current config
          ansible.builtin.copy:
            src: "/tmp/lab-hosts/{{ inventory_hostname }}/health.txt"
            dest: "/tmp/lab-hosts/{{ inventory_hostname }}/health.bak"
            remote_src: true
        - name: Write the new version marker
          ansible.builtin.lineinfile:
            path: "/tmp/lab-hosts/{{ inventory_hostname }}/health.txt"
            line: "version=2"
        - name: Check the service after the change
          ansible.builtin.command: grep -q 'status=OK' /tmp/lab-hosts/{{ inventory_hostname }}/health.txt
          changed_when: false
      rescue:
        - name: Put the old config back
          ansible.builtin.copy:
            src: "/tmp/lab-hosts/{{ inventory_hostname }}/health.bak"
            dest: "/tmp/lab-hosts/{{ inventory_hostname }}/health.txt"
            remote_src: true
        - name: Say what happened
          ansible.builtin.debug:
            msg: "rolled back on {{ inventory_hostname }}: {{ ansible_failed_task.name }}"
      always:
        - name: Record that a deployment was attempted
          ansible.builtin.lineinfile:
            path: /tmp/lab-hosts/deploy.log
            line: "{{ inventory_hostname }} attempted"
            create: true
EOF
ansible-playbook deploy.yml | grep -E '"msg": "rolled|ok=' | sed 's/^ *//' | sed 's/ \+/ /g'
grep -c version=2 /tmp/lab-hosts/ma01/health.txt /tmp/lab-hosts/ma02/health.txt
sort /tmp/lab-hosts/deploy.log
```

`ma01` passed the check and kept version 2. `ma02` failed the check, the rescue put its old file back (so no `version=2` there), and the play summary shows `rescued=1` instead of a failure. The `always` task ran on both. `ansible_failed_task` and `ansible_failed_result` tell the rescue what went wrong.

## assert: refuse to start when a precondition is wrong

Many incidents start with a playbook doing the right thing in the wrong place. `assert` checks conditions up front and stops with a clear message.

```run
cd ~/lab/ans8
cat > guard.yml <<'EOF'
- hosts: maservers
  gather_facts: false
  vars:
    target_env: "{{ env | default('unset') }}"
  tasks:
    - ansible.builtin.assert:
        that:
          - target_env in ['staging', 'prod']
          - ansible_play_hosts_all | length <= 10
        fail_msg: "Refusing to run: env must be staging or prod (got {{ target_env }})"
        success_msg: "Preconditions OK for {{ target_env }}"
      run_once: true
EOF
ansible-playbook guard.yml 2>&1 | grep -o '"msg": "[^"]*"' | head -1
ansible-playbook guard.yml -e env=staging | grep -o '"msg": "[^"]*"'
```

`run_once: true` checks it once for the whole play instead of once per host.

## Rolling updates: serial and max_fail_percentage

By default Ansible runs each task on **all** hosts before moving to the next task. For a restart that means every server goes down at the same moment. `serial` runs the whole play on a batch of hosts at a time (`1`, `2`, or a percentage like `25%`), and `max_fail_percentage` stops the rollout as soon as too many hosts in a batch fail. That turns a bad change into one broken server instead of all of them.

```run
cd ~/lab/ans8
printf 'status=OK\nqueue=12\n' > /tmp/lab-hosts/ma01/health.txt
printf 'status=ERROR disk full\nqueue=980\n' > /tmp/lab-hosts/ma02/health.txt
cat > rolling.yml <<'EOF'
- hosts: maservers
  gather_facts: false
  serial: 1
  max_fail_percentage: 0
  order: reverse_inventory
  tasks:
    - name: Take this server out of the load balancer (runs on the controller)
      ansible.builtin.lineinfile:
        path: /tmp/lab-hosts/lb-pool.txt
        line: "{{ inventory_hostname }}"
        state: absent
        create: true
      delegate_to: localhost
    - name: Upgrade and check
      ansible.builtin.command: grep -q 'status=OK' /tmp/lab-hosts/{{ inventory_hostname }}/health.txt
      changed_when: false
    - name: Put it back in the pool
      ansible.builtin.lineinfile:
        path: /tmp/lab-hosts/lb-pool.txt
        line: "{{ inventory_hostname }}"
      delegate_to: localhost
EOF
printf 'ma01\nma02\n' > /tmp/lab-hosts/lb-pool.txt
ansible-playbook rolling.yml | grep -E '^PLAY|^(fatal|ok|changed):|NO MORE HOSTS' | sed 's/=> {.*//' | sed 's/ \+/ /g; s/\*//g'
echo "--- load balancer pool afterwards:"; cat /tmp/lab-hosts/lb-pool.txt
```

With `order: reverse_inventory` the bad host `ma02` went first, failed its check, and the rollout **stopped**: `ma01` was never touched, and it is still in the pool serving traffic. `ma02` stays out of the pool until someone fixes it. That is exactly the behaviour you want from a production rollout.

`delegate_to: localhost` ran the load balancer edits on the control machine on behalf of each server, the standard pattern for talking to a load balancer, a DNS API or a monitoring system during a rollout.

## Waiting for things: until, retries and wait_for

Deployments are full of waiting: for a service to come up after a restart, for a port to open, for an API to report healthy. Never use a fixed `pause`; wait for the actual condition. Any task can be retried until a condition holds with `until`, `retries` and `delay`, and ports and files have a dedicated module, `wait_for`.

```run
cd ~/lab/ans8
rm -f /tmp/lab-hosts/ma01/ready
cat > wait.yml <<'EOF'
- hosts: ma01
  gather_facts: false
  tasks:
    - name: Start a slow "service" that becomes ready after 3 seconds
      ansible.builtin.shell: (sleep 3; echo ok > /tmp/lab-hosts/ma01/ready) > /dev/null 2>&1 &
      changed_when: true
    - name: Wait until it reports ready
      ansible.builtin.command: cat /tmp/lab-hosts/ma01/ready
      register: ready
      until: ready.rc == 0
      retries: 10
      delay: 1
      changed_when: false
    - name: Wait for the lab SSH port to be open
      ansible.builtin.wait_for:
        host: 127.0.0.1
        port: 2222
        timeout: 10
    - ansible.builtin.debug:
        msg: "ready after {{ ready.attempts }} attempts"
EOF
ansible-playbook wait.yml > wait.out
echo "checks that found it not ready yet: $(grep -c 'FAILED - RETRYING' wait.out)"
grep -o '"msg": "[^"]*"' wait.out
```

Each "FAILED - RETRYING" message is one check that was not yet true; the task succeeded as soon as the file appeared, not after a fixed sleep.

**Long jobs: async and poll.** An SSH connection held open for a 20 minute database migration can time out. `async: SECONDS` runs the task in the background on the host, and `poll: N` checks it every N seconds; with `poll: 0` Ansible starts it and moves on, and you collect the result later with `async_status`.

Example (not run here: background jobs do not survive this lab's SSH sandbox):

```
- name: Start a slow reindex without waiting
  ansible.builtin.command: /opt/ma/bin/reindex --all
  async: 3600
  poll: 0
  register: job

- name: Collect it later
  ansible.builtin.async_status:
    jid: "{{ job.ansible_job_id }}"
  register: result
  until: result.finished
  retries: 120
  delay: 30
```

## Quality: ansible-lint and collections

`ansible-lint` reads playbooks and roles and flags problems before anything runs: missing task names, `command` where a module exists, unquoted octal file modes, deprecated syntax. Run it in CI next to `ansible-playbook --syntax-check`.

```run
cd ~/lab/ans8
cat > sloppy.yml <<'EOF'
- hosts: maservers
  tasks:
    - shell: mkdir -p /tmp/lab-hosts/x
    - copy: src=check.yml dest=/tmp/lab-hosts/x/check.yml mode=644
EOF
ansible-lint --nocolor -q sloppy.yml 2>&1 | grep -oE '^[a-z-]+\[[a-z-]+\]|^[a-z-]+:' | sort | uniq -c
```

Each line is a rule ID you can look up. The fixes: name every task, use the `file` module instead of `mkdir`, write module names in full (`ansible.builtin.copy`), use YAML arguments instead of `key=value`, and quote modes (`mode: "0644"`), because an unquoted `644` is read as the decimal number 644, which is not the permission you meant.

Modules beyond the built-in ones (AWS, Kubernetes, network devices, Windows) come in **collections**, installed from Ansible Galaxy. Pin them in a `requirements.yml` so every machine and CI run gets the same versions.

Example (not run here; this lab has no access to Galaxy):

```
# requirements.yml
collections:
  - name: amazon.aws
    version: ">=9.0.0,<10.0.0"
  - name: kubernetes.core
    version: "5.2.0"

ansible-galaxy collection install -r requirements.yml
```

<!-- deeper -->
## A worked solution and common mistakes

Task: run a "migration" on all servers two at a time, treat output containing `WARN` as a change but not a failure, and stop if more than half of a batch fails.

```run
cd ~/lab/ans8
cat > worked.yml <<'EOF'
- hosts: maservers
  gather_facts: false
  serial: 2
  max_fail_percentage: 50
  tasks:
    - name: Migrate
      ansible.builtin.shell: "echo 'WARN: 3 rows skipped'"
      register: mig
      changed_when: "'WARN' in mig.stdout or 'migrated' in mig.stdout"
      failed_when: mig.rc != 0 or 'FATAL' in mig.stdout
EOF
ansible-playbook worked.yml | grep -E 'ok=' | sed 's/ \+/ /g'
```

Both hosts report `changed=1` and `failed=0`: the warning is a change worth reporting, not a failure.

:::warn Common mistakes
- **`ignore_errors: true` to make a red run green.** The failure is still there; use `failed_when` with a real rule, or `block`/`rescue` with a real recovery.
- **Leaving `command` and `shell` tasks reporting "changed" every run.** Handlers fire for nothing and nobody trusts the report. Add `changed_when`.
- **Rolling out to everything at once.** Use `serial` and `max_fail_percentage: 0` for anything that restarts services.
- **`delegate_to` without thinking about variables.** The task runs on the delegate but uses the variables of the original host, which is what you usually want; `inventory_hostname` is still the original host.
- **Unquoted file modes.** `mode: 644` is not `0644`. Quote them.
:::
<!-- /deeper -->

:::recap
- `failed_when` and `changed_when` put you in charge of what failure and change mean.
- `block`/`rescue`/`always` recover from errors; `ansible_failed_task` tells the rescue what failed.
- `assert` with `run_once` refuses to start in the wrong place.
- `serial` plus `max_fail_percentage` turns a bad rollout into one broken server, not all of them.
- `delegate_to: localhost` runs a step on the controller (load balancer, DNS, monitoring); `until`/`retries`, `wait_for` and `async`/`poll` handle waiting and slow work.
- `ansible-lint` and pinned collections keep playbooks safe and repeatable.
:::

:::try Your turn
Write a play with `serial: 1` that removes each host from a pool file on the controller, runs a check, and puts it back. Make the check fail on the second host only and confirm the first host is back in the pool while the second is not. Then run `ansible-lint` on your play and fix every finding.
:::

:::quiz
? A `command` task only reads a file. What should you add so it stops showing as changed?
- `ignore_errors: true`
+ `changed_when: false`
- `failed_when: false`
- `serial: 1`
! Reading is not a change; say so explicitly.
? With `serial: 1` and `max_fail_percentage: 0`, the first host fails. What happens?
- Ansible skips that host and continues with the rest
+ The play stops before touching the other hosts
- All hosts are rolled back automatically
- The failure is ignored
! That is the point of a rolling update: one broken server, not all of them.
? Where does a task with `delegate_to: localhost` run?
+ On the control machine, on behalf of the current host
- On every host in the inventory
- On the first host only
- Nowhere: it is a dry run
! Typical uses: a load balancer, DNS or monitoring API.
? Which section of a block runs whether the tasks succeeded or failed?
- `rescue`
+ `always`
- `when`
- `handlers`
! rescue runs only on failure; always runs every time.
:::
