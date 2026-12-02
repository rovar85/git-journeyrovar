---
track: terraform
title: "Guard rails in the code: validation, preconditions, check blocks, sensitive values and dynamic blocks"
short: Validation and conditions
sub: Reject bad input before anything is planned, state the assumptions each resource relies on, keep running health checks that warn without blocking, keep secrets out of logs (and learn where they still leak), and generate repeated nested blocks from data.
---

:::goals
- validate input variables with clear error messages, including rich object types with `optional()`
- state assumptions with `precondition` and guarantees with `postcondition`
- use `check` blocks for warnings that do not stop a run
- mark values `sensitive`, and know that state still stores them in plain text
- generate repeated nested blocks with `dynamic`
:::

## Fail early, fail clearly

A typo in a variable should stop Terraform **before** it plans anything, with a message that says what is wrong. Without validation, the bad value travels into a cloud API call and comes back as an obscure provider error, or worse, it is accepted and creates the wrong thing.

Terraform gives you four places to put rules, from earliest to latest:

| Where | When it runs | Use it for |
|---|---|---|
| `validation` in a `variable` | before planning | the input itself is valid (format, range, allowed values) |
| `precondition` in a resource or output | during plan or apply, before that object | assumptions that involve other values (the chosen size exists in this region) |
| `postcondition` | after the object is created or read | guarantees the rest of the configuration relies on |
| `check` block | at the end of every plan and apply | ongoing health: warns, never blocks |

```setup
rm -rf ~/lab/tf8 && mkdir -p ~/lab/tf8
true
```

## Variable validation

```run
cd ~/lab/tf8
cat > variables.tf <<'EOF'
variable "environment" {
  type        = string
  description = "Where this MailArchive stack runs"
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "server_name" {
  type = string
  validation {
    condition     = can(regex("^ma[0-9]{2}$", var.server_name))
    error_message = "server_name must look like ma01: 'ma' and two digits, lower case."
  }
}

variable "retention_days" {
  type    = number
  default = 30
  validation {
    condition     = var.retention_days >= 7 && var.retention_days <= 3650
    error_message = "retention_days must be between 7 and 3650."
  }
}
EOF
cat > main.tf <<'EOF'
resource "terraform_data" "archive" {
  input = "${var.server_name}-${var.environment}-${var.retention_days}d"
}
output "archive" { value = terraform_data.archive.output }
EOF
terraform init > /dev/null 2>&1
terraform plan -no-color -var environment=test -var server_name=MA1 -var retention_days=2 2>&1 | grep -E 'must (be|look)' | sed 's/^│ *//'
```

All three mistakes are reported at once, each with its own message, and nothing was planned. `can(...)` turns an expression that would error (a regex that does not match) into `false`, which is the usual way to test formats.

```run
cd ~/lab/tf8
terraform apply -auto-approve -var environment=prod -var server_name=ma01 | grep -E 'archive = |Apply complete'
```

### Rich objects with optional attributes

Real modules take structured input. `optional(type, default)` makes an attribute optional and fills in a default, so callers pass only what differs. Validation can then check every item of a list or map with `alltrue` and a `for` expression.

```run
cd ~/lab/tf8 && mkdir -p objects && cd objects
cat > main.tf <<'EOF'
variable "servers" {
  type = map(object({
    size     = string
    disk_gb  = optional(number, 100)
    backup   = optional(bool, true)
  }))
  validation {
    condition     = alltrue([for name, s in var.servers : contains(["small", "medium", "large"], s.size)])
    error_message = "Every server size must be small, medium or large."
  }
}
output "normalised" { value = var.servers }
EOF
terraform init > /dev/null 2>&1
terraform apply -auto-approve -no-color -var 'servers={ma01={size="large"}, ma02={size="small", disk_gb=500, backup=false}}' | sed -n '/^Outputs:/,$p' | sed '1,2d'
terraform plan -var 'servers={ma03={size="huge"}}' 2>&1 | grep -o 'Every server size must be[^.]*'
```

`ma01` got the defaults `disk_gb = 100` and `backup = true` without the caller writing them.

## Preconditions and postconditions

Some rules involve more than one value, so they cannot live in a single variable. A `precondition` inside a resource's `lifecycle` is checked before Terraform creates or changes that resource; a `postcondition` is checked right after, against the real result (`self`).

