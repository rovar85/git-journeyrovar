---
track: terraform
title: "Bringing existing things under control: import, state surgery, drift, debugging and linting"
short: Import and state surgery
sub: Adopt resources that were created by hand, generate their configuration, move and forget objects in state without destroying them, detect and accept drift, read Terraform's own logs when something makes no sense, and lint configurations before review.
---

:::goals
- adopt an existing object with an `import` block and generate its configuration
- rename with `moved`, stop managing with `removed` or `state rm`, and force a rebuild with `-replace`
- detect drift with `plan -refresh-only` and decide whether to accept or revert it
- debug with `TF_LOG`, `terraform console` and `terraform graph`
- lint with `terraform fmt -check`, `terraform validate` and `tflint`
:::

## The situation every team meets

Someone created resources by hand in the console last year. Now you want Terraform to manage them, without deleting and recreating anything that is in use. Or you split one big configuration into modules and need Terraform to understand that `aws_instance.web` is now `module.web.aws_instance.this`, not a new server. All of that is **state work**: changing what Terraform believes, without touching the real infrastructure.

:::warn Back up state before any surgery
Before changing state by hand, take a copy: `terraform state pull > backup.tfstate`. Remote backends with versioning (S3 versioning, for example) give you this automatically. Every command below can be undone with that copy.
:::

:::note About this lab
This lab machine cannot reach the Terraform Registry, so the `random` and `local` providers used below were placed in a local plugin folder (`~/.terraform.d/plugins`), which `terraform init` finds by itself and reports as "unauthenticated". On your own machine, `terraform init` downloads them from the registry and verifies their signatures.
:::

```setup
rm -rf ~/lab/tf9 && mkdir -p ~/lab/tf9
cat > ~/lab/tf9/versions.tf <<'EOF'
terraform {
  required_providers {
    random = { source = "hashicorp/random", version = "~> 3.6" }
    local  = { source = "hashicorp/local", version = "~> 2.5" }
  }
}
EOF
true
```

## Import: adopt an existing object

Since Terraform 1.5, import is part of the configuration: an `import` block names the address the object should have and its real-world ID. `terraform plan -generate-config-out=FILE` then writes a matching resource block for you, which you review and tidy.

Here the "existing object" is a port number an operator picked by hand, 8443, which we want Terraform to own as a `random_integer` (its import ID is `value,min,max`).

```run
cd ~/lab/tf9
cat > import.tf <<'EOF'
import {
  to = random_integer.archive_port
  id = "8443,8000,8999"
}
EOF
terraform init > /dev/null 2>&1
terraform plan -generate-config-out=generated.tf -no-color 2>&1 | grep -E 'will be imported|Plan:'
echo "--- generated configuration:"
grep -v '^#' generated.tf | sed '/^$/d'
terraform apply -auto-approve -no-color | grep -E 'Importing|Apply complete'
terraform state list
```

`Plan: 1 to import, 0 to add, 0 to change, 0 to destroy` is the line you want to see: nothing is created or destroyed, Terraform only starts tracking the object. If the plan shows a change after import, your configuration does not match reality yet; adjust it until the plan is clean.

After the import has been applied, the `import` block has done its job. You can delete it (or keep it as documentation; it is a no-op once the object is in state).

## Renaming without rebuilding: moved

Renaming a resource in code looks to Terraform like "delete the old one, create a new one". A `moved` block says it is the same object (lesson 4 used it for a refactor; here it is again next to its siblings).

```run
cd ~/lab/tf9
rm import.tf
sed -i 's/resource "random_integer" "archive_port"/resource "random_integer" "mailarchive_port"/' generated.tf
cat > moved.tf <<'EOF'
moved {
  from = random_integer.archive_port
  to   = random_integer.mailarchive_port
}
EOF
terraform plan -no-color | grep -E 'has moved to|Plan:|No changes'
terraform apply -auto-approve -no-color > /dev/null && terraform state list
```

## Stop managing without destroying: removed and state rm

Sometimes Terraform should **forget** an object but leave it running: it is moving to another team's configuration, or it was imported by mistake. Deleting the resource block would destroy it. Instead, use a `removed` block with `destroy = false` (Terraform 1.7 and later), which goes through review like any other change, or the older command `terraform state rm`, which acts immediately.

