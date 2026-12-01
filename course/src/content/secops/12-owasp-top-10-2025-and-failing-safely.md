---
track: secops
title: "The OWASP Top 10 (2025) mapped, and failing safely"
short: OWASP 2025
sub: The 2025 list in one table with where each risk is taught in this course, what changed since 2021, and the new category, mishandling exceptional conditions, shown as fail-open versus fail-closed code.
---

:::goals
- name the ten OWASP 2025 categories and what changed since 2021
- find the lesson in this course that teaches each one
- explain why software supply chain failures and exceptional conditions were added
- write code that fails closed and logs, instead of failing open
:::

## 1. The 2025 list

The **OWASP Top 10** ranks web application risks from data on real findings and a community survey. The 2025 edition:

| # | Category | In short | Where in this course |
| --- | --- | --- | --- |
| A01 | **Broken access control** | users reach data or actions they should not (IDOR, missing checks); SSRF now sits here | [5](#secops-5), [14](#secops-14), [15](#secops-15) |
| A02 | **Security misconfiguration** | public buckets, default settings, verbose errors | [9](#secops-9), [AWS S3](#aws-3) |
| A03 | **Software supply chain failures** (new, wider than "vulnerable components") | malicious or compromised packages, build systems, extensions | [7](#secops-7), [16](#secops-16) |
| A04 | **Cryptographic failures** | weak or missing encryption, bad key handling | [2](#secops-2), [3](#secops-3) |
| A05 | **Injection** | SQL, command, XSS: data treated as code | [4](#secops-4), [15](#secops-15) |
| A06 | **Insecure design** | logic flaws no scanner finds: a coupon used twice, a price from the client | [1](#secops-1), [8](#secops-8) |
| A07 | **Authentication failures** | credential stuffing, weak sessions, no MFA | [5](#secops-5), [13](#secops-13) |
| A08 | **Software or data integrity failures** | trusting unsigned updates, cookies or serialised data | [7](#secops-7), [10](#secops-10) |
| A09 | **Security logging and alerting failures** | no logs, or logs nobody is alerted on | [11](#secops-11), [AWS monitoring](#aws-10) |
| A10 | **Mishandling of exceptional conditions** (new) | what the code does on errors, timeouts and strange input | this lesson |

What moved: broken access control stays first and is still the most reported bug in bug-bounty programmes; misconfiguration rose to second as more of every system is configuration; supply chain became its own category because attacks such as the 2025 npm compromises ([lesson 16](#secops-16)) hit everyone downstream; injection dropped as frameworks escape by default.

## 2. A10: failing open versus failing closed

Most categories describe an attacker doing something clever. A10 is about **your code meeting something unexpected**: a dependency times out, a reply is half-written, a number is negative, input is in another script. The dangerous habit is a catch-all that lets the request through.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > failopen.py <<'EOF'
# OWASP 2025 A10, mishandling exceptional conditions: what does your code do when something unexpected happens?
import json

def check_permission(user, action, policy_service):
    return policy_service(user, action)          # may raise: timeout, bad data, outage...

def can_refund_fail_open(user, amount, policy_service):
    try:
        return check_permission(user, "refund", policy_service) and amount <= 5000
    except Exception:
        return True                               # "don't block customers if the policy service is down"

def can_refund_fail_closed(user, amount, policy_service):
    try:
        allowed = check_permission(user, "refund", policy_service)
    except TimeoutError:
        print("   log: policy service timeout, refund denied, alert sent")
        return False
    except (KeyError, ValueError) as e:
        print(f"   log: bad policy data ({type(e).__name__}), refund denied")
        return False
    return allowed and 0 < amount <= 5000

def healthy(user, action): return user == "support-lead"
def down(user, action): raise TimeoutError("policy service did not answer in 2 s")
def broken(user, action): return json.loads('{"allow": ')   # a half-written reply

cases = [("support-lead", 3000, healthy), ("intern", 3000, healthy), ("intern", 3000, down),
         ("intern", 90000, broken), ("support-lead", -500, healthy)]
for user, amount, svc in cases:
    print(f"{user:12} refund {amount:>6} with policy {svc.__name__:8} fail-open: {str(can_refund_fail_open(user, amount, svc)):5}  fail-closed: {can_refund_fail_closed(user, amount, svc)}")
EOF
python3 failopen.py
```

The fail-open version approved three refunds it should have refused: when the policy service was down, when it returned garbage, and a **negative** amount (a refund that pays the customer twice). The fail-closed version denies, logs what happened, and alerts.

Rules for exceptional conditions:

- **Deny by default** on any error in a security decision; catch specific exceptions, not everything.
- **Validate ranges and types** at the boundary (amounts, sizes, dates, encodings).
- **Log and alert** on the unexpected; an error nobody sees is a hidden outage or an attack in progress.
- Do not show stack traces or internal errors to users; show a reference ID instead.
- Test the unhappy paths: timeouts, empty and huge inputs, wrong types, Unicode. Fuzzing does this automatically ([AI security](#aisec-10)).

## Common misconceptions

- "The Top 10 is a checklist; if we cover it we are secure." It is an awareness list of common risks, not a complete standard; use OWASP ASVS for requirements.
- "Failing open is kinder to users." For security decisions it hands attackers a switch: make the dependency fail, get access.
- "Catching every exception keeps the app stable." It also hides bugs and attacks; catch what you can handle and let the rest fail loudly and safely.

## Practice (answers below)

1. Which category is a page that shows a full stack trace with the database host when an error occurs? Name two.
2. Add a case to `failopen.py` where the amount is the string `"3000"`. What do both versions do?
3. Why did OWASP widen "vulnerable and outdated components" into "software supply chain failures"?

:::recap
- OWASP 2025: **access control, misconfiguration, supply chain, crypto, injection, insecure design, authentication, integrity, logging and alerting, exceptional conditions**.
- New: **software supply chain failures** and **mishandling of exceptional conditions**; SSRF folded into access control.
- In security decisions, **fail closed**, catch specific errors, validate ranges, log and alert.
:::

:::note Answers
1. Security misconfiguration (verbose errors in production) and mishandling exceptional conditions (the error path leaks internals). 2. Fail-open: `"3000" <= 5000` raises TypeError, which the catch-all turns into True. Fail-closed: the TypeError is not caught by the specific handlers, so the request fails with an error instead of being approved; better still, validate `isinstance(amount, int)` first. 3. Real attacks now target the whole chain (maintainer accounts, build systems, CI, extensions), not just old versions with known CVEs.
:::

```quiz
? Which category is ranked first in OWASP 2025?
+ Broken access control
- Injection
- Cryptographic failures
- Insecure design
! Still the most common serious bug.

? A refund check returns True whenever the permission service throws an error. This is:
+ Failing open, a mishandling of exceptional conditions
- Defence in depth
- Rate limiting
- Least privilege
! Errors in security decisions must deny.

? Which new category covers compromised npm packages and build systems?
+ Software supply chain failures
- Security misconfiguration
- Logging and alerting failures
- Cryptographic failures
! It replaced and widened vulnerable components.
```
