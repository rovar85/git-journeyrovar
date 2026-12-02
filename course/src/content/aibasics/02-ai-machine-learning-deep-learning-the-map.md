---
track: aibasics
title: "AI, machine learning, deep learning and GenAI: the map, the three ways machines learn, and AI across industries"
short: The AI map
sub: Sort out the words everyone mixes up, then see the difference for yourself - solve one problem with hand-written rules and again with machine learning, group customers without any labels, and let a program learn by trial and error. Finish with how real industries use each kind.
---

:::goals
- place AI, machine learning, deep learning and generative AI in one picture
- explain the difference between writing rules and learning from data, and see both run
- tell supervised, unsupervised and reinforcement learning apart with a working example of each
- describe the standard machine learning workflow from problem to monitoring
- match common problems in banking, retail, health, manufacturing and telecom to the right kind of AI
:::

## The map

The words are nested, like boxes inside boxes:

| Term | Means | Example |
|---|---|---|
| **Artificial intelligence (AI)** | any technique that makes a computer do something we would call intelligent | a chess engine, a route planner, a spam filter |
| **Machine learning (ML)** | AI that **learns rules from examples** instead of having them written by hand | a model that learns spam from 100,000 labelled emails |
| **Deep learning (DL)** | ML with **neural networks of many layers**, which learn their own features from raw data | recognising faces in photos, transcribing speech |
| **Generative AI** | deep learning models that **produce new content** | chat assistants, image generators |

So every GenAI model is a deep learning model, every deep learning model is machine learning, and all of it is AI. Most AI in companies today is still classic machine learning on tables of numbers: fraud scores, demand forecasts, churn predictions. GenAI is newer, not a replacement.

## Rules versus learning

Classic software: a person writes the rules, the computer applies them. Machine learning: a person provides **examples with answers**, and the computer finds the rules. Here is one problem solved both ways: deciding whether a support ticket for the MailArchive product is **urgent**.

```run
mkdir -p ~/lab/aimap && cd ~/lab/aimap
cat > tickets.py <<'EOF'
# 24 labelled tickets: (text, urgent?)
DATA = [
 ("production archive down for all users", 1), ("cannot log in, whole team blocked", 1),
 ("data loss after upgrade, emails missing", 1), ("search returns error for every query", 1),
 ("server crashed again this morning", 1), ("backup failed and disk is full", 1),
 ("outage in mumbai office, nobody can archive", 1), ("all exports failing since midnight", 1),
 ("security alert: unknown admin login", 1), ("indexing stopped, legal hold deadline today", 1),
 ("licence expired, service stopped", 1), ("database corrupted after power cut", 1),
 ("how do I change the report colour", 0), ("question about the invoice for march", 0),
 ("please add a dark mode", 0), ("typo on the settings page", 0),
 ("can you send the user guide", 0), ("feature request: export to csv", 0),
 ("slow search on very old mailboxes", 0), ("how to rename a folder", 0),
 ("training session next week?", 0), ("logo looks blurry on login page", 0),
 ("what is the retention default", 0), ("request a demo for a colleague", 0),
]
EOF
cat > rules.py <<'EOF'
from tickets import DATA
URGENT_WORDS = ["down", "crash", "outage", "data loss", "blocked", "failed"]   # written by a person
def rule(text): return int(any(w in text for w in URGENT_WORDS))
right = sum(rule(t) == y for t, y in DATA)
print(f"hand-written rules: {right}/{len(DATA)} correct")
print("missed:", [t for t, y in DATA if y == 1 and rule(t) == 0])
EOF
python3 rules.py
```

The rules are easy to read but miss tickets nobody thought of ("database corrupted", "licence expired"). Each new case needs another hand-written rule. Now let a model learn from the same examples:

```run
cd ~/lab/aimap
cat > learn.py <<'EOF'
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from tickets import DATA
texts, labels = [t for t, _ in DATA], [y for _, y in DATA]
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(C=10))
scores = cross_val_score(model, texts, labels, cv=4)        # always judged on tickets it did not train on
print(f"learned model, unseen tickets: {scores.mean():.0%} correct on average")
model.fit(texts, labels)
for t in ["email archive is down for the finance team", "how do I export a single mailbox", "disk full and backup failed again"]:
    p = model.predict_proba([t])[0][1]
    print(f"{p:5.0%} urgent  <- {t}")
words = model[0].get_feature_names_out(); w = model[1].coef_[0]
print("words it learned point to urgent:", ", ".join(words[i] for i in w.argsort()[-6:][::-1]))
EOF
python3 learn.py
```

