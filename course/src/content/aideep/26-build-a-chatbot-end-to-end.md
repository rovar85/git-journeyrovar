---
track: aideep
title: "Deep dive 26: Build a chatbot end to end: messages, history, streaming, token budgets and a web UI"
short: Chatbot end to end
sub: The first project on every GenAI roadmap, built properly. Send messages with roles and a system prompt, keep the conversation history, stream the reply, trim the history to a token budget, work out what each conversation costs, and put it behind a small web UI that you test without a browser.
---

:::goals
- explain the message format every chat API uses: a system prompt, then alternating user and assistant messages
- build a chat loop that keeps history, and see why the model "forgets" without it
- stream replies chunk by chunk and measure time to first token
- keep a conversation inside a token budget by trimming or summarising old turns
- estimate the cost of a conversation from token counts
- build a chat web UI with Streamlit and test it headlessly
:::

:::note How the code here runs
Every script runs offline against a small **scripted model** that behaves like a chat API (it reads the messages, streams a reply and reports token counts), so the outputs shown are real and repeatable, with no API key. Section 7 shows the two lines that change to use a real model. The web UI in section 6 uses the real Streamlit library and its built-in test harness; on your own machine, `streamlit run app.py` opens it in a browser.
:::

## 1. One request: roles and the system prompt

Every chat API takes the same shape of input: a list of **messages**, each with a **role** and some text.

| Role | Written by | Used for |
|---|---|---|
| `system` | you, the developer | who the assistant is, rules, tone, what it must never do |
| `user` | the person chatting | the questions |
| `assistant` | the model (earlier replies) | what it already said, so it can stay consistent |

The model sees the whole list every time and writes the next `assistant` message. It has **no memory between requests**: anything it should know about the conversation must be in the list you send.

```run
mkdir -p ~/lab/chat && cd ~/lab/chat
cat > fakemodel.py <<'EOF'
"""A scripted stand-in for a chat model API. It reads the messages like a real model would
(system prompt, history, last question), streams its reply in chunks and reports token usage."""
import re, time

def count_tokens(text):                       # rough rule of thumb: about 4 characters per token in English
    return max(1, len(text) // 4)

def _reply(system, messages):
    q = messages[-1]["content"].lower()
    history = " ".join(m["content"].lower() for m in messages[:-1])
    name = re.search(r"my name is (\w+)", history)
    formal = "formal" in system.lower()
    hello = "Good day." if formal else "Hi!"
    if "my name" in q and "what" in q:
        return f"{hello} Your name is {name.group(1).title()}." if name else f"{hello} I don't know your name yet; you haven't told me in this conversation."
    if "my name is" in q:
        return f"{hello} Nice to meet you, {re.search(r'my name is (\w+)', q).group(1).title()}. How can I help with MailArchive today?"
    if "retention" in q:
        return f"{hello} MailArchive keeps archived email for 7 years by default. An administrator can change this per mailbox under Policies > Retention."
    if "password" in q:
        return "I can't help with passwords here. Please use the self-service reset page or contact your IT administrator."
    return f"{hello} I can answer questions about Acme MailArchive: search, retention, exports and users."

def chat(system, messages, max_tokens=200, stream=False, delay=0.02):
    text = _reply(system, messages)
    usage = {"input_tokens": count_tokens(system) + sum(count_tokens(m["content"]) + 4 for m in messages),
             "output_tokens": count_tokens(text)}
    if not stream:
        return {"text": text, "usage": usage}
    def chunks():
        for word in re.findall(r"\S+\s*", text):
            time.sleep(delay)                 # a real API sends chunks as the model produces them
            yield word
    return {"chunks": chunks(), "usage": usage}
EOF
cat > one_request.py <<'EOF'
from fakemodel import chat
system = "You are the Acme MailArchive help assistant. Be brief. Never discuss passwords."
r = chat(system, [{"role": "user", "content": "How long is email kept (retention)?"}])
print("reply:", r["text"]); print("usage:", r["usage"])
r = chat("You are a formal assistant for Acme MailArchive.", [{"role": "user", "content": "How long is email kept (retention)?"}])
print("formal system prompt:", r["text"])
print("refusal from the rules:", chat(system, [{"role": "user", "content": "What is the admin password?"}])["text"])
EOF
python3 one_request.py
```

