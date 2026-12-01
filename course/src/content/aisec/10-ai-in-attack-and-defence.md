---
track: aisec
title: "AI in attack and defence: bug hunting, reverse engineering and what comes next"
short: AI offence and defence
sub: Models now find real vulnerabilities, write exploits and speed up reverse engineering, for attackers and defenders. A mutation fuzzer shows the find-bugs loop; then what talks from security researchers and conferences say defenders should do.
---

:::goals
- describe how AI is changing vulnerability discovery and reverse engineering
- run a fuzzer and turn a crash into a bug fix
- explain why the defender's window to patch is shrinking
- plan how a team should use AI for defence, safely and legally
:::

## 1. What has changed

- **Bug finding at scale.** Google's **Big Sleep** (Project Zero with DeepMind) used an AI agent to find a real, exploitable memory-safety bug in SQLite in 2024, and later found and helped stop exploitation of others. Researchers such as Nicholas Carlini have shown current models finding serious bugs in web applications and even the heavily hardened **Linux kernel**, writing working exploits, and estimating how much money could be taken from vulnerable smart contracts. The models are better at this than many people assume.
- **Reverse engineering in minutes.** Security researchers report tasks that took days, such as working out how a vendor encrypts its firmware updates, done in minutes with an AI agent driving a disassembler through MCP and checking its guesses with entropy analysis.
- **Attackers use AI too.** Ransomware groups use AI to run negotiations; phishing is better written; models help with exploit development from **patch diffs**, so the time between a fix being published and attacks on unpatched systems shrinks.
- **AI against infrastructure.** Tests of models doing Kubernetes hardening and penetration testing show strong results with confident mistakes: useful in skilled hands, dangerous when trusted blindly.

