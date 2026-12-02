---
track: ansible
title: "Variables in depth: precedence, Jinja2 filters, lookups and facts between hosts"
short: Variables in depth
sub: Know exactly which value wins and prove it with ansible-inventory, shape data with Jinja2 filters, read files and environment with lookups, and pass facts from one host to another.
---

:::goals
- predict which of several definitions of a variable wins, and check it with `ansible-inventory`
- use the Jinja2 filters you need every week: `default`, `join`, `map`, `selectattr`, `combine`, `to_nice_yaml`, `regex_replace`
- read files, environment variables and command output with lookups
- use `hostvars`, `groups` and `set_fact` to share information between hosts
- debug a variable with `debug: var=` and `-v`
:::

## Why precedence matters

The single most common Ansible surprise is "I changed the variable and nothing happened". It almost always means the same variable is defined in two places and the other one wins. Ansible has more than twenty levels; you only need to remember the ones real projects use, from weakest to strongest:

| Level (weakest first) | Typical use |
|---|---|
| role `defaults/main.yml` | safe defaults a user is expected to override |
| inventory `group_vars/all` | organisation-wide settings |
| inventory `group_vars/<group>` | settings for one group of servers |
| inventory `host_vars/<host>` | one server's exceptions |
| facts gathered from the host | what the machine reports about itself |
| play `vars:` and `vars_files:` | values fixed for one playbook |
| role `vars/main.yml` | values a role user should **not** override |
| `set_fact` and `register` during the run | values computed while running |
| `-e` / `--extra-vars` on the command line | one-off overrides; **always wins** |

Two rules of thumb fall out of the table. A more specific scope beats a general one (host beats group beats all). And role `defaults` are designed to lose, while role `vars` are designed to win.

@setup sshlab

```run
rm -rf ~/lab/ans7 && mkdir -p ~/lab/ans7/group_vars ~/lab/ans7/host_vars && cd ~/lab/ans7
cat > inventory.ini <<'EOF'
[maservers]
ma01 ansible_host=127.0.0.1 ansible_port=2222
[sqlservers]
sql01 ansible_host=127.0.0.1 ansible_port=2223
[prod:children]
maservers
sqlservers
[all:vars]
ansible_user=student
ansible_ssh_private_key_file=~/sshlab/client_key
ansible_ssh_common_args=-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR
EOF
printf '[defaults]\ninventory = inventory.ini\ninterpreter_python = auto_silent\nretry_files_enabled = False\nstdout_callback = default\n[ssh_connection]\npipelining = True\n' > ansible.cfg
printf 'log_level: info\nmax_retries: 3\n' > group_vars/all.yml
printf 'log_level: warn\n' > group_vars/prod.yml
printf 'max_retries: 5\n' > group_vars/maservers.yml
printf 'max_retries: 9\n' > host_vars/ma01.yml
ansible-inventory --graph
```

`prod` is a group of groups (`:children`). Now ask Ansible what each host will actually see, **without running anything**:

```run
cd ~/lab/ans7
ansible-inventory --host ma01 | grep -E '"(log_level|max_retries)"'
ansible-inventory --host sql01 | grep -E '"(log_level|max_retries)"'
```

`ma01` gets `max_retries: 9` from its own host file (host beats both groups) and `log_level: warn` from `prod` (a child group beats `all`). `sql01` has no host file and is not in `maservers`, so it keeps the `all` value 3. `ansible-inventory --host NAME` is the first thing to run when a value surprises you.

Now add play vars and an extra var, and watch the order:

```run
cd ~/lab/ans7
cat > show.yml <<'EOF'
- hosts: ma01
  gather_facts: false
  vars:
    log_level: debug
  tasks:
    - ansible.builtin.debug:
        msg: "max_retries={{ max_retries }} log_level={{ log_level }}"
EOF
ansible-playbook show.yml | grep -o 'max_retries=[^"]*'
ansible-playbook show.yml -e max_retries=1 -e log_level=error | grep -o 'max_retries=[^"]*'
```

Play `vars` beat the inventory, and `-e` beat everything.

:::warn Do not fight precedence with -e
Using `-e` in a pipeline to "fix" a value hides the real problem: two files disagree. Find the duplicate with `ansible-inventory --host` and delete one of them.
:::

## Jinja2 filters: shaping data

Everything inside `{{ }}` is a Jinja2 expression, and a filter, written `value | filter`, transforms a value. These cover most real playbooks:

