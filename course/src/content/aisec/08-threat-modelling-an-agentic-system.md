---
track: aisec
title: "Threat modelling an agentic system"
short: Threat modelling
sub: Turn an agent design into a ranked list of risks: describe components, identities, tools and memory; ask the agentic questions at every flow; then mitigate in three scopes: proactive, reactive and detective.
---

:::goals
- describe an agent design in a form you can review
- find threats with STRIDE plus the agentic questions
- rank findings and attach a concrete fix to each
- organise mitigations into proactive, reactive and detective controls
:::

## 1. Describe the system first

You cannot threat-model what you cannot see. Write down: what the agent is for; whose **identity** it uses; its **tools** and whether each reads, writes, brings in untrusted content or talks externally; its **memory**; **other agents** it talks to; which actions need a **human**; what is **logged**. Then draw the data flows ([STRIDE](#secops-1) works per flow).

At each flow ask the agentic questions: Can untrusted text reach here? Could this flow change the agent's goal? Whose authority is used? Could this action be irreversible? Would anyone notice?

## 2. A design reviewed

```run
mkdir -p ~/lab/aisec && cd ~/lab/aisec
cat > threat_model.py <<'EOF'
# Threat model an agent design: list components and data flows, then ask the agentic questions at every
# flow and rank what you find. The output is the start of a review, not the end of one.
design = {
  "name": "Finance assistant",
  "acts_as": "shared service account",        # or "the requesting user (delegated, scoped)"
  "tools": {"read_invoices": "read", "read_email": "read+untrusted", "create_payment": "write", "approve_payment": "write",
            "web_search": "untrusted+external"},
  "memory": "long-term notes, written by the agent, no provenance",
  "other_agents": ["reconciliation", "reporting"],
  "human_approval": [],                        # actions that need a person
  "logs": "model calls only",
}
findings = []
def f(sev, threat, where, fix): findings.append((sev, threat, where, fix))
t = design["tools"]
if design["acts_as"] == "shared service account":
    f(5, "identity and privilege abuse", "acts_as", "act on behalf of the user with scoped, short-lived tokens")
if any("untrusted" in v for v in t.values()) and any(v == "write" for v in t.values()):
    f(5, "goal hijack via indirect prompt injection", "read_email/web_search -> payments", "plan before reading untrusted content; quarantine it")
if "approve_payment" in t and "approve_payment" not in design["human_approval"]:
    f(5, "tool misuse: agent can approve its own payments", "approve_payment", "remove the tool or require two humans")
if "no provenance" in design["memory"]:
    f(4, "memory and context poisoning", "memory", "store source and trust level; never treat memory as policy")
if design["other_agents"]:
    f(3, "cascading failures / insecure inter-agent trust", "->".join(design["other_agents"]), "downstream agents verify, not just trust")
if design["logs"] != "all tool calls":
    f(3, "no audit trail of actions", "logs", "log every tool call with who, what, why, result")
p = any(k in t for k in ("read_invoices", "read_email")); u = any("untrusted" in v for v in t.values()); x = any("external" in v for v in t.values())
if p and u and x: f(4, "lethal trifecta: data can be exfiltrated", "read_* + web_search", "drop one leg or put egress behind an allow-list")
print(f"Threat model: {design['name']}  ({len(findings)} findings)")
for sev, threat, where, fix in sorted(findings, key=lambda x: -x[0]):
    print(f"  [{'HIGH' if sev >= 5 else 'MED ' if sev >= 4 else 'LOW '}] {threat:48} at {where:32} fix: {fix}")
EOF
python3 threat_model.py
```

Seven findings, three high. The fixes are specific: act **on behalf of the user** with scoped tokens; **plan before reading** untrusted email and web content; **remove** the approve tool (an agent should never approve its own payments); give memory **provenance**; drop a **trifecta** leg; make downstream agents **verify**; log every tool call. Encode your organisation's rules the same way and run the check on every agent design in review.

## 3. Mitigations in three scopes

- **Proactive** (before anything happens): least privilege and RBAC for agents, scoped delegation, input and tool hardening, sandboxing, secure defaults, red-teaming before launch.
- **Reactive** (when something happens): kill switch, credential revocation, rollback of actions, incident runbooks that include agents ([incident response](#secops-11)).
- **Detective** (to know it is happening): full action logs, behaviour baselines, alerts on unusual tools, data access or destinations; **transparency** into what agents exist and what they do, so subtle problems are noticed even when everything "seems fine".

## 4. Practical tips

- Threat-model **early** and **again** when tools, data or autonomy change.
- Include people from security, the product team and whoever operates the agent.
- Reuse published guidance: OWASP's agentic threats and mitigations guide, the three OWASP lists, and frameworks such as MAESTRO for layered agent architectures.
- Turn each high finding into a **test** you can re-run (an injection that must fail, an approval that must be required).

## Common misconceptions

- "Threat modelling is a document we write once." It is a repeated activity; the agent's tools and data change often.
- "Only the model needs reviewing." Most findings are in identity, tools, memory and connections.
- "A single big flaw causes incidents." Usually several moderate weaknesses line up.

## Practice (answers below)

1. Change `acts_as` in `threat_model.py` to delegated and remove `approve_payment`. Which findings remain?
2. Add a rule that flags a design where `human_approval` is empty but there is any `write` tool.
3. Give one proactive, one reactive and one detective control for a coding agent.

:::recap
- **Describe** identity, tools, memory, agents, approvals and logs before judging.
- Ask **STRIDE plus agentic questions** at each flow; rank and attach fixes.
- Mitigate in **proactive, reactive and detective** scopes; repeat as the system changes.
:::

:::note Answers
1. Goal hijack (still reads untrusted content and can create payments), memory poisoning, cascading failures, no audit trail, and the trifecta. 2. `if not design['human_approval'] and any(v == 'write' for v in t.values()): f(4, 'irreversible actions without a human', 'tools', 'require approval for write tools')`. 3. Proactive: sandbox plus a repo-scoped token. Reactive: revoke the token and revert its commits. Detective: alert on pushes outside working hours or to protected branches.
:::

```quiz
? What should you write down first when threat-modelling an agent?
+ Its identity, tools, memory, connections, approvals and logging
- Its model's parameter count
- The UI colours
- The cloud region only
! You need the system description.

? An agent can approve its own payments. Best fix?
+ Remove the approve tool or require humans
- A longer prompt
- A bigger model
- More memory
! Separation of duties.

? A kill switch and credential revocation are which kind of control?
+ Reactive
- Proactive
- Detective
- Decorative
! They act when something goes wrong.
```
