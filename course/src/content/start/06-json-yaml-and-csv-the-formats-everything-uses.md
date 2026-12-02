---
track: start
title: "JSON, YAML and CSV: the formats everything uses"
short: Data formats
sub: Almost every tool you will learn reads or writes one of three text formats. See the same data in all three, convert between them, and meet the mistakes that break real deployments.
---

:::goals
- read and write JSON, YAML and CSV
- say which tools use which format
- spot the YAML traps: indentation, tabs and values that change type
- read an error message that points to a line and column
:::

## 1. Why this matters before anything else

Kubernetes, Docker Compose, Ansible and GitHub Actions are configured in **YAML**. Web APIs, cloud tools and most programs exchange **JSON**. Spreadsheets, reports and data pipelines use **CSV**. If you can read these three, half of every later lesson is already familiar.

| Format | Looks like | Used for |
| --- | --- | --- |
| **JSON** | `{"name": "web", "replicas": 3}` | APIs, configuration files, logs, cloud command output |
| **YAML** | `name: web` on one line, `replicas: 3` on the next | Kubernetes, Docker Compose, Ansible, CI pipelines |
| **CSV** | `name,replicas` then `web,3` | spreadsheets, exports, data pipelines |

The building blocks are always the same: **key-value pairs** (a name and its value), **lists** (several values in order), and **nesting** (a value that is itself a list or a set of pairs).

## 2. The same data three ways

```run
mkdir -p ~/lab/formats && cd ~/lab/formats
cat > formats.py <<'EOF'
# The same information in three formats you will meet every day, and the mistakes that bite beginners.
import csv, io, json
import yaml                                   # PyYAML: pip install pyyaml (already in the lab)

as_json = '{"name": "web", "replicas": 3, "ports": [80, 443], "env": {"MODE": "prod", "DEBUG": false}}'
as_yaml = """
name: web
replicas: 3
ports:
  - 80
  - 443
env:
  MODE: prod
  DEBUG: false
"""
as_csv = "name,replicas,port\nweb,3,80\nweb,3,443\n"

a = json.loads(as_json); b = yaml.safe_load(as_yaml)
print("JSON gives:", a)
print("YAML gives:", b)
print("same data?", a == b)
rows = list(csv.DictReader(io.StringIO(as_csv)))
print("CSV gives rows:", rows, "<- every value is text, even 3")

print("\nYAML surprises:")
for text in ['country: NO', 'version: 1.10', 'version: "1.10"', 'time: 12:30', 'zip: 01234']:
    print(f"  {text:18} -> {yaml.safe_load(text)}")

print("\nIndentation is structure in YAML:")
bad = "env:\n  MODE: prod\n DEBUG: false\n"
try: yaml.safe_load(bad)
except yaml.YAMLError as e: print("  error:", str(e).splitlines()[0], "| line", e.problem_mark.line + 1)
try: yaml.safe_load("env:\n\tMODE: prod\n")
except yaml.YAMLError as e: print("  a TAB:", str(e).splitlines()[0])
try: json.loads('{"name": "web",}')
except json.JSONDecodeError as e: print("  JSON trailing comma:", e.msg, "at column", e.colno)

print("\nConvert YAML to JSON (what many tools do inside):")
print(" ", json.dumps(b))
EOF
python3 formats.py
```

Read the output from the top:

- JSON and YAML produced **exactly the same data**. YAML is just a lighter way to write it: no braces or quotes, and **indentation** shows what belongs to what.
- In CSV every value is **text**: the program has to decide that `3` is a number.
- **YAML surprises.** `NO` became `False` (in older YAML rules, yes/no/on/off are true/false); `1.10` became the number `1.1`; `12:30` became `750` (read as base-60); `01234` became `668` (read as octal). The fix every time: **put quotes around values that must stay text**, like versions, zip codes, times and country codes.
- **Indentation errors** point to a line: three spaces instead of two, or a **tab**, breaks the file. Set your editor to insert spaces.
- **JSON is strict**: a trailing comma after the last item is an error, and keys need double quotes.

## 3. Habits that save hours

- Use an editor that understands these formats (VS Code with the YAML extension shows errors as you type).
- Validate before you deploy: `python3 -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" file.yaml`, `python3 -m json.tool file.json`, `kubectl apply --dry-run=client -f file.yaml`.
- To read JSON from commands, use `jq` (for example `aws ec2 describe-instances | jq '.Reservations[].Instances[].InstanceId'`).
- Comments: YAML allows `# comments`; JSON does not.

## Common misconceptions

- "YAML is a different kind of data from JSON." YAML is a superset of JSON for most uses; they describe the same structures.
- "Spaces and tabs are the same." In YAML a tab is an error, and the number of spaces changes the meaning.
- "If it looks like a number it is a number." Versions, zip codes and phone numbers must be quoted text.

## Practice (answers below)

1. Write this as YAML: a list called `users` with two entries, each with a `name` and an `admin` flag.
2. Why might `version: 3.10` in a CI file install Python 3.1?
3. A CSV export shows `00123` as `123` in a spreadsheet. Why, and how do you keep it?

:::recap
- **JSON** for APIs, **YAML** for configuration, **CSV** for tables; all built from key-value pairs, lists and nesting.
- YAML: **indentation is structure**, no tabs, and **quote** values that must stay text.
- Validate files before deploying; read the line and column in the error.
:::

:::note Answers
1. `users:` then `  - name: asha` / `    admin: true` / `  - name: ben` / `    admin: false`. 2. YAML reads 3.10 as the number 3.1; write `"3.10"` so it stays text. 3. The spreadsheet guesses it is a number and drops leading zeros; import the column as text, or quote it in the file.
:::

```quiz
? What does YAML read `country: NO` as?
+ False
- The text NO
- An error
- Norway
! Older YAML rules treat yes/no/on/off as true/false; quote it.

? Which is valid JSON?
+ {"a": 1}
- {a: 1}
- {"a": 1,}
- {'a': 1}
! JSON needs double-quoted keys and no trailing comma.

? What breaks a YAML file that looks right?
+ A tab character used for indentation
- A comment starting with #
- A list item starting with -
- A space after the colon
! YAML forbids tabs for indentation.
```