```run
cd ~/lab/tf9
cat > files.tf <<'EOF'
resource "local_file" "motd" {
  filename = "${path.module}/motd.txt"
  content  = "MailArchive lab server\n"
}
EOF
terraform apply -auto-approve -no-color | grep 'Apply complete'
rm files.tf
cat > removed.tf <<'EOF'
removed {
  from = local_file.motd
  lifecycle {
    destroy = false
  }
}
EOF
terraform plan -no-color | grep -E 'will no longer be managed|Plan:'
terraform apply -auto-approve -no-color | grep 'Apply complete'
echo "--- the file still exists, Terraform no longer tracks it:"
cat motd.txt; terraform state list
```

## Force a rebuild: -replace

The opposite case: the object is fine according to Terraform but broken in reality (a server with a corrupted disk). `terraform apply -replace=ADDRESS` destroys and recreates just that object. (The old command for this, `terraform taint`, is deprecated.)

```run
cd ~/lab/tf9
rm removed.tf
cat > token.tf <<'EOF'
resource "random_string" "session_salt" {
  length  = 12
  special = false
}
EOF
terraform apply -auto-approve -no-color > /dev/null
before=$(terraform state show -no-color random_string.session_salt | grep ' result ' | awk '{print $3}')
terraform apply -auto-approve -no-color -replace=random_string.session_salt | grep -E 'replaced|Apply complete' | sed 's/^ *# //'
after=$(terraform state show -no-color random_string.session_salt | grep ' result ' | awk '{print $3}')
[ "$before" != "$after" ] && echo "salt changed: the object was rebuilt"
```

## Drift: when reality changes behind Terraform's back

**Drift** is any difference between the real infrastructure and the last state Terraform recorded, usually from a manual change in the console. `terraform plan` notices it and proposes to change reality back to the code. Sometimes that is right (undo a hot-fix someone forgot to commit); sometimes the manual change was correct and the **code** should be updated. `terraform plan -refresh-only` shows only the drift, without proposing changes, and `apply -refresh-only` accepts it into state.

```run
cd ~/lab/tf9
cat > files.tf <<'EOF'
resource "local_file" "config" {
  filename = "${path.module}/arcsvc.conf"
  content  = "retries = 3\n"
}
EOF
terraform apply -auto-approve -no-color | grep 'Apply complete'
rm arcsvc.conf
echo "--- someone deleted the file by hand; what does Terraform see?"
terraform plan -refresh-only -no-color | grep -E 'has been deleted|changed outside of Terraform' | sed 's/^ *//'
terraform plan -no-color | grep -E 'will be created|Plan:'
terraform apply -auto-approve -no-color | grep 'Apply complete'; cat arcsvc.conf
```

Run `terraform plan` on a schedule (every night, in CI) and alert when it is not empty: that is drift detection, and it catches undocumented console changes within a day.

## Debugging: logs, console and graph

When an error makes no sense, ask Terraform what it is doing:

- `TF_LOG=DEBUG` (or `TRACE`, `INFO`, `WARN`, `ERROR`) prints Terraform's internal log, including provider API calls; `TF_LOG_PATH=file` sends it to a file. `TF_LOG_PROVIDER` limits it to providers.
- `terraform console` evaluates expressions against the real state: the fastest way to test a function or see what an attribute contains.
- `terraform graph` prints the dependency graph in DOT format (render it with Graphviz) to see why things happen in a certain order.

```run
cd ~/lab/tf9
TF_LOG=DEBUG TF_LOG_PATH=tf-debug.log terraform plan -no-color > /dev/null
grep -c '' tf-debug.log | awk '{print "debug log lines:", $1}'
grep -oE '\[(DEBUG|INFO|TRACE|WARN)\]' tf-debug.log | sort | uniq -c
echo 'random_integer.mailarchive_port.result' | terraform console
echo 'length(random_string.session_salt.result)' | terraform console
echo 'join(",", [for p in [80, 443, 8443] : p if p > 100])' | terraform console
```

## Lint before review: fmt, validate, tflint

Three cheap checks catch most problems before a human reads the pull request:

| Command | Catches |
|---|---|
| `terraform fmt -check -recursive` | formatting differences (exit code 3 when files need formatting) |
| `terraform validate` | syntax errors, wrong argument names, type errors |
| `tflint` | things that are valid but wrong: unused variables, deprecated syntax, missing version pins, provider-specific mistakes (with plugins, for example invalid AWS instance types) |