Three differences matter. The model gives a **probability**, not just yes or no, so you can choose a threshold. It **found its own clues**, some of which no person wrote down, and some of which are accidents of a tiny dataset (look for little words like "in" or "after" in the list): with few examples, a model learns noise along with the signal. And it was judged with **cross-validation**: four times, it trained on three quarters of the tickets and was scored on the quarter it had never seen. Scoring a model on its own training data is the most common beginner mistake; it measures memory, not learning.

The honest trade-off: with only 24 examples, the learned model is not clearly better than good rules. Machine learning wins when there are thousands of examples, patterns too subtle to write down, or patterns that change over time.

## Three ways machines learn

| Kind | Learns from | Typical tasks |
|---|---|---|
| **Supervised** | examples **with** the right answer (labels) | classify tickets, predict prices, detect fraud, recognise objects |
| **Unsupervised** | examples **without** answers; finds structure | group customers, find anomalies, compress data |
| **Reinforcement** | **rewards** from trying actions | games, robots, ad bidding, and tuning LLMs to follow instructions |

The ticket model above was supervised. Here is unsupervised learning: group customers by behaviour when nobody has labelled them.

```run
cd ~/lab/aimap
cat > segments.py <<'EOF'
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
rng = np.random.default_rng(3)
# 300 customers: [orders per month, average order value in rupees]
occasional = np.column_stack([rng.normal(1, 0.5, 100), rng.normal(800, 200, 100)])
frequent   = np.column_stack([rng.normal(8, 2, 100), rng.normal(400, 100, 100)])
premium    = np.column_stack([rng.normal(3, 1, 100), rng.normal(5000, 900, 100)])
X = np.vstack([occasional, frequent, premium])
groups = KMeans(n_clusters=3, n_init=10, random_state=0).fit_predict(StandardScaler().fit_transform(X))
for g in range(3):
    m = X[groups == g]
    print(f"group {g}: {len(m):3d} customers, {m[:,0].mean():4.1f} orders a month, Rs {m[:,1].mean():6.0f} per order")
EOF
python3 segments.py
```

Nobody told the algorithm there were "occasional", "frequent" and "premium" customers; it found three groups because the data has that shape. Naming the groups and deciding what to do with them is still a human job.

And reinforcement learning in miniature: a program must choose between three discount offers and only learns from whether customers accept. It balances **exploring** (trying offers to learn about them) with **exploiting** (using the best one so far).

```run
cd ~/lab/aimap
cat > bandit.py <<'EOF'
import random
random.seed(5)
true_rate = {"5% off": 0.04, "free shipping": 0.09, "Rs 100 voucher": 0.06}   # unknown to the learner
tries = {k: 0 for k in true_rate}; wins = {k: 0 for k in true_rate}
for customer in range(5000):
    if random.random() < 0.1:                       # explore 10% of the time
        offer = random.choice(list(true_rate))
    else:                                           # otherwise use the best estimate so far
        offer = max(true_rate, key=lambda k: wins[k] / tries[k] if tries[k] else 1.0)
    tries[offer] += 1
    wins[offer] += random.random() < true_rate[offer]
for k in true_rate:
    print(f"{k:15s} shown {tries[k]:5d} times, estimated acceptance {wins[k]/max(tries[k],1):.3f}")
print("learned best offer:", max(true_rate, key=lambda k: wins[k] / max(tries[k], 1)))
EOF
python3 bandit.py
```

It found the best offer by itself and spent most of its customers on it. The same explore-and-reward idea, at enormous scale, is part of how chat models are tuned to give answers people prefer (reinforcement learning from human feedback).

## The machine learning workflow

Every ML project, small or large, goes through the same steps. Most of the effort is in the first and last ones, not in the algorithm.

1. **Frame the problem**: what decision will the prediction change, and how will we know it worked?
2. **Collect and label data**: enough examples, representative of reality, with correct answers.
3. **Prepare features**: clean, convert text and categories into numbers, split into train, validation and test.
4. **Train** several models, starting with the simplest.
5. **Evaluate** on data the model never saw, with a metric that matches the business goal.
6. **Deploy** behind an API or in a batch job.
7. **Monitor**: data changes over time (drift), so accuracy decays; retrain when it does.

