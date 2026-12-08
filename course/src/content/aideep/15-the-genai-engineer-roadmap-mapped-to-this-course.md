---
track: aideep
title: "Deep dive 15: the GenAI engineer roadmap, mapped to this course"
short: GenAI roadmap
sub: A ten-step roadmap (transformers to projects) checked against every lesson here. What is already covered, what was missing and is now added, and the order to study them in.
---

:::goals
- see the ten-topic GenAI engineer roadmap as one path
- know exactly which lessons in this course cover each topic, and which lessons were added for the gaps
:::

:::note How this page was made
A widely shared ten-topic GenAI engineer roadmap was compared with this course. Each topic was compared with the existing lessons. Where a lesson already covered the topic it is **linked, not repeated**. Where something was missing (embeddings and vector search, LangChain, LangGraph, managed platforms, RAG evaluation and guardrails, projects) new lessons were written, with code that was actually run.
:::

## The roadmap and where each topic lives

| # | Topic | Already covered by | Added |
| --- | --- | --- | --- |
| 1 | **Transformers**: self-attention, Q/K/V, multi-head attention, masking, context | [Deep dive 2](#aideep-2), [Lectures 1](#lectures-1) and [2](#lectures-2) | nothing needed |
| 2 | **Embeddings and vector search**: cosine, dot product, Euclidean, vector databases | a first vector search in [Deep dive 6](#aideep-6); cosine in [Lectures 2](#lectures-2) | [Deep dive 16](#aideep-16): metrics that disagree, ANN indexes (IVF, HNSW), filters, where vectors live |
| 3 | **Prompt engineering**: few-shot, structured outputs, optimisation, application patterns | [Deep dive 5](#aideep-5), [Lectures 3](#lectures-3), [Field guide 1](#aifield-1) and [7](#aifield-7) | structured output with validation in [Deep dive 17](#aideep-17) |
| 4 | **RAG**: chunking, embeddings, retrieval, hybrid search, reranking, grounding | [Deep dive 6](#aideep-6), [Lectures 7](#lectures-7), [Field guide 5](#aifield-5) | measuring RAG in [Deep dive 20](#aideep-20) |
| 5 | **LangChain**: models, prompts, tools, structured output, agents | nothing | [Deep dive 17](#aideep-17) |
| 6 | **LangGraph**: state, nodes, edges, memory, human-in-the-loop, multi-agent | patterns in [Deep dive 8](#aideep-8) and [13](#aideep-13) | [Deep dive 18](#aideep-18) |
| 7 | **Azure AI Foundry and AWS Bedrock**: models, RAG, agents, evaluation, tracing | the vendor guides in [Field guide 8](#aifield-8); cloud basics in [Cloud 2](#cloud-2) | [Deep dive 19](#aideep-19) |
| 8 | **Evaluation and security**: RAGAS, LLM-as-judge, faithfulness, relevance, prompt injection, PII, guardrails | judges in [Lectures 8](#lectures-8) and [Deep dive 9](#aideep-9); injection in [Deep dive 12](#aideep-12) | RAG metrics, PII redaction and a guard pipeline in [Deep dive 20](#aideep-20) |
| 9 | **MCP**: host, client, server, tools, resources, prompts, transports, auth | [Deep dive 10](#aideep-10), [Lectures 7](#lectures-7), [Field guide 8](#aifield-8) | nothing needed |
| 10 | **Projects** | [Deep dive 11](#aideep-11) and [14](#aideep-14) | [Deep dive 21](#aideep-21): three projects with tests |

Suggested order if you start from zero: 1, 2, 3, 4 (understand), then 8 (measure), then 5 and 6 (frameworks), then 9 and 7, then build the projects in 10. Do the **flashcards** for each lesson in the Study view as you go.

## The seven-project build ladder

A second roadmap that is widely shared puts the same skills in the order you would **build** them, one project per step. Here is where each step is taught and built in this course:

| # | Step and project | Where to build it |
| --- | --- | --- |
| 1 | **LLM APIs**: a basic chatbot | [Deep dive 26](#aideep-26): messages and roles, history, streaming, token budgets, cost, and a Streamlit UI |
| 2 | **Tool calling**: an assistant that searches the web and uses tools | [Deep dive 27](#aideep-27): search and fetch tools, the tool loop, checked citations, prompt-injection defences; tools from scratch in [Chapter 11](#ch11) |
| 3 | **RAG**: answer questions from PDFs | [Deep dive 28](#aideep-28): per-page extraction, tables, OCR for scans, page citations; retrieval in [Deep dive 6](#aideep-6) and [16](#aideep-16), measuring it in [20](#aideep-20) |
| 4 | **Memory**: an assistant that remembers conversations | history in [Deep dive 26](#aideep-26); state and memory in [Deep dive 7](#aideep-7); checkpointers in [18](#aideep-18); summarising in [22](#aideep-22); long-term memory in [Field guide 9](#aifield-9) |
| 5 | **Agentic workflows**: an automated research assistant | the five workflow patterns in [Deep dive 8](#aideep-8); graphs and human approval in [18](#aideep-18); the research loop in [27](#aideep-27) |
| 6 | **Evaluations**: measure agent reliability | [Chapter 9](#ch9), [Deep dive 9](#aideep-9) (capability versus reliability, pass^k), RAG evaluation in [20](#aideep-20) |
| 7 | **Multi-agent systems**: a team of research agents | supervisor and workers in [Deep dive 18](#aideep-18); crews in [Field guide 9](#aifield-9); the multi-agent project in [Deep dive 21](#aideep-21) |

Build them in this order: each project reuses the previous one (the chatbot loop becomes the tool loop, the tool loop gains retrieval and memory, and evaluation tells you whether the multi-agent version is actually better).

## How to study this roadmap

1. For each topic, read the lesson, **run its code**, then explain it in your own words without notes.
2. After each lesson, do its flashcards in the Study view and answer the practice questions before reading the answers.
3. Keep a one-page "what I can explain" sheet per topic (the study loop at the top of every lesson).
4. Finish with the three projects, and write the portfolio note for each.

:::recap
- The roadmap's ten topics are covered by **existing lessons for 1, 3, 4, 8 (partly) and 9**, and by **new lessons for 2, 5, 6, 7, 8 and 10**.
- Each lesson has code you can run and questions to check yourself; use the official documentation of each tool as your second source.
- Do the topics in order, measure with evaluation early, and end with projects.
:::

```quiz
? Which roadmap topic had no lesson in this course before this addition?
+ LangChain (and likewise LangGraph as a full lesson, managed platforms, and a project set)
- Transformers
- MCP
- Prompt engineering
! Transformers, prompting, RAG and MCP were already covered; the frameworks, platforms and projects were added.

? Why does the order suggest evaluation (topic 8) before the frameworks?
+ So you can measure whether each framework or change actually improves your system
- Because evaluation is easier
- Because frameworks are obsolete
- Because it is shorter
! Measurement first keeps you from building on guesses.
```
