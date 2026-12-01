---
track: aisec
title: "Start here: why AI changes security"
short: Start here
sub: What is new when software can read untrusted text and act on it, the parts of an AI system an attacker can reach, the three OWASP lists that map the risks, and how this track is laid out.
---

:::goals
- explain why LLM applications and agents need extra security thinking
- draw the attack surface of an agent: input, model, memory, tools, other agents, output
- name the three OWASP lists for LLM apps, agentic systems and MCP
- know which lesson covers which risk
:::

:::note Before this track
You should know the basics of [Security and DevSecOps](#secops-1) (threat modelling, injection, access control, supply chain) and how agents work ([AI deep dive 7](#aideep-7), [agent security](#aideep-12)). This track goes deeper on AI-specific attacks and defences.
:::

## 1. What is actually new

Classic software separates **code** (trusted, written by you) from **data** (untrusted, from users). An LLM reads instructions and data as **one stream of text**, and it is built to follow instructions. So any text that reaches the model, an email, a web page, a PDF, a tool description, a memory note, can try to steer it. That is **prompt injection**, and no model is fully immune.

Agents raise the stakes: they **act**. They read inboxes, call APIs, run code, spend money and spawn other agents, often with a person's or a service's credentials. A misled chatbot says something wrong; a misled agent **does** something wrong.

## 2. The attack surface of an agent

Follow one request through an agent and mark every place untrusted text or a powerful action appears:

| Part | Example | Attacks |
| --- | --- | --- |
| **Input** | user chat, uploaded files | direct prompt injection, jailbreaks |
| **Context it reads** | emails, web pages, RAG documents, tool results | indirect prompt injection, data poisoning |
| **Model** | hosted or self-hosted | supply chain, poisoning, leakage of training data |
| **Memory** | long-term notes, vector stores | memory poisoning, data leakage between users |
| **Tools / MCP servers** | send_email, run_sql, pay | tool misuse, poisoned tool descriptions, excessive agency |
| **Identity** | the token the agent uses | privilege abuse, confused deputy |
| **Other agents** | planner, worker, reviewer | insecure inter-agent messages, cascading failures |
| **Output** | text rendered in a page, code that is executed | improper output handling (XSS, SQL), data exfiltration |

## 3. Three lists to know

- **OWASP Top 10 for LLM Applications (2025):** prompt injection, sensitive information disclosure, supply chain, data and model poisoning, improper output handling, excessive agency, system prompt leakage, vector and embedding weaknesses, misinformation, unbounded consumption. ([lesson 3](#aisec-3))
- **OWASP Top 10 for Agentic Applications:** goal hijack, tool misuse, identity and privilege abuse, agentic supply chain, unexpected code execution, memory and context poisoning, insecure inter-agent communication, cascading failures, human-agent trust exploitation, rogue agents. ([lesson 5](#aisec-5))
- **OWASP MCP Top 10:** token mismanagement, privilege escalation through scope creep, tool poisoning, supply chain, command injection, intent flow subversion, insufficient authentication and authorisation, lack of audit and telemetry, shadow MCP servers, context injection and over-sharing. ([lesson 6](#aisec-6))

The lists overlap; the ideas do not change: **treat model input and output as untrusted, limit what the agent can do, make risky actions need a human, and log everything.**

## 4. The track

Prompt injection (2), the LLM Top 10 in code (3), the lethal trifecta (4), agentic risks and identity (5), MCP security (6), sandboxing and zero trust for agents (7), threat modelling an agent (8), shadow data and leakage (9), and AI in attack and defence (10).

## Common misconceptions

- "A better model will fix prompt injection." Models get more resistant, but text that looks like instructions will always reach them; the system around the model must limit damage.
- "AI security is a new field with new rules." Most controls are classic: least privilege, input and output handling, approvals, logging, supply chain hygiene.
- "Our agent only reads data, so it is safe." Reading untrusted data is exactly how injection gets in; what matters is what else it can do.

## Practice (answers below)

1. List every source of text that reaches the model in an email assistant.
2. Which part of the attack-surface table does a malicious PDF in a RAG index belong to?
3. Name one classic security control that applies unchanged to agents.

:::recap
- LLMs mix **instructions and data** in one stream, so any text they read can steer them.
- Agents **act**, so mistakes become actions: map input, context, model, memory, tools, identity, other agents and output.
- Three OWASP lists: **LLM apps, agentic apps, MCP**; the core controls stay classic.
:::

:::note Answers
1. The user's request, the system prompt, each email body, subject and sender name, attachments, any web pages or files it opens, tool results, and memory notes. 2. Context it reads (indirect prompt injection and data poisoning), and memory if the index is shared. 3. Least privilege, for example a token that can read but not send email; others: logging, approvals for risky actions, input validation.
:::

```quiz
? Why is prompt injection hard to eliminate?
+ The model reads instructions and data as one stream of text
- Models are slow
- Prompts are encrypted
- It only affects old models
! The fix is limiting what a misled model can do.

? What makes agents riskier than chatbots?
+ They take actions with real permissions
- They use more tokens
- They are written in Python
- They cannot be logged
! A wrong action costs more than a wrong answer.

? Which list covers tool poisoning and shadow MCP servers?
+ The OWASP MCP Top 10
- The OWASP web Top 10
- CVSS
- The CIS benchmark
! MCP has its own list.
```