| Filter | Does |
|---|---|
| `default('x')` | use `x` if the variable is undefined (avoid "undefined variable" failures) |
| `join(', ')` | turn a list into a string |
| `map(attribute='name')` | pick one field from every item in a list |
| `selectattr('enabled')` | keep only items where a field is true (or matches a test) |
| `combine(other)` | merge two dictionaries (later keys win) |
| `to_nice_yaml` / `to_nice_json` | render data structures readably in templates |
| `regex_replace('a', 'b')` | find and replace with a regular expression |
| `int`, `bool`, `upper`, `lower`, `length`, `unique`, `sort` | conversions and list helpers |

```run
cd ~/lab/ans7
cat > filters.yml <<'EOF'
- hosts: localhost
  connection: local
  gather_facts: false
  vars:
    services:
      - {name: indexing, port: 8081, enabled: true}
      - {name: storage, port: 8082, enabled: true}
      - {name: legacy-export, port: 8099, enabled: false}
    base_cfg: {max_retries: 3, timeout: 30}
    prod_cfg: {timeout: 60, tls: true}
  tasks:
    - ansible.builtin.debug:
        msg:
          - "enabled: {{ services | selectattr('enabled') | map(attribute='name') | join(', ') }}"
          - "ports: {{ services | map(attribute='port') | sort | join(' ') }}"
          - "merged: {{ base_cfg | combine(prod_cfg) }}"
          - "owner: {{ owner | default('platform-team') }}"
          - "hostname: {{ 'MA01.corp.example.com' | lower | regex_replace('\\..*$', '') }}"
          - "count: {{ services | length }}"
EOF
ansible-playbook filters.yml | sed -n '/"msg"/,/\]/p' | sed 's/^ *//'
```

Read a chain left to right: take `services`, keep the enabled ones, take their names, join them with commas. Chains like this replace whole loops of `set_fact`.

:::note Undefined variables fail on purpose
Without `default`, an undefined variable stops the play with an error. That is a feature: a typo in a variable name fails loudly instead of writing an empty value into a config file. Use `default` only where an empty or fallback value is genuinely correct, and `default(omit)` to leave a module argument out entirely.
:::

## Lookups: reading data from the control machine

