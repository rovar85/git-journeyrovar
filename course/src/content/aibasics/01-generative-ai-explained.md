---
track: aibasics
title: "Generative AI explained: what it is, how it creates, and where it is used"
short: Generative AI explained
sub: Generative AI learns the patterns in huge amounts of examples and produces new examples that follow them. Build a tiny generative model yourself, watch temperature change what it writes, and learn where GenAI is genuinely useful, where it fails, and how to choose between prompting, retrieval and fine-tuning.
---

:::goals
- explain in one sentence what makes a model "generative" rather than "predictive"
- name the main kinds of generative models (text, image, audio, code, video) and how each one creates
- build a tiny generative model, sample from it, and see what temperature does
- list real uses by industry, and the limits that matter in production
- choose between prompting, retrieval (RAG), fine-tuning and a classic model for a given problem
:::

## Predictive versus generative

Most machine learning before 2020 was **predictive**: given an input, output a label or a number. Is this email spam? What will this house sell for? Will this customer cancel?

A **generative** model learns what the data itself looks like, well enough to produce **new** data that follows the same patterns: a sentence that reads like human writing, an image that looks like a photo, a melody, a piece of code. It does not copy a stored example; it samples from what it learned.

| | Predictive model | Generative model |
|---|---|---|
| Output | a label or number | new content: text, image, audio, code |
| Typical question | "which class is this?" | "what would plausibly come next?" |
| Example | fraud yes or no | write the reply to this customer |
| Judged by | accuracy against known answers | quality, usefulness, faithfulness (harder to measure) |

Large language models (LLMs) are the best-known generative models, but the idea is older and broader.

## How the main kinds create

| Kind | Creates | How, in one line | Examples of use |
|---|---|---|---|
| Language models | text and code | predict the next token, again and again, each time sampling one | chat assistants, summaries, code completion |
| Diffusion models | images, video, audio | start from noise and remove a little noise per step, guided by the prompt | product images, design drafts, video clips |
| Speech models | audio from text, text from audio | predict the next audio token, or the next word from audio | voice assistants, call transcription, dubbing |
| Multimodal models | text about images, images from text | encode several kinds of input into one shared space | describe a photo, answer questions about a chart |

All of them share one recipe: **learn the probability of what comes next (or what is missing) from huge amounts of examples, then sample from it.** The next section builds that recipe at the smallest possible scale.

## Build a tiny generative model

We train a model on 44 Indian city names, one character at a time. For every pair of characters it counts which character tends to come next. To generate, it starts at the beginning, samples a next character from those counts, and repeats until it samples "end". It is a language model with a memory of two characters. A modern LLM is the same idea with a memory of hundreds of thousands of tokens and billions of learned numbers instead of a count table.

```run
mkdir -p ~/lab/genai && cd ~/lab/genai
cat > tinygen.py <<'EOF'
import random, collections
names = """pune mumbai delhi chennai kolkata bengaluru hyderabad jaipur lucknow kanpur nagpur indore
bhopal patna vadodara ludhiana agra nashik ranchi meerut rajkot varanasi srinagar amritsar
allahabad jodhpur raipur kota guwahati chandigarh mysuru madurai nellore udaipur jamshedpur
dehradun shimla cuttack gwalior surat kochi thane solapur ajmer""".split()
counts = collections.defaultdict(collections.Counter)
for n in names:
    chars = "^^" + n + "$"                               # ^ = start, $ = end
    for i in range(2, len(chars)):
        counts[chars[i-2:i]][chars[i]] += 1             # what follows these two characters

def generate(temperature, rng):
    out = "^^"
    while len(out) < 16:
        options = counts[out[-2:]]
        weights = [n ** (1 / temperature) for n in options.values()]   # temperature reshapes the counts
        c = rng.choices(list(options), weights)[0]
        if c == "$": break
        out += c
    return out[2:]
EOF
cat > sample.py <<'EOF'
import random
from tinygen import names, counts, generate
print("after 'pu' the model has seen:", dict(counts["pu"]))
for t in (0.3, 1.0, 3.0):
    rng = random.Random(42)
    made = [generate(t, rng) for _ in range(300)]
    copied = sum(m in names for m in made)
    odd = sum(len(m) < 3 or len(m) > 12 for m in made)
    new_ok = [m for m in dict.fromkeys(made) if m not in names and 3 <= len(m) <= 12]
    print(f"temperature {t}: {copied:3d} copies of real cities, {odd:3d} too short or too long, "
          f"{len(new_ok):3d} different new names, e.g. {' '.join(new_ok[:5])}")
EOF
python3 sample.py
```

Read the three lines:

- The model has **learned statistics**, not stored a list: after `pu` it has seen `n` (pune), `r` (jaipur, kanpur...) and so on, with counts.
- At **low temperature** it keeps taking the most likely path, so it produces the **most copies** of cities it was trained on and the **fewest different** new names: safe, repetitive, less original.
- At **high temperature** the choices are flattened: the fewest copies and the most variety, including stranger results that sound less like real places.
- Across all settings it produces names that never appeared in the training data yet sound like Indian cities. That is generation.

LLM APIs expose exactly this setting. Low temperature suits extraction and code; higher suits brainstorming. Some of the invented names are also confidently wrong in a way that looks right: plausible, fluent, and not real cities. That is the small-scale version of **hallucination**, and it comes from the same place: the model produces what is likely, not what is true.