The long view (from Mikko Hyppönen's Black Hat 2025 keynote, after 30+ years in the field): every big technology shift, PCs, the internet, mobile, now AI, brought new attacks, and security improved most when platforms got **safer by default** (firewalls on by default, locked-down mobile operating systems). AI is the largest shift yet, for both sides.

## 2. The loop machines run

Fuzzing is the classic automated bug finder: feed slightly broken inputs, watch for crashes, keep the interesting ones. AI tools add understanding of the code, but the loop is the same.

```run
mkdir -p ~/lab/aisec && cd ~/lab/aisec
cat > fuzz.py <<'EOF'
# Machines finding bugs: a tiny mutation fuzzer against a parser with a hidden bug. AI-based tools such as
# Google's Big Sleep go further (they read code and reason about it), but they share this loop: try, observe, keep what is interesting.
import random
def parse_record(data: bytes):
    """Format: 1 byte name length, the name, 1 byte count, then `count` 2-byte numbers.
    Python stops a real over-read, so we model what C code would do: trust the lengths in the input."""
    n = data[0]; name = data[1:1 + n]
    count = data[1 + n]                                    # IndexError if the name length points past the end
    if 2 + n + 2 * count > len(data):                       # C would just keep reading memory here: the bug
        raise MemoryError("out-of-bounds read: count says more numbers than the input holds")
    return name, [int.from_bytes(data[2 + n + 2 * i: 4 + n + 2 * i], "big") for i in range(count)]
seed = bytes([4]) + b"asha" + bytes([2]) + (500).to_bytes(2, "big") + (42).to_bytes(2, "big")
print("valid input parses to:", parse_record(seed))
rnd = random.Random(1); crashes = {}
for i in range(1, 5001):
    d = bytearray(seed)
    for _ in range(rnd.randint(1, 3)): d[rnd.randrange(len(d))] = rnd.randrange(256)       # flip a few bytes
    try: parse_record(bytes(d))
    except Exception as e:
        kind = type(e).__name__
        if kind not in crashes: crashes[kind] = (i, bytes(d).hex()); print(f"try {i:4}: new crash {kind:12} input {bytes(d).hex()}")
print(f"5000 tries, {len(crashes)} kinds of crash found. Each one is a bug report: minimise the input, find the cause, fix, add a test.")
EOF
python3 fuzz.py
```

Within ten tries the fuzzer found two distinct bugs in a parser that trusts lengths inside its input (the kind of bug that becomes an out-of-bounds read in C). Each crash becomes a work item: **minimise** the input, find the cause (here: never check lengths against the buffer), **fix**, add the input as a **regression test**. In CI, tools such as OSS-Fuzz, AFL++, libFuzzer or Python's Atheris run this loop continuously.

## 3. What defenders should do

1. **Patch faster.** Assume exploits appear within days of a fix; automate updates and track exposure ([supply chain](#secops-16)).
2. **Find your bugs first.** Run fuzzers, SAST and AI-assisted reviews on your own code in CI ([code scanning](#secops-8)); reward reports through a bug bounty.
3. **Harden by default.** Memory-safe languages for new code, sandboxes, least privilege, platform guardrails.
4. **Use AI for defence with care:** triage alerts and crashes, explain unfamiliar code, draft detections; keep a human deciding, verify outputs, and keep sensitive data inside approved tools.
5. **Stay legal and ethical.** Test only what you own or are authorised to test; follow disclosure rules; if you see personal data during authorised work, report it.

:::say How is AI changing application security, from both sides?
Models now find real vulnerabilities and write exploits, including in hardened code, and they speed up reverse engineering and patch-diffing. That shrinks the time between a fix being published and attacks. Defenders get the same tools: AI-assisted code review, fuzzing and triage in CI, faster analysis of incidents. My priorities would be automating patching, running our own AI-assisted and fuzz testing before attackers do, keeping humans in the loop on decisions, and hardening by default so the bugs that remain are harder to exploit.
:::

:::say How would you secure an AI agent that can read email and send payments?
Start with a threat model: it has the lethal trifecta and irreversible actions. I would give it its own identity and delegated, scoped tokens that can draft but not approve payments; plan its actions before it reads untrusted email and pass email content through a quarantined extractor; require two-person approval for large amounts and new bank accounts; restrict egress to the payment API; keep memory with provenance; log every tool call with alerts on unusual ones; and test with injection cases in CI.
:::

## Common misconceptions

- "AI will fix all bugs, so security will be solved." Attackers use the same tools and new code keeps coming; the race speeds up.
- "AI-found bugs are mostly noise." Recent systems find real, exploitable bugs; triage still matters.
- "Using AI for offence is always illegal." Authorised testing, research and bug bounties are legitimate; the rules on scope and disclosure still apply.

## Practice (answers below)

1. Change the seed in `fuzz.py` to 7 and run it. Do you find the same kinds of crash?
2. Fix `parse_record` so neither crash is possible, then re-run the fuzzer.
3. A vendor publishes a patch for a critical bug on Monday. Why might attacks start by Wednesday, and what does your team do?

:::recap
- AI now **finds real bugs**, writes exploits and speeds up **reverse engineering**, for both sides.
- The **patch window shrinks**; automate updates and find your own bugs first.
- Fuzzing loop: **mutate, crash, minimise, fix, regression test**; use AI for defence with humans deciding, legally and ethically.
:::

:::note Answers
1. Usually the same two kinds, found after a different number of tries; randomness changes the order, not the bugs. 2. Check `len(data) >= 1`, then `len(data) >= 2 + n`, then `len(data) >= 2 + n + 2 * count` before reading; return an error instead of raising. The fuzzer then reports no crashes. 3. Attackers diff the patched and unpatched versions, with AI help, to find the bug and build an exploit quickly. Know where the software runs (SBOMs), patch or mitigate within days, watch for exploitation signs.
:::

```quiz
? What did Google's Big Sleep demonstrate?
+ An AI agent can find real, exploitable vulnerabilities in widely used software
- AI cannot read code
- Fuzzing is obsolete
- SQLite is unsafe to use
! AI-driven vulnerability discovery is real.

? Why does AI shrink the time to patch?
+ Attackers can turn patch diffs into exploits faster
- Patches get larger
- AI slows down attackers
- Vendors stop publishing patches
! Speed up your patching.

? What should you do with each fuzzer crash?
+ Minimise it, fix the cause and add it as a regression test
- Ignore it if rare
- Delete the input
- Raise the timeout
! Each crash is a bug report.
```