Filters transform data; **lookups** fetch it, always on the machine running Ansible (not on the target host). The common ones: `file` (a file's content), `env` (an environment variable), `pipe` (the output of a command), `template` (render a template to a string), and `password` (generate and store a password once).

```run
cd ~/lab/ans7
echo "ssh-ed25519 AAAAexample ops@laptop" > ops_key.pub
cat > lookups.yml <<'EOF'
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.debug:
        msg:
          - "key: {{ lookup('ansible.builtin.file', 'ops_key.pub') | truncate(24) }}"
          - "build: {{ lookup('ansible.builtin.env', 'BUILD_ID') | default('local', true) }}"
          - "git user: {{ lookup('ansible.builtin.pipe', 'git config user.name') }}"
          - "same password twice: {{ lookup('ansible.builtin.password', 'pw.txt length=16') == lookup('ansible.builtin.password', 'pw.txt length=16') }}"
EOF
BUILD_ID=build-42 ansible-playbook lookups.yml | sed -n '/"msg"/,/\]/p' | sed 's/^ *//'
wc -c < pw.txt
```

The `password` lookup created `pw.txt` on the first call and returned the same value afterwards, which makes it safe to use in a play that runs every day. (For real secrets, keep that file in Ansible Vault, lesson 5.)

## Facts between hosts: hostvars, groups and set_fact

Each host has its own variables, but a play often needs another host's data: the web server's config must name the database server's address. Three tools:

- `groups['sqlservers']` is the list of host names in a group.
- `hostvars['sql01']` holds every variable and fact of `sql01`, readable from any host.
- `set_fact` creates a variable for the current host at run time; `register` saves a task's result.

```run
cd ~/lab/ans7
cat > cross.yml <<'EOF'
- hosts: sqlservers
  gather_facts: false
  tasks:
    - name: Find the database port on the database host
      ansible.builtin.shell: echo 5432
      register: port_check
      changed_when: false
    - ansible.builtin.set_fact:
        db_port: "{{ port_check.stdout | int }}"

- hosts: maservers
  gather_facts: false
  tasks:
    - name: Build the connection string from the other host's facts
      ansible.builtin.debug:
        msg: "db = {{ groups['sqlservers'] | first }}:{{ hostvars[groups['sqlservers'] | first]['db_port'] }}"
EOF
ansible-playbook cross.yml | grep '"msg"'
```

The first play ran on `sql01` and stored `db_port` there; the second play, on `ma01`, read it through `hostvars`. Facts set this way only live for the run; they disappear when the playbook ends.

## Debugging a variable

When a value is not what you expect:

1. `ansible-inventory --host NAME` shows the inventory's view (before any play runs).
2. `- ansible.builtin.debug: var=name` prints one variable inside the play; `var=hostvars[inventory_hostname]` prints everything the host sees (long).
3. `ansible-playbook -v` shows each task's result; `-vvv` adds the SSH connection details, for "unreachable" problems.

```run
cd ~/lab/ans7
cat > dbg.yml <<'EOF'
- hosts: ma01
  gather_facts: false
  tasks:
    - ansible.builtin.debug:
        var: group_names
    - ansible.builtin.debug:
        var: max_retries
EOF
ansible-playbook dbg.yml | grep -A4 '"group_names"\|"max_retries"' | grep -v '^--' | sed 's/^ *//'
```

`group_names` is a magic variable listing the groups this host belongs to. Note that `prod` does not appear: it is only a parent of the groups `ma01` is directly in, but its variables still apply.

<!-- deeper -->
## A worked solution and common mistakes

Task: from a list of users, render a sorted, comma-separated list of the admins' names, and fall back to "none" when there are none.

```run
cd ~/lab/ans7
cat > worked.yml <<'EOF'
- hosts: localhost
  connection: local
  gather_facts: false
  vars:
    users:
      - {name: asha, admin: true}
      - {name: ben, admin: false}
      - {name: chen, admin: true}
    nobody: []
  tasks:
    - ansible.builtin.debug:
        msg:
          - "{{ users | selectattr('admin') | map(attribute='name') | sort | join(', ') | default('none', true) }}"
          - "{{ nobody | selectattr('admin') | map(attribute='name') | join(', ') | default('none', true) }}"
EOF
ansible-playbook worked.yml | sed -n '/"msg"/,/\]/p' | sed 's/^ *//'
```

`default('none', true)`: the second argument `true` makes the default apply to empty values too, not only undefined ones. Without it, an empty string would stay empty.

:::warn Common mistakes
- **Defining the same variable in `group_vars` and `host_vars` by accident**, then editing the weaker one. Check with `ansible-inventory --host`.
- **Putting a user-facing setting in role `vars/`.** Users cannot override it except with `-e`. Settings meant to be changed belong in `defaults/`.
- **`{{ }}` at the start of an unquoted YAML value.** `msg: {{ x }}` is a YAML error; write `msg: "{{ x }}"`.
- **Expecting a lookup to run on the target.** Lookups run on the control machine; to read a file on the target, use `slurp` or `command`.
- **Naming a variable after a task keyword** such as `retries`, `delay`, `name`, `register` or `environment`. Ansible 2.19 warns ("Found variable using reserved name"), and in some places the keyword silently wins. Use a prefix: `ma_retries`, `max_retries`.
- **Using `default` everywhere.** It hides typos. Let undefined variables fail unless a fallback is really correct.
:::
<!-- /deeper -->

:::recap
- Precedence, weakest to strongest: role defaults, group_vars/all, group, host_vars, facts, play vars, role vars, set_fact/register, `-e`.
- `ansible-inventory --graph` and `--host NAME` show the inventory and each host's final values.
- Filters (`selectattr`, `map`, `join`, `combine`, `default`, `regex_replace`) shape data; lookups (`file`, `env`, `pipe`, `password`) fetch it on the control machine.
- `groups`, `hostvars` and `set_fact` pass data between hosts during a run.
:::

:::try Your turn
Give `max_retries` a value in `group_vars/all`, `group_vars/maservers`, `host_vars/ma01` and play `vars`. Predict what each host sees, then check with `ansible-inventory --host` and a debug task. Then write one filter chain that prints the ports of the enabled services above, sorted, separated by commas.
:::

:::quiz
? `max_retries` is 3 in `group_vars/all`, 5 in `group_vars/maservers` and 9 in `host_vars/ma01`. What does `ma01` (in maservers) get?
- 3
- 5
+ 9
- An error: the variable is defined twice
! The most specific scope wins: host beats group beats all.
? Which always wins?
- role `vars/`
- play `vars:`
+ `-e` on the command line
- `host_vars`
! Extra vars have the highest precedence.
? Where does `lookup('file', 'x.txt')` read `x.txt` from?
+ The control machine running Ansible
- The target host
- The Ansible Galaxy server
- The inventory file
! Lookups run on the control machine. Use `slurp` to read a file on the target.
? Which expression gives the names of only the enabled services?
- `services | join(', ')`
+ `services | selectattr('enabled') | map(attribute='name')`
- `services | combine('enabled')`
- `services | default('enabled')`
! selectattr filters the list, map picks one field.
:::