## Where generative AI is used

| Industry | Typical uses |
|---|---|
| Customer service | draft replies, summarise long tickets, answer from the help centre (with retrieval) |
| Software | code completion, test generation, explaining legacy code, agents that fix bugs |
| Healthcare | draft clinical notes from a conversation, summarise records (a clinician reviews everything) |
| Finance and legal | summarise contracts and filings, extract clauses, first drafts of reports |
| Retail and marketing | product descriptions, images, personalised offers, search that understands intent |
| Manufacturing | maintenance assistants over manuals, synthetic images to train defect detectors |
| Media | transcription, translation, dubbing, first drafts, storyboards |
| Education | tutors that explain at the learner's level, question generation, feedback on answers |

The pattern behind the successful uses: GenAI **drafts, summarises, extracts or searches**, and a person or a check stays responsible for the result.

## The limits that matter in practice

- **Hallucination.** Fluent and wrong. Ground answers in retrieved documents and check them.
- **Knowledge cut-off.** The model knows nothing after its training data. Retrieval adds current facts.
- **Cost and latency.** Every token costs compute; long prompts and big models are slow and expensive.
- **Data and privacy.** Prompts may contain personal or confidential data; know where it goes and what is logged.
- **Security.** Text from users, web pages or documents can contain instructions (prompt injection).
- **Evaluation is hard.** There is rarely one right answer, so you need test sets, judges and human review.

## Choosing the right approach

| Situation | Usually the right first step |
|---|---|
| A general task (rewrite, summarise, classify a few categories) | **prompting** a good model, with examples in the prompt |
| Answers must come from your documents, policies or data | **retrieval-augmented generation (RAG)** |
| A consistent style, format or narrow skill, with many examples | **fine-tuning** (often a small adapter such as LoRA) |
| A clear label or number, with plenty of labelled data | a **classic predictive model**: cheaper, faster, easier to test |
| Multi-step work that needs tools (search, code, APIs) | an **agent**: a model in a loop with tools and limits |

This course covers each of these in depth: [what a language model is](#ch1) and [prompting](#ch5), retrieval in [RAG and tools in depth](#aideep-6), [embeddings and vector search](#aideep-16) and [RAG evaluation and guardrails](#aideep-20), [agents](#ch7), and serving models on GPUs in [AI infrastructure](#aiinfra-1). The next lessons of this track build the foundations under all of them.

<!-- deeper -->
## A worked solution and common mistakes

Task: make the generator refuse to return any name that already exists in the training data, so it only ever "invents", and report how many tries that takes at temperature 1.0.

```run
cd ~/lab/genai
cat > novel.py <<'EOF'
import random
from tinygen import names, generate
rng, tries, made = random.Random(7), 0, []
while len(made) < 6:
    tries += 1
    n = generate(1.0, rng)
    if n not in names and 4 <= len(n) <= 10 and n not in made:
        made.append(n)
print("new names:", " ".join(made))
print("tries needed:", tries)
EOF
python3 novel.py
```

Filtering the output after generation is a real technique: production systems check generated text against rules, schemas or sources before anyone sees it.

:::warn Common mistakes
- **Treating fluent output as correct.** Fluency is what the model optimises; truth needs grounding and checks.
- **Using GenAI where a simple model or rule would do.** A fraud score or a routing rule is cheaper and easier to test.
- **Fine-tuning to add knowledge.** Fine-tuning teaches style and behaviour; for facts that change, use retrieval.
- **Sending confidential data to an external API without checking the terms and logging.**
- **No evaluation.** "It looked good in the demo" is not a test set.
:::
<!-- /deeper -->

:::recap
- Predictive models output labels or numbers; generative models produce new content that follows learned patterns.
- Text, image, audio and multimodal models all learn probabilities from examples and sample from them.
- Temperature trades safe and repetitive for varied and risky.
- GenAI works best for drafting, summarising, extracting and searching, with a person or a check responsible.
- Prompt first, add retrieval for your own facts, fine-tune for style, and use classic models for clear labels.
:::

:::try Your turn
Replace the city names with 40 names from another category (fruits, Bollywood films, programming languages) and generate at three temperatures. Then change the model to look at the **three** previous characters instead of two. Do the outputs get more realistic? Why do they also become less novel (more copies of the training names)?
:::

:::quiz
? What makes a model generative?
- It is very large
+ It produces new content that follows the patterns of its training data
- It runs on a GPU
- It is trained without labels
! Size and hardware do not define it; generating new samples does.
? Raising the temperature when sampling usually makes the output...
- more accurate
+ more varied and less predictable
- shorter
- cheaper
! Low temperature picks the likeliest option; high temperature flattens the choices.
? Your assistant must answer from the company's current policy documents. What is the usual first step?
- Fine-tune the model on the policies
+ Retrieval-augmented generation over the documents
- Raise the temperature
- Train a model from scratch
! Retrieval brings current facts into the prompt and can cite its sources.
? Why does a generative model hallucinate?
+ It produces what is statistically likely, which is not always what is true
- Its servers are overloaded
- The prompt was too short
- Temperature was set to zero
! Likelihood and truth are different things; grounding and checks close the gap.
:::
