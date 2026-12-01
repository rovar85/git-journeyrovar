---
track: aisec
title: "Round-up: the map, flashcards and drills for AI and agent security"
short: Round-up
sub: One end-to-end map, flashcards made from every lesson, the tips nobody tells you, the few pages worth reading, and what to drill in round 2.
roundup: true
---

:::goals
- hold the whole track on **one map** and place every topic on it
- run the **gather, refine, drill, round 2** loop on this track
- drill the track's **flashcards** and the long procedures until they are boring
- know **which one to three documentation pages** to open, instead of reading everything
:::

## 1. The loop, for this track

1. **Gather (fast pass).** Go through lessons 1 to 10 quickly: read the goals and the recap, run the commands, skim the rest. Use the **notes box** at the top of each lesson to dump what you learn and what confuses you.
2. **Refine.** Turn the notes into a map and cards (section 2 and section 3). Draw the map from memory first, then compare.
3. **Drill.** Work the flashcards (section 3), then the **Your turn** tasks and quizzes in each lesson.
4. **Round 2.** Run it again only on what is left (section 6): long scenarios, new tools, edge cases, odd details.

Open the whole toolkit any time from the **Study** button at the top: [Method](#study/method), [Drill](#study/drill), [Maps](#study/maps), [Notebook](#study/notebook).

## 2. The map: One agent, attacked through every door it has

Follow a single AI agent from the text it reads to the actions it takes, and put a control at every step: input, context, tools, identity, memory, other agents, output and the data it leaves behind.

1. **Why AI is different**: Instructions and data share one stream; agents act; three OWASP lists. Lessons: [1](#aisec-1).
2. **Text that steers**: Direct, indirect and hidden prompt injection; structure beats persuasion. Lessons: [2](#aisec-2).
3. **The LLM list**: Ten LLM risks; output handling, prompt leakage, tenant isolation, budgets. Lessons: [3](#aisec-3).
4. **Three legs**: Private data + untrusted content + a way out; cut a leg. Lessons: [4](#aisec-4).
5. **Agents acting**: Identity, delegation, memory provenance, cascades, approvals. Lessons: [5](#aisec-5).
6. **Tools and servers**: MCP Top 10: poisoning, rug pulls, token passthrough, shadow servers. Lessons: [6](#aisec-6).
7. **Contain**: Own identities, just-in-time access, egress allow-lists, sandboxes. Lessons: [7](#aisec-7).
8. **Review**: Threat model an agent and mitigate proactively, reactively, detectively. Lessons: [8](#aisec-8).
9. **Leftovers**: Shadow data, embedding inversion, retention and encryption. Lessons: [9](#aisec-9).
10. **Both sides**: AI finding bugs and exploits; fuzzing; patch faster. Lessons: [10](#aisec-10).

**Do this now:** [open the sketch pad for this track](#study/maps/aisec), draw the path from memory, then reveal the map and fix what you missed. Paper or an iPad canvas works just as well. The map is a scaffold for recall: every topic in this track should hang from one of these hops.

## 3. Flashcards for this track

@widget drill_aisec

Cards are generated from the track's quiz questions, recap sentences (with the key term hidden), command guides and "explain it" prompts. Rate each card honestly: cards you miss come back sooner. Add your own gaps as notes, and export to Anki from [Notebook](#study/notebook) if you prefer your own app.

## 4. Tips nobody tells you

- For every agent you build, make the trifecta table before writing code.
- Turn each attack in this track into a test that must fail in CI.
- Read tool descriptions of every MCP server you install, as the model will.
- Practise explaining prompt injection to a non-technical manager in one minute.
- Only test systems you own or are authorised to test.

## 5. Read only these pages

When documentation links to eight more resources, you usually need one to three pages. For this track, start here (links are given from memory of stable documentation addresses; if one has moved, search the site for the title):

- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)
- [OWASP GenAI Security Project (agentic)](https://genai.owasp.org/)
- [The lethal trifecta (Simon Willison)](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)
- [MCP security best practices](https://modelcontextprotocol.io/specification/draft/basic/security_best_practices)
- [CaMeL: defeating prompt injections by design](https://arxiv.org/abs/2503.18813)

## 6. Round 2: make these boring

- Threat-model an agent you use daily and rank five risks.
- Build the planner plus quarantined reader for an email assistant.
- Write an MCP client check that pins tool hashes.
- Design just-in-time access for a coding agent.
- Explain embedding inversion and its controls in two minutes.

:::try Your turn
1. Without opening the lessons, write the map for this track on one page. Then compare it with section 2 and mark the hops you forgot.
2. Drill this track's flashcards until nothing is "Again", then switch the mode to **Round 2: missed cards**.
3. Pick the longest procedure in the track and do it from a blank terminal against the clock. Repeat until it is dull.
:::

:::recap
- One **map** holds the whole track; every topic is a hop on it.
- The loop is **gather, refine, drill, round 2**: fast pass, compact map and cards, repetition, then only the hard parts again.
- **Flashcards** come from the lessons; the schedule brings back what you miss.
- Learn **one to three pages** of a new tool's documentation, and drill the **long procedures** until they are boring.
:::
