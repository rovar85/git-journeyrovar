"""How-to-answer guidance for interview questions, by question type and level. Used by import_aibank.py and apply_answer_guides()."""
import re

TYPE = {
    "concept": "Define it in one plain sentence, explain how it works in two or three steps, give one concrete example from a real system, then name one limit or common confusion.",
    "design": "Restate the goal and constraints (users, scale, latency, budget), sketch the main parts and the data flow, then go deep on the riskiest part, and finish with trade-offs, how you would measure success and how it fails.",
    "debug": "Say what you would check first and why, narrow it down with evidence (logs, metrics, a small reproduction) instead of guessing, name the most likely cause, the fix, and how you would stop it happening again.",
    "tradeoff": "Pick a side in your first sentence, give the two strongest reasons, say when you would choose the other option, and how you would check the decision with data.",
    "code-reading": "Say what the code is meant to do, walk through it line by line out loud, point to the bug or the risky line, and state the fix and a test that would have caught it.",
    "estimate": "Write down the assumptions, do the arithmetic step by step with round numbers, give the answer with units, then sanity-check it against something you know.",
    "take-home": "Clarify the scope and what done means, explain your plan before the details, show the result and how you tested it, and list what you would improve with more time.",
    "incident": "Stabilise first (stop the harm, roll back), then gather evidence, find the root cause, fix it, and finish with what you changed so it cannot happen again; speak in timeline order.",
}
LEVEL = {
    "1": "Screening level: a clear, correct explanation and one example are enough.",
    "2": "Working level: show how it works in practice and how you have used or would use it.",
    "3": "Senior level: add trade-offs, failure modes and numbers.",
    "4": "Staff level: add impact across teams, cost, risk and how you would roll it out.",
}

def guide(kind, level):
    t = TYPE.get((kind or "").strip())
    if not t: return ""
    lv = LEVEL.get(str(level).strip(), "")
    return ":::note How to answer it\n" + t + (" " + lv if lv else "") + "\n:::\n"

META = re.compile(r"^\*Level (\d)(?: \([^)]*\))? · ([a-z -]+) · [^\n]*\*\s*$", re.M)

def apply_answer_guides(md):
    """Insert the guide before each folded answer and label the short answer as an example to say. Safe to run twice."""
    out, pos = [], 0
    for m in META.finditer(md):
        nxt = md.find("\n:::answer Show the answer", m.end())
        if nxt < 0: continue
        block = md[m.end():nxt]
        if ":::note How to answer it" in block: continue
        out.append(md[pos:nxt + 1]); out.append(guide(m.group(2), m.group(1))); pos = nxt + 1
    md = "".join(out) + md[pos:]
    return md.replace(":::say Short answer\n", ":::say Example answer: what to say\n")
