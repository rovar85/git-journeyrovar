---
track: aisec
title: "Shadow data: where AI systems leak what they know"
short: Shadow data
sub: AI systems copy data into places nobody lists: prompt logs, RAG context, vector stores, fine-tuning sets and the provider's side. See why embeddings are not anonymous, and how to keep each copy under control.
---

:::goals
- list where copies of data appear in an AI system
- explain why embeddings can be inverted back towards the original text
- apply access control, retention and encryption to each copy
- explain why logs and prompts can become legal and regulatory exposure
:::

## 1. The copies nobody listed

A RAG chatbot over company documents copies data several times: the **chunks** in a vector database, the **embeddings** of those chunks, the **retrieved context** sent to the model on every turn (and resent with the whole conversation), **prompt and response logs** at your gateway and often at the provider, **evaluation and fine-tuning sets**, and caches. Each is "shadow data": sensitive, real, and often outside your normal data inventory and controls. Logs can also be **ordered kept** by a court (in 2025 a court ordered an AI provider to preserve user logs in a copyright case), so data you meant to delete can become evidence.

## 2. Embeddings are not anonymous

It is tempting to think a vector of numbers is safe to share. Research and demonstrations (including at DEF CON 33) show that with access to the vectors and the embedding model, an attacker can train an **inversion model** that recovers close paraphrases of the original text, names included.

```run
mkdir -p ~/lab/aisec && cd ~/lab/aisec
cat > embed_leak.py <<'EOF'
# Shadow data in AI systems: embeddings are not anonymised. With access to the vectors and the embedding
# model, an attacker can recover much of the text. Here a toy embedding (word hashing) is "inverted" by
# testing candidate words; real attacks train an inversion model and get close paraphrases.
import hashlib, math
DIM = 256
def embed(text):
    v = [0.0] * DIM
    for w in text.lower().replace(",", "").replace(".", "").split():
        v[int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1
    n = math.sqrt(sum(x * x for x in v)); return [x / n for x in v]
stored = embed("Allison parent meeting moved to Friday, salary review for Ravi")   # what the vector DB keeps
vocab = "the a meeting parent teacher friday monday salary review ravi allison priya moved cancelled bonus " \
        "budget invoice project to for and of hiring layoffs".split()
recovered = [w for w in vocab if stored[int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] > 0]
print("vector stored:", [round(x, 2) for x in stored if x][:6], "... (looks like noise)")
print("words recovered from the vector alone:", recovered)
print("\nWhere else AI copies of your data hide:")
for place, fix in [("prompt and response logs", "retention limits; redact before logging; legal holds can force you to keep them"),
                   ("RAG context sent to the model", "only retrieve what this user may see; filter by tenant and permission"),
                   ("vector database", "treat vectors as sensitive as the text; encrypt at the application layer; per-tenant indexes"),
                   ("fine-tuning and eval datasets", "inventory them; same access rules as production data"),
                   ("provider side", "check retention and training settings in the contract")]:
    print(f"  {place:30} -> {fix}")
EOF
python3 embed_leak.py
```

The toy embedding is far simpler than a real one, but the lesson carries over: the vector **encodes the content**. Almost every word came back from numbers that "look like noise". Note `layoffs` too: a false hit from a hash collision. Real inversions are also approximate (they might get a first name slightly wrong), and still reveal plenty.

## 3. Controls for each copy

- **Inventory** every place AI-related data lands, with an owner and a retention period.
- **Access control before retrieval:** only retrieve what this user may see; per-tenant indexes or mandatory filters from identity ([LLM08](#aisec-3)).
- **Treat vectors like the text** they came from: same classification, same access rules, encrypted backups.
- **Encryption:** disk or transparent database encryption protects only a stolen disk, not a running, queried system. **Application-layer encryption** of fields and vectors (including approaches that keep vectors searchable) protects data from people with database access; fully homomorphic encryption is still too slow for most AI work.
- **Minimise and redact:** do not log full prompts by default; strip personal data before indexing when the use case allows; tokenise identifiers.
- **Provider settings:** know what your model provider retains and whether it trains on your data; choose the options and contracts that match your obligations.

## Common misconceptions

- "Embeddings are anonymised data." They can be inverted to recover much of the text.
- "Encryption at rest solves it." It protects disks, not a running database that answers queries.
- "We delete chats after 30 days." Check every copy: gateway logs, provider logs, caches, evaluation sets, and legal holds.

## Practice (answers below)

1. Add the words `bonus` and `budget` to the stored sentence in `embed_leak.py`. Are they recovered?
2. List the copies of a customer email in a support bot that uses RAG and logs prompts.
3. Why must a tenant filter be applied before retrieval rather than after the model answers?

:::recap
- AI systems create **shadow copies**: chunks, **embeddings**, retrieved context, **logs**, datasets, provider-side data.
- **Embeddings can be inverted**; protect them like the source text.
- Inventory, **filter before retrieval**, application-layer encryption, minimise and redact, set retention, check provider terms.
:::

:::note Answers
1. Yes: any vocabulary word whose bucket is non-zero is recovered, which now includes them. 2. The original in the ticket system, the chunk text in the vector DB, its embedding, the retrieved context in each prompt, the gateway log, the provider's log, any cache, and any evaluation set built from conversations. 3. Once another tenant's text is in the context, the model can repeat or summarise it; filtering afterwards is too late and unreliable.
:::

```quiz
? Why are embeddings sensitive?
+ They can be inverted to recover close versions of the original text
- They are very large
- They expire quickly
- They contain the model weights
! Vectors encode content.

? Disk encryption on the vector database protects against:
+ Someone stealing the disk
- A user querying data they should not see
- An admin reading the database
- Prompt injection
! Running systems serve decrypted data.

? Which is a shadow copy of data in a RAG app?
+ Retrieved context sent to the model in prompts
- The application's source code
- The CSS file
- The DNS record
! Context and logs hold real data.
```