```run
cd ~/lab/tf8 && mkdir -p conditions && cd conditions
cat > main.tf <<'EOF'
variable "environment" { type = string }
variable "replicas"    { type = number }

locals {
  min_replicas = { dev = 1, staging = 2, prod = 3 }
}

resource "terraform_data" "deployment" {
  input = { env = var.environment, replicas = var.replicas }
  lifecycle {
    precondition {
      condition     = var.replicas >= local.min_replicas[var.environment]
      error_message = "${var.environment} needs at least ${local.min_replicas[var.environment]} replicas; got ${var.replicas}."
    }
    postcondition {
      condition     = self.output.replicas == var.replicas
      error_message = "The deployment did not record the requested replica count."
    }
  }
}
EOF
terraform init > /dev/null 2>&1
terraform plan -var environment=prod -var replicas=1 2>&1 | grep -oE 'Resource precondition failed|prod needs at least[^.]*'
terraform apply -auto-approve -var environment=dev -var replicas=1 | grep 'Apply complete'
```

The same value, `replicas = 1`, is fine for dev and refused for prod: that is a rule a single variable validation cannot express. Preconditions are also how a module documents what it assumes about its inputs, so a misuse fails with your message instead of a cloud error.

## check blocks: health checks that only warn

A `check` block runs its assertions at the end of every plan and apply, but a failure is a **warning**, not an error. Use it for things you want to hear about without blocking the deployment: a certificate expiring soon, an endpoint not answering, a budget nearly used.

```run
cd ~/lab/tf8 && mkdir -p checks && cd checks
cat > main.tf <<'EOF'
variable "cert_days_left" { default = 12 }

check "certificate_not_expiring" {
  assert {
    condition     = var.cert_days_left > 30
    error_message = "The MailArchive TLS certificate expires in ${var.cert_days_left} days: renew it."
  }
}

resource "terraform_data" "web" { input = "web" }
EOF
terraform init > /dev/null 2>&1
terraform apply -auto-approve 2>&1 | grep -E 'Warning: Check block assertion failed|expires in|Apply complete' | sed 's/^│ //'
```

The apply completed, and the warning was printed. In a pipeline you can surface these warnings in the pull request without making them gates.

## Sensitive values, and where they still leak

Marking a variable or output `sensitive = true` hides it from plan and apply output and from logs. Terraform also refuses to show a non-sensitive output that is derived from a sensitive value, so you cannot leak it by accident.

```run
cd ~/lab/tf8 && mkdir -p secrets && cd secrets
cat > main.tf <<'EOF'
variable "db_password" {
  type      = string
  sensitive = true
}
resource "terraform_data" "db" {
  input = { user = "masvc", password = var.db_password }
}
output "connection" {
  value     = "postgres://masvc:${var.db_password}@sql01:5432/archive"
  sensitive = true
}
EOF
terraform init > /dev/null 2>&1
TF_VAR_db_password='S3cr3t-lab-only' terraform apply -auto-approve | grep -E 'password|connection'
echo "--- but the state file stores it in plain text:"
grep -c 'S3cr3t-lab-only' terraform.tfstate
echo "--- and anyone who can run terraform output can read it:"
terraform output -raw connection; echo
```

So `sensitive` protects the **screen and the logs**, not the data. The value is in `terraform.tfstate` in plain text, which is why state must live in an encrypted, access-controlled backend (lesson 4) and why the best secret is one Terraform never sees: let the cloud generate it and store it in a secrets manager, and pass only its name or ARN. Newer Terraform versions add **ephemeral** variables and write-only arguments that are never written to state; use them where your providers support them.

`TF_VAR_name` environment variables are the usual way to pass secrets in CI, because a `-var` on the command line ends up in shell history and process lists.

## dynamic blocks: repeated nested blocks from data

Some resources take repeated nested blocks, like the `ingress` rules of an AWS security group. Writing ten nearly identical blocks by hand invites mistakes; a `dynamic` block generates them from a list or map. `for_each` sets what to loop over, and `content` is the body of each generated block, with the current item available as `<label>.value`.

Example (not run here: it needs the AWS provider):