```run
cd ~/lab/tf9 && mkdir -p lint && cd lint
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = { source = "hashicorp/random" }
  }
}
variable "unused_region" {}
variable "name" {
    default = "ma01"
}
resource "random_pet" "x" {
  prefix = "${var.name}"
}
EOF
terraform fmt -check -no-color; echo "fmt exit code: $?"
terraform init > /dev/null 2>&1; terraform validate -no-color | head -1
tflint --no-color --format compact 2>&1 | sed 's/^main.tf:[0-9]*:[0-9]*: //' | sed 's/ (terraform_[a-z_]*)//' | sort
```

`fmt` lists the file that needs reformatting and exits with code 3, which fails a CI step. `validate` says the configuration is valid, and it is. `tflint` still finds six real problems: an unused variable, two variables without a type, a provider without a version constraint, no `required_version` for Terraform itself, and an interpolation that only wraps one reference (`"${var.name}"` should be `var.name`). Put all three commands in CI before `plan`.

<!-- deeper -->
## A worked solution and common mistakes

Task: a resource was created by hand. Import it, rename it in code, then hand it over to another configuration without destroying it, and prove the object survived every step.

```run
cd ~/lab && rm -rf tf9w && mkdir tf9w && cd tf9w
cp ../tf9/versions.tf .
printf 'import {\n  to = random_integer.port\n  id = "8123,8000,8999"\n}\nresource "random_integer" "port" {\n  min = 8000\n  max = 8999\n}\n' > main.tf
terraform init > /dev/null 2>&1
terraform apply -auto-approve -no-color | grep -E 'Apply complete'
sed -i '1,4d; s/"port"/"archive_port"/' main.tf
printf 'moved {\n  from = random_integer.port\n  to   = random_integer.archive_port\n}\n' >> main.tf
terraform apply -auto-approve -no-color | grep -E 'Apply complete'
terraform state show -no-color random_integer.archive_port | grep ' result '
printf 'removed {\n  from = random_integer.archive_port\n  lifecycle {\n    destroy = false\n  }\n}\n' > main.tf
terraform apply -auto-approve -no-color | grep -E 'Apply complete'
terraform state list | wc -l | awk '{print "objects still managed here:", $1}'
```

The value 8123 was never regenerated: import, rename and hand-over only changed Terraform's records.

:::warn Common mistakes
- **Editing `terraform.tfstate` by hand.** Use `import`, `moved`, `removed`, `state mv` and `state rm`; they keep the file consistent and versioned.
- **Deleting a resource block to "stop managing" it.** That destroys the object on the next apply. Use `removed` with `destroy = false`.
- **Importing and applying without a clean plan.** If the plan after import shows changes, Terraform will change the real object to match your guess. Fix the configuration first.
- **Leaving `TF_LOG=TRACE` set in CI.** Logs can contain secrets and are huge. Set it for one run only.
- **Running `plan` only when deploying.** Drift accumulates silently; plan on a schedule and alert on differences.
:::
<!-- /deeper -->

:::recap
- `import` block plus `plan -generate-config-out` adopts existing objects; the plan must show only "to import".
- `moved` renames, `removed { destroy = false }` or `state rm` forgets, `apply -replace` rebuilds: none of them touch unrelated objects.
- `plan -refresh-only` shows drift; decide whether to fix reality or update the code.
- `TF_LOG`, `terraform console` and `terraform graph` explain what Terraform is doing.
- `fmt -check`, `validate` and `tflint` belong in CI before plan.
:::

:::try Your turn
Create a `random_string` with `terraform apply`, then remove it from state with `terraform state rm`, and adopt it again with an `import` block (the import ID of `random_string` is its value). Confirm the value did not change. Then add an unused variable and make `tflint` find it.
:::

:::quiz
? What should the plan say right after you add an `import` block for an object that matches your configuration?
+ 1 to import, 0 to add, 0 to change, 0 to destroy
- 1 to add
- 1 to destroy, 1 to add
- No changes
! Import only starts tracking the object; anything else means the configuration does not match reality yet.
? You want Terraform to stop managing a database but keep it running. What do you use?
- Delete the resource block
+ A `removed` block with `destroy = false` (or `terraform state rm`)
- `terraform destroy -target`
- `terraform apply -replace`
! Deleting the block would destroy the database on the next apply.
? Which command shows only what changed outside Terraform, without proposing changes?
- `terraform validate`
- `terraform fmt -check`
+ `terraform plan -refresh-only`
- `terraform graph`
! refresh-only shows drift; apply -refresh-only accepts it into state.
? `terraform validate` passes, but a variable is declared and never used. Which tool reports it?
- `terraform fmt`
+ `tflint`
- `terraform console`
- `TF_LOG=DEBUG`
! validate checks correctness; tflint checks for valid-but-wrong code.
:::
