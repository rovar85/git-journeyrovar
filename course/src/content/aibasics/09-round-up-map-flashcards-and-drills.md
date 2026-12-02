---
track: aibasics
title: "Round-up: the map, flashcards and drills for AI foundations: from one neuron to video AI and GPU data centres"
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

1. **Gather (fast pass).** Go through lessons 1 to 8 quickly: read the goals and the recap, run the commands, skim the rest. Use the **notes box** at the top of each lesson to dump what you learn and what confuses you.
2. **Refine.** Turn the notes into a map and cards (section 2 and section 3). Draw the map from memory first, then compare.
3. **Drill.** Work the flashcards (section 3), then the **Your turn** tasks and quizzes in each lesson.
4. **Round 2.** Run it again only on what is left (section 6): long scenarios, new tools, edge cases, odd details.

Open the whole toolkit any time from the **Study** button at the top: [Method](#study/method), [Drill](#study/drill), [Maps](#study/maps), [Notebook](#study/notebook).

## 2. The map: From one neuron to a GPU data centre

Each stop builds on the one before: what generative AI is, how learning works, training and shipping models, and the infrastructure under them.

1. **Generative AI**: Models that learn the patterns of data and sample new content; temperature trades safe for varied; prompt, retrieve, fine-tune or use a classic model. Lessons: [1](#aibasics-1).
2. **The AI map**: AI contains ML contains deep learning contains GenAI; supervised, unsupervised and reinforcement learning; always judge on unseen data. Lessons: [2](#aibasics-2).
3. **How learning works**: A neuron is a weighted sum and an activation; gradient descent and backpropagation; hidden layers solve what one neuron cannot. Lessons: [3](#aibasics-3).
4. **First models**: Baseline, train/validation/test, confusion matrix, label quality, augmentation, regression errors in real units. Lessons: [4](#aibasics-4).
5. **Edge AI**: Export to ONNX, verify against the original, quantise to INT8, benchmark one frame at a time against the frame budget; TensorRT on Jetson. Lessons: [5](#aibasics-5).
6. **Video AI**: Detection outputs, IoU and NMS, tracking IDs, counting line crossings, precision and recall, DeepStream pipelines. Lessons: [6](#aibasics-6).
7. **Accelerated data science**: Vectorised columnar code, Parquet, Polars; RAPIDS cuDF and cuML with zero code changes; profile first. Lessons: [7](#aibasics-7).
8. **AI data-centre operations**: GPU servers and networks, power and cooling, MIG and scheduling, DCGM metrics and alerts, failure handling. Lessons: [8](#aibasics-8).

**Do this now:** [open the sketch pad for this track](#study/maps/aibasics), draw the path from memory, then reveal the map and fix what you missed. Paper or an iPad canvas works just as well. The map is a scaffold for recall: every topic in this track should hang from one of these hops.

## 3. Flashcards for this track

@widget drill_aibasics

Cards are generated from the track's quiz questions, recap sentences (with the key term hidden), command guides and "explain it" prompts. Rate each card honestly: cards you miss come back sooner. Add your own gaps as notes, and export to Anki from [Notebook](#study/notebook) if you prefer your own app.

## 4. Tips nobody tells you

- Before choosing GenAI, ask which column the problem belongs to: a label or number (classic ML), your documents (RAG), a style (fine-tuning) or a multi-step task (an agent).
- Always beat a trivial baseline and report results on a test set you touched once.
- Most deployment bugs are preprocessing mismatches: same scaling, colour order and layout on the device as in training.
- Count tracks, not boxes; and test detectors on crowded, dark and blurry footage.
- Profile before buying GPUs: per-row Python and slow file formats are not fixed by hardware.
- In a GPU cluster, power, cooling and idle allocated GPUs are where the money goes; alert on all three.
- Retrieval-augmented generation (RAG) agents are covered in depth in the AI deep dives track (RAG and tools, vector search, RAG evaluation) and served at scale in AI infrastructure.

## 5. Read only these pages

When documentation links to eight more resources, you usually need one to three pages. For this track, start here (links are given from memory of stable documentation addresses; if one has moved, search the site for the title):

- [NVIDIA training and free self-paced courses](https://www.nvidia.com/en-us/training/)
- [scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
- [ONNX Runtime documentation](https://onnxruntime.ai/docs/)
- [Jetson AI Lab](https://www.jetson-ai-lab.com/)
- [DeepStream SDK documentation](https://docs.nvidia.com/metropolis/deepstream/dev-guide/)
- [RAPIDS documentation](https://docs.rapids.ai/)
- [DCGM exporter](https://github.com/NVIDIA/dcgm-exporter)

## 6. Round 2: make these boring

- Explain to a non-technical friend, without jargon, how a chat model writes a sentence, then check your explanation against lessons 1 and 3.
- Collect 200 photos of two objects with your phone, train a classifier, and report a confusion matrix on a held-out set.
- Export one of your models to ONNX, quantise it, and report size, accuracy and p99 latency before and after.
- Sketch a camera-counting pipeline for a shop entrance and estimate how many cameras one GPU can serve.
- Take a slow notebook you have, profile it, and remove one row-by-row operation.
- Size the racks, power and MIG layout for 40 small inference services and 2 large ones.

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