Steps 6 and 7 are where DevOps skills come in, and they are covered in the MLOps and AI infrastructure lessons.

## AI across industries

| Industry | Supervised | Unsupervised | Deep learning / GenAI |
|---|---|---|---|
| Banking | fraud scores, credit risk | unusual transaction patterns | read cheques and forms, assistants for agents |
| Retail | demand forecasts, churn | customer segments, basket analysis | product search, descriptions, visual search |
| Healthcare | readmission risk | patient groups for trials | read X-rays and scans (with doctors), note drafting |
| Manufacturing | predict machine failure | detect unusual sensor readings | camera inspection of defects, maintenance assistants |
| Telecom | network fault prediction | anomaly detection in traffic | call summaries, troubleshooting assistants |
| Agriculture | yield prediction | field zones from satellite data | plant disease detection from phone photos |
| Logistics | delivery time estimates | route and depot clustering | reading labels and documents, video safety monitoring |

When someone says "we want to use AI", the first useful question is which column their problem belongs in. Very often it is the first one, and a well-built classic model beats a chat model on cost, speed and reliability.

<!-- deeper -->
## A worked solution and common mistakes

Task: show why scoring a model on its own training data is misleading, using the ticket model.

```run
cd ~/lab/aimap
cat > overfit.py <<'EOF'
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from tickets import DATA
X, y = [t for t, _ in DATA], [l for _, l in DATA]
tree = make_pipeline(TfidfVectorizer(), DecisionTreeClassifier(random_state=0))
tree.fit(X, y)
print(f"scored on its own training tickets: {tree.score(X, y):.0%}")
print(f"scored on unseen tickets (cross-validation): {cross_val_score(tree, X, y, cv=4).mean():.0%}")
EOF
python3 overfit.py
```

A deep decision tree memorises every training ticket and scores 100% on them, then does much worse on tickets it has not seen. That gap is called **overfitting**.

:::warn Common mistakes
- **Calling everything "AI" or everything "GenAI".** Name the kind; it decides the data, cost and risk.
- **Evaluating on training data.** Always hold out data the model has never seen.
- **Starting with the most complex model.** Begin with a simple baseline (rules, logistic regression) and only add complexity when it measurably helps.
- **Forgetting that unsupervised groups need human interpretation.** The algorithm finds clusters; people decide what they mean.
- **Treating deployment as the end.** Data drifts and models decay; monitoring is part of the job.
:::
<!-- /deeper -->

:::recap
- AI contains machine learning, which contains deep learning, which contains generative AI.
- Rules are written by people; machine learning finds the rules from labelled examples and must be tested on unseen data.
- Supervised learns from answers, unsupervised finds structure without answers, reinforcement learns from rewards.
- The workflow: frame, collect and label, prepare, train, evaluate, deploy, monitor.
- Most industry AI is still classic supervised learning; GenAI adds drafting, summarising and understanding unstructured data.
:::

:::try Your turn
Add 10 new tickets of your own to `tickets.py`, including tricky ones (urgent but polite, angry but not urgent). Rerun the rules and the learned model. Which one copes better with your tricky cases? Then change the bandit's exploration rate to 0 and to 0.5 and explain what happens to the number of times the best offer is shown.
:::

:::quiz
? Which statement is true?
- Every AI system is a neural network
+ Every generative AI model is a deep learning model
- Machine learning and rules-based software are the same
- Deep learning does not need data
! GenAI sits inside deep learning, which sits inside machine learning, which sits inside AI.
? You have 50,000 past loan applications with the outcome (repaid or not). Which kind of learning fits?
+ Supervised
- Unsupervised
- Reinforcement
- None: write rules
! You have labelled examples of the outcome you want to predict.
? Why must a model be scored on data it did not train on?
- Training data is always wrong
+ Otherwise you measure memorisation, not how it will do on new cases
- Unseen data is faster to score
- The law requires it
! The gap between training and unseen scores is overfitting.
? An online shop wants to discover natural groups of customers without labels. Which kind?
- Supervised
+ Unsupervised (clustering)
- Reinforcement
- Generative
! Clustering finds structure without answers.
:::