The system prompt changed the tone without changing the question, and a rule in it ("never discuss passwords") produced a refusal. Notice the `usage`: every request reports how many tokens went **in** (everything you sent, including the system prompt) and **out** (the reply). That is what you pay for.

## 2. A chat loop with history

A chatbot is a loop: read the user's message, append it to the history, send the **whole** history, append the reply, repeat. Leave the history out and the model cannot know what was said before:

```run
cd ~/lab/chat
cat > loop.py <<'EOF'
from fakemodel import chat
SYSTEM = "You are the Acme MailArchive help assistant. Be brief."
turns = ["Hello, my name is Asha.", "How long is email kept (retention)?", "What is my name?"]

print("--- without history (each request sent alone):")
for t in turns:
    print("user:", t); print("bot: ", chat(SYSTEM, [{"role": "user", "content": t}])["text"])

print("--- with history:")
history = []
for t in turns:
    history.append({"role": "user", "content": t})
    reply = chat(SYSTEM, history)["text"]
    history.append({"role": "assistant", "content": reply})
    print("user:", t); print("bot: ", reply)
print("messages sent with the last request:", len(history) - 1)
EOF
python3 loop.py
```

Same model, same questions: only the second version "remembers" the name, because the earlier turns travel with every request. That is all "conversation memory" is at this level; [Deep dive 7](#aideep-7) and [Deep dive 22](#aideep-22) cover longer-term memory.

## 3. Streaming the reply

A long answer can take several seconds to generate. Instead of waiting for all of it, chat APIs can **stream**: they send each piece as soon as the model produces it, and the UI prints it immediately. The total time is the same, but the person sees the answer start almost at once. The number that matters for how fast a chatbot **feels** is the **time to first token** (TTFT).

```run
cd ~/lab/chat
cat > stream.py <<'EOF'
import sys, time
from fakemodel import chat
msgs = [{"role": "user", "content": "How long is email kept (retention)?"}]
t0 = time.perf_counter()
r = chat("Be brief.", msgs, stream=True, delay=0.03)
first = None
for piece in r["chunks"]:
    if first is None: first = time.perf_counter() - t0
    sys.stdout.write(piece); sys.stdout.flush()
total = time.perf_counter() - t0
print(f"\ntime to first token: {first * 1000:.0f} ms   total: {total * 1000:.0f} ms   output: {r['usage']['output_tokens']} tokens")
EOF
python3 stream.py
```

Without streaming, the person would stare at nothing for the whole total; with it, they start reading after the first chunk. Streaming also lets you stop generation early if the person closes the chat, which saves the remaining output tokens.

## 4. Keeping the conversation inside a token budget

Every model has a **context window**: a maximum number of tokens per request (system prompt + history + room for the reply). History grows with every turn, so a long chat eventually overflows, and long before that it gets **slow and expensive**, because every request resends everything. Two standard fixes:

- **Trim**: keep the system prompt and only the most recent turns that fit the budget.
- **Summarise**: replace old turns with a short summary (one extra model call), keep recent turns verbatim.

```run
cd ~/lab/chat
cat > budget.py <<'EOF'
from fakemodel import count_tokens
SYSTEM = "You are the Acme MailArchive help assistant. Be brief."

def tokens(msgs): return count_tokens(SYSTEM) + sum(count_tokens(m["content"]) + 4 for m in msgs)

def trim(history, budget, keep_first=2):
    """Keep the first exchange (often holds the user's name and goal) and as many recent messages as fit."""
    head, tail = history[:keep_first], history[keep_first:]
    while tail and tokens(head + tail) > budget:
        tail = tail[2:]                      # drop the oldest user+assistant pair
    return head + tail

history = [{"role": "user", "content": "Hello, my name is Asha."}, {"role": "assistant", "content": "Nice to meet you, Asha."}]
for i in range(1, 41):
    history.append({"role": "user", "content": f"Question {i}: how do I export mailbox number {i} with all attachments and folders?"})
    history.append({"role": "assistant", "content": f"Answer {i}: open Exports, choose the mailbox, tick attachments and folders, then start the export job."})
BUDGET = 600
kept = trim(history, BUDGET)
print(f"full history: {len(history)} messages, {tokens(history)} tokens")
print(f"trimmed:      {len(kept)} messages, {tokens(kept)} tokens (budget {BUDGET})")
print("first kept:", kept[0]["content"], "| then from:", kept[2]["content"][:13])
EOF
python3 budget.py
```

Trimming kept the opening exchange (where the person said who they are) plus the newest turns, and dropped the middle. Choose what to keep deliberately: a fixed system prompt, the first exchange or a summary of it, and the latest turns.

## 5. What a conversation costs

APIs charge per million input tokens and per million output tokens, with input usually cheaper per token. Because the whole history is resent every turn, **input tokens grow with the square of the conversation length** unless you trim. Put the prices of the model you use into the script (they change; check the provider's pricing page).

```run
cd ~/lab/chat
cat > cost.py <<'EOF'
from fakemodel import count_tokens
PRICE_IN, PRICE_OUT = 3.00, 15.00            # example prices in dollars per million tokens; use your model's real prices
SYSTEM_TOKENS, USER_TOKENS, REPLY_TOKENS = 300, 40, 120
def conversation(turns, budget=None):
    tin = tout = 0; history = 0
    for _ in range(turns):
        history += USER_TOKENS
        sent = SYSTEM_TOKENS + (min(history, budget) if budget else history)
        tin += sent; tout += REPLY_TOKENS; history += REPLY_TOKENS
    return tin, tout, (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
for turns in (5, 20, 50):
    tin, tout, usd = conversation(turns)
    tin_b, _, usd_b = conversation(turns, budget=2000)
    print(f"{turns:2d} turns: {tin:7,} input + {tout:5,} output tokens = ${usd:.3f}   with a 2,000-token history budget: ${usd_b:.3f}")
print(f"10,000 conversations of 20 turns a day: about ${conversation(20, 2000)[2] * 10000 * 30:,.0f} a month with the budget")
EOF
python3 cost.py
```

The cost of a 50-turn chat is far more than ten times that of a 5-turn chat, because every turn resends the growing history. A history budget caps that growth. This is also why prompt caching (supported by several providers) matters for chatbots: the unchanged start of the prompt is billed at a reduced rate on repeat requests.

## 6. A web UI with Streamlit

**Streamlit** turns a Python script into a web page with a few calls: `st.chat_message` draws a chat bubble, `st.chat_input` draws the input box, and `st.session_state` keeps the history between interactions (each interaction reruns the script from the top). Its test harness, `AppTest`, runs the app without a browser, so the lab can check it really works.

```run
cd ~/lab/chat
cat > app.py <<'EOF'
import streamlit as st
from fakemodel import chat
SYSTEM = "You are the Acme MailArchive help assistant. Be brief. Never discuss passwords."
st.title("MailArchive help")
if "history" not in st.session_state:
    st.session_state.history = []
for m in st.session_state.history:                       # redraw the conversation on every rerun
    with st.chat_message(m["role"]):
        st.write(m["content"])
if prompt := st.chat_input("Ask about MailArchive"):
    st.session_state.history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        r = chat(SYSTEM, st.session_state.history, stream=True, delay=0)
        reply = st.write_stream(r["chunks"])            # shows the reply as it streams
    st.session_state.history.append({"role": "assistant", "content": reply})
EOF
cat > test_app.py <<'EOF'
from streamlit.testing.v1 import AppTest
at = AppTest.from_file("app.py").run()
for text in ["Hello, my name is Asha.", "How long is email kept (retention)?", "What is my name?"]:
    at.chat_input[0].set_value(text).run()
print("title:", at.title[0].value)
print("chat bubbles on the page:", len(at.chat_message))
for m in at.session_state.history:
    print(f"{m['role']:9s} {m['content']}")
assert "Asha" in at.session_state.history[-1]["content"], "the app should remember the name"
print("test passed: the app keeps history across turns")
EOF
python3 test_app.py 2>&1 | grep -v -i 'warning\|thread'
```

Three questions typed into the real app, six chat bubbles drawn, and the last answer uses the name from the first turn, so history survives between interactions. On your machine, `streamlit run app.py` serves the same app at `http://localhost:8501`.

## 7. Swap in a real model

Only the `chat` function changes. Keep the API key in an environment variable (never in code), and the model name in configuration.

Example (not run here: it needs an API key and network access):

```
# Anthropic Python SDK  (pip install anthropic; key in ANTHROPIC_API_KEY)
import os, anthropic
client = anthropic.Anthropic()
with client.messages.stream(model=os.environ["MODEL"], max_tokens=500,
                            system=SYSTEM, messages=history) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)

# OpenAI-compatible APIs (pip install openai; key in OPENAI_API_KEY; many providers and local servers use this shape)
from openai import OpenAI
client = OpenAI()
for chunk in client.chat.completions.create(model=os.environ["MODEL"], stream=True,
        messages=[{"role": "system", "content": SYSTEM}] + history):
    print(chunk.choices[0].delta.content or "", end="", flush=True)
```

Before real users touch it: a cost limit per conversation, a timeout and retry with backoff for rate limits (HTTP 429), logging without personal data, and the safety rails from [Deep dive 12](#aideep-12). To switch between providers without code changes, put a gateway in front ([Deep dive 25](#aideep-25)).

## Common misconceptions

- "The model remembers the conversation." It remembers nothing; your code resends the history every time.
- "Streaming makes the model faster." Total time is the same; the person just sees the answer begin sooner.
- "A bigger context window means I never need to trim." Every resent token costs money and time; budgets matter long before the window is full.
- "The system prompt is secret and binding." Users can try to override it ([Deep dive 12](#aideep-12)); enforce real rules in code too.

## Practice (answers below)

1. Your bot forgets the user's name after about 30 turns. Name two likely causes in the code.
2. A chat costs four times more at turn 40 than at turn 20. Why, and what is the fix?
3. Where should a rule like "never reveal internal ticket numbers" live: in the system prompt, in code, or both?

:::recap
- Chat APIs take a system prompt plus alternating user and assistant messages; the model is stateless, so the history is resent each time.
- Streaming shows the reply as it is generated; measure time to first token.
- Trim or summarise history to a token budget; keep the first exchange or a summary, and the latest turns.
- Cost = input tokens × input price + output tokens × output price; resent history makes long chats expensive.
- Streamlit (`chat_message`, `chat_input`, `session_state`) gives a chat UI in a page of Python, testable with `AppTest`.
:::

:::note Answers
1. The trimming code drops old turns, including the one where the name was given (keep the first exchange or a summary); or history is rebuilt from scratch somewhere, for example a new session on each page load. 2. Every turn resends the whole history, so input tokens grow with the square of the conversation length; set a history budget, summarise old turns, and use prompt caching for the unchanging prefix. 3. Both: the system prompt makes the model unlikely to do it, and a check in code on the reply (a pattern match before sending) makes sure it never reaches the user.
:::

```quiz
? Why does a chatbot without history forget the user's name?
+ The model is stateless; it only knows what is in the messages sent with each request
- The model's memory is full
- The system prompt is too long
- Streaming deletes earlier turns
! Conversation memory is the history your code resends.

? What does streaming improve?
- The total generation time
+ How soon the person sees the answer start (time to first token)
- The model's accuracy
- The cost per token
! The same tokens arrive, just as soon as they are produced.

? Why do long conversations get expensive quickly?
+ Each turn resends the whole growing history as input tokens
- Output tokens are free
- The system prompt changes every turn
- Streaming costs extra
! Without a budget, input tokens grow with the square of the number of turns.

? In Streamlit, what keeps the history between interactions?
- A global variable
+ st.session_state
- st.title
- The browser's cookies
! Each interaction reruns the script; session_state survives the reruns.
```