```
variable "ingress_ports" {
  default = { https = 443, smtp = 587, imap = 993 }
}

resource "aws_security_group" "mailarchive" {
  name   = "mailarchive"
  vpc_id = var.vpc_id

  dynamic "ingress" {
    for_each = var.ingress_ports
    content {
      description = ingress.key
      from_port   = ingress.value
      to_port     = ingress.value
      protocol    = "tcp"
      cidr_blocks = ["10.0.0.0/8"]
    }
  }
}
```

The same idea at the resource level is `for_each` (lesson 3), which you can try here: the `for` expression below builds exactly the list a `dynamic` block would loop over.

```run
cd ~/lab/tf8 && mkdir -p dyn && cd dyn
cat > main.tf <<'EOF'
variable "ingress_ports" {
  default = { https = 443, smtp = 587, imap = 993 }
}
output "rules" {
  value = [for name, port in var.ingress_ports : "${name}: tcp ${port} from 10.0.0.0/8"]
}
EOF
terraform init > /dev/null 2>&1
terraform apply -auto-approve -no-color | sed -n '/^Outputs:/,$p' | sed '1,2d'
```

Use `dynamic` sparingly: it makes a configuration harder to read. If the list never changes, writing the blocks out is clearer.

<!-- deeper -->
## A worked solution and common mistakes

Task: a variable `cidr` must be a valid IPv4 network with a prefix between /16 and /24; reject anything else with one clear message.

```run
cd ~/lab/tf8 && mkdir -p worked && cd worked
cat > main.tf <<'EOF'
variable "cidr" {
  type = string
  validation {
    condition     = can(cidrhost(var.cidr, 0)) && can(regex("/(1[6-9]|2[0-4])$", var.cidr))
    error_message = "cidr must be an IPv4 network from /16 to /24, for example 10.20.0.0/16."
  }
}
output "first_host" { value = cidrhost(var.cidr, 1) }
EOF
terraform init > /dev/null 2>&1
for c in 10.20.0.0/16 10.20.0.0/28 not-a-cidr; do
  printf '%-14s ' "$c"
  terraform apply -auto-approve -var "cidr=$c" 2>&1 | grep -oE 'first_host = "[^"]*"|cidr must be an IPv4 network' | head -1
done
```

`cidrhost` errors on anything that is not a network, and `can()` turns that error into `false`, so one rule checks both the format and the prefix size.

:::warn Common mistakes
- **Validating in `main.tf` with `count` tricks or `file("ERROR")`.** Use `validation`, `precondition` and `check`; they give real messages.
- **Believing `sensitive = true` encrypts anything.** It only hides values from output. Protect the state backend.
- **Passing secrets with `-var` on the command line.** Use `TF_VAR_...` environment variables from the CI secret store, or better, never give Terraform the secret at all.
- **Turning every rule into a precondition that blocks deploys.** Ongoing health belongs in `check` blocks, which warn.
- **`dynamic` everywhere.** It hides structure. Use it when the number of blocks really varies.
:::
<!-- /deeper -->

:::recap
- `validation` checks one variable before planning; `can()` turns errors into `false`; `optional()` gives object attributes defaults.
- `precondition` and `postcondition` in `lifecycle` express rules across values and guarantees about results.
- `check` blocks warn at the end of every run without blocking.
- `sensitive` hides values from output only; state still holds them in plain text.
- `dynamic` generates repeated nested blocks from a map or list.
:::

:::try Your turn
Write a variable `instance_size` that only accepts `small`, `medium` or `large`, and a resource with a precondition that prod must not use `small`. Add a `check` block that warns when `backup_retention_days` is below 14. Run plan with a good and a bad combination of each and read every message.
:::

:::quiz
? Where does a rule about a single input variable (for example its format) belong?
+ A `validation` block inside the `variable`
- A `check` block
- A `postcondition`
- A comment in the README
! Variable validation runs before anything is planned.
? What happens when a `check` block assertion fails?
- The apply stops with an error
+ Terraform prints a warning and the run continues
- The resource is destroyed
- The state is locked
! check blocks are for health warnings, not gates.
? A variable is marked `sensitive = true`. Where can its value still be read?
- Nowhere: it is encrypted
- Only in the plan output
+ In the state file, in plain text
- In the provider's logs only
! Protect the state backend; sensitive only hides values from output.
? What does `can(regex("^ma[0-9]{2}$", var.server_name))` return for `MA1`?
- An error that stops Terraform
+ `false`
- `true`
- `null`
! `can` converts the error of a failed match into `false`, which the validation then rejects with your message.
:::
