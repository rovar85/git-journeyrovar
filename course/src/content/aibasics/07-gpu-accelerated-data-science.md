---
track: aibasics
title: "Accelerated data science: why vectorised code is fast, and how RAPIDS runs pandas and scikit-learn on a GPU with no code changes"
short: Accelerated data science
sub: Time the same analysis on 2 million rows written three ways, see why column-at-a-time code is many times faster than row-at-a-time code, then learn how cuDF and cuML move the same pandas and scikit-learn code onto a GPU, when that pays off, and when it does not.
---

:::goals
- explain why vectorised, columnar code beats Python loops, and measure by how much
- use parallel dataframe engines and read where the time goes
- describe RAPIDS: cuDF for dataframes, cuML for machine learning, and the zero-code-change accelerator modes
- judge when a GPU speeds up data work and when it will not (size, operations, memory, transfer cost)
- profile which operations ran on the GPU and which fell back to the CPU
:::

## The problem: data work is often slow for the wrong reason

Data scientists spend much of their day waiting: loading files, joining tables, grouping, aggregating, training. Often the cause is not the amount of data but **how the code touches it**. Python executes one instruction at a time, slowly; libraries such as pandas and NumPy instead run tight compiled loops over whole **columns**. GPU libraries take that one step further and run those column operations across thousands of cores at once.

We measure this on a realistic dataset: 2 million MailArchive storage events, each with a customer, a region, a size and a timestamp.

```run
mkdir -p ~/lab/fastdata && cd ~/lab/fastdata
cat > make_data.py <<'EOF'
import numpy as np, pandas as pd
rng = np.random.default_rng(0)
n = 2_000_000
df = pd.DataFrame({
    "customer": rng.integers(0, 50_000, n),
    "region": rng.choice(["pune", "mumbai", "delhi", "chennai", "kolkata"], n),
    "size_mb": rng.gamma(2.0, 3.0, n).round(2),
    "ts": pd.Timestamp("2026-11-01") + pd.to_timedelta(rng.integers(0, 30 * 86400, n), unit="s"),
})
customers = pd.DataFrame({"customer": np.arange(50_000), "plan": rng.choice(["basic", "pro", "enterprise"], 50_000, p=[0.6, 0.3, 0.1])})
df.to_parquet("events.parquet"); customers.to_parquet("customers.parquet")
print(f"{len(df):,} events, {len(customers):,} customers, {df.memory_usage(deep=True).sum() / 1e6:.0f} MB in memory")
EOF
python3 make_data.py
ls -l *.parquet | awk '{printf "%s %.1f MB\n", $9, $5/1e6}'
```

Parquet is a **columnar** file format: each column is stored together and compressed, so reading only some columns is fast. Almost every modern data stack (Spark, pandas, Polars, cuDF, DuckDB, data warehouses) reads it.

## Three ways to answer one question

The question: **total storage per plan and region, for events larger than 5 MB.** It needs a filter, a join and a group-by: the shape of most real analysis.

```run
cd ~/lab/fastdata
cat > compare.py <<'EOF'
import time, pandas as pd, polars as pl
ev = pd.read_parquet("events.parquet"); cu = pd.read_parquet("customers.parquet")
plan_of = dict(zip(cu.customer, cu.plan))

t = time.perf_counter()                                   # 1. row by row in Python
totals = {}
for customer, region, size in zip(ev.customer.values[:200_000], ev.region.values[:200_000], ev.size_mb.values[:200_000]):
    if size > 5:
        key = (plan_of[customer], region); totals[key] = totals.get(key, 0.0) + size
loop_s = (time.perf_counter() - t) * 10                    # measured on 10% of the rows, scaled up
print(f"python loop      ~{loop_s:6.2f} s  (estimated from 200,000 rows)")

t = time.perf_counter()                                   # 2. vectorised pandas (one core)
res_pd = (ev[ev.size_mb > 5].merge(cu, on="customer").groupby(["plan", "region"]).size_mb.sum())
pd_s = time.perf_counter() - t
print(f"pandas           {pd_s:7.2f} s")

t = time.perf_counter()                                   # 3. Polars: columnar, multi-threaded
res_pl = (pl.scan_parquet("events.parquet").filter(pl.col("size_mb") > 5)
          .join(pl.scan_parquet("customers.parquet"), on="customer")
          .group_by(["plan", "region"]).agg(pl.col("size_mb").sum()).collect())
pl_s = time.perf_counter() - t
print(f"polars (4 cores) {pl_s:7.2f} s  (including reading the files)")
print(f"pandas is ~{loop_s / pd_s:.0f}x faster than the loop; same answer: {'yes' if abs(res_pd.sum() - res_pl['size_mb'].sum()) < 1 else 'NO'}")
print(res_pd.unstack().round(0).astype(int).to_string())
EOF
python3 compare.py
```

The loop is slow because Python handles each row as separate objects, one after another. Pandas runs the same logic as a handful of compiled operations over whole columns. Polars goes further: it plans the whole query first (reading only the needed columns, filtering early) and spreads the work over all cores. The lesson is the same at every level: **express the work as operations on whole columns, and let the engine run them.**

## Where the time goes

Before speeding anything up, measure which step is slow. Often it is not the step you expect.

```run
cd ~/lab/fastdata
cat > profile.py <<'EOF'
import time, pandas as pd
t0 = time.perf_counter(); ev = pd.read_parquet("events.parquet"); cu = pd.read_parquet("customers.parquet"); t1 = time.perf_counter()
big = ev[ev.size_mb > 5];                    t2 = time.perf_counter()
joined = big.merge(cu, on="customer");       t3 = time.perf_counter()
out = joined.groupby(["plan", "region"]).size_mb.sum(); t4 = time.perf_counter()
daily = ev.set_index("ts").resample("1D").size_mb.sum(); t5 = time.perf_counter()
slow = ev.region.head(200_000).apply(lambda r: r.upper()); t6 = time.perf_counter()
for name, a, b in [("read parquet", t0, t1), ("filter", t1, t2), ("join", t2, t3), ("group by", t3, t4), ("daily resample", t4, t5), ("apply() on 10% of rows", t5, t6)]:
    print(f"{name:24s} {(b - a) * 1000:8.1f} ms")
EOF
python3 profile.py
```

The slowest step is not the one most people would guess: the daily resample, because the events are not stored in time order, so pandas first has to **sort** 2 million timestamps. Sorting, joins and group-bys are the heavy operations in real workloads, and they are exactly what a GPU accelerates best (and what storing data already sorted avoids). The last line is the other warning: `apply()` with a Python function on just a tenth of the rows costs about as much as filtering all of them. No engine, CPU or GPU, can speed up arbitrary Python called once per row; rewrite it as a column operation (`ev.region.str.upper()`).

## RAPIDS: the same code on a GPU

**RAPIDS** is NVIDIA's open-source set of GPU libraries with the same APIs data scientists already use:

| RAPIDS library | Mirrors | Accelerates |
|---|---|---|
| **cuDF** | pandas (and a Polars GPU engine) | reading files, filters, joins, group-bys, string and time operations |
| **cuML** | scikit-learn | k-means, random forests, logistic regression, UMAP, nearest neighbours... |
| **cuGraph** | NetworkX | PageRank, shortest paths, community detection |

The newest part is the **zero-code-change** mode: you run your **existing** pandas or scikit-learn script, unmodified, and RAPIDS intercepts the calls. Operations it supports run on the GPU; anything it does not support falls back to normal pandas on the CPU automatically, so the script still works.

Example (not run here: these need an NVIDIA GPU and the RAPIDS packages):

```
# run an unchanged pandas script on the GPU
python -m cudf.pandas compare.py

# in Jupyter, before importing pandas
%load_ext cudf.pandas
import pandas as pd

# see which operations ran on the GPU and which fell back to the CPU
python -m cudf.pandas --profile compare.py

# unchanged scikit-learn code, accelerated by cuML
python -m cuml.accel train_model.py

# Polars: ask for the GPU engine explicitly
result = query.collect(engine="gpu")
```

On a data-centre GPU, joins and group-bys like ours commonly run tens of times faster than pandas on one CPU core; NVIDIA publishes benchmarks with speed-ups from about 10x to over 100x depending on the operation and data size. Treat any such figure as something to verify on **your** data and **your** queries.

## When a GPU helps, and when it does not

| Helps a lot | Helps little or hurts |
|---|---|
| millions of rows or more | a few thousand rows: launching GPU work and copying data cost more than they save |
| joins, group-bys, sorts, string operations on whole columns | row-by-row `apply` with Python functions |
| repeated work on data already on the GPU | many small copies back and forth between CPU and GPU memory |
| data that fits in GPU memory (or uses spilling / multi-GPU Dask) | data much bigger than GPU memory without a plan for it |
| training classic ML models on large tables | tiny models where data loading dominates |

The most important habit is the same on CPU and GPU: **measure**. Profile the slow notebook first. If the time is in reading CSV files, switching to Parquet may beat any GPU. If it is in joins and group-bys on large tables, a GPU dataframe is likely to give a large, cheap speed-up without rewriting the analysis.

<!-- deeper -->
## A worked solution and common mistakes

Task: a monthly bill is computed with `apply(axis=1)`, which calls a Python function once per row with the whole row. Replace it with column operations and confirm both give the same result.

```run
cd ~/lab/fastdata
cat > vectorise.py <<'EOF'
import time, numpy as np, pandas as pd
ev = pd.read_parquet("events.parquet").head(200_000).merge(pd.read_parquet("customers.parquet"), on="customer")
PRICE = {"basic": 0.10, "pro": 0.08, "enterprise": 0.05}            # rupees per MB
def bill(row):                                                      # the slow, row-at-a-time version
    rate = PRICE[row["plan"]]
    return row["size_mb"] * rate * (0.5 if row["region"] == "kolkata" else 1.0)
t = time.perf_counter(); slow = ev.apply(bill, axis=1); a = time.perf_counter() - t
t = time.perf_counter()
fast = ev.size_mb * ev.plan.map(PRICE) * np.where(ev.region == "kolkata", 0.5, 1.0)
b = time.perf_counter() - t
print(f"apply(axis=1): {a*1000:8.1f} ms   column operations: {b*1000:6.1f} ms   ({a / b:.0f}x faster)")
print("identical results:", bool(np.allclose(slow, fast)))
print(f"total bill: Rs {fast.sum():,.0f}")
EOF
python3 vectorise.py
```

Row-wise `apply` builds a Python object for every row; the column version does three whole-column multiplications. It is also the version cuDF can run on a GPU.

:::warn Common mistakes
- **Buying GPUs before profiling.** The slow step may be CSV parsing or a Python loop that no GPU will fix.
- **Benchmarking on tiny samples.** GPU overheads dominate below hundreds of thousands of rows; test at real size.
- **`apply` and `iterrows` everywhere.** Rewrite as column operations first; they help on CPU and GPU alike.
- **Ignoring fallbacks.** In zero-code-change mode, unsupported operations quietly run on the CPU; use `--profile` to find them.
- **Running out of GPU memory.** Check the data size against GPU memory; use Parquet, fewer columns, or Dask for larger data.
:::
<!-- /deeper -->

:::recap
- Row-by-row Python is slow; whole-column (vectorised) operations run as compiled loops and are many times faster, and multi-core engines add more.
- Columnar formats (Parquet) and query engines (Polars) add parallelism and smarter plans.
- RAPIDS mirrors pandas (cuDF), scikit-learn (cuML) and NetworkX (cuGraph) on the GPU; `python -m cudf.pandas` and `python -m cuml.accel` need no code changes and fall back to CPU when needed.
- GPUs pay off for large data and join, group-by and sort-heavy work; not for tiny data or per-row Python.
- Profile first, on real data sizes.
:::

:::try Your turn
Add a fourth version of the question to `compare.py` using DuckDB SQL (`pip install duckdb`, then `duckdb.sql("SELECT ... FROM 'events.parquet' ...")`) and compare its time. Then grow the dataset to 10 million rows and see which methods slow down in proportion and which do not.
:::

:::quiz
? Why is pandas so much faster than a Python loop over the same rows?
+ It runs compiled loops over whole columns instead of handling each row as separate Python objects
- It uses the GPU automatically
- It skips rows
- It caches the answer
! Vectorised, columnar execution is the core idea behind pandas, Polars and cuDF.
? What does `python -m cudf.pandas script.py` do?
+ Runs the unchanged pandas script with supported operations on the GPU and the rest on the CPU
- Converts the script to CUDA C
- Only works for new code written for cuDF
- Trains a model
! Zero code change, with automatic fallback.
? In which case is a GPU least likely to help?
- A join of two 50-million-row tables
- A group-by over 20 million rows
+ A row-by-row apply with a Python function on 5,000 rows
- Training k-means on 10 million points
! Small data and per-row Python are dominated by overheads.
? A notebook is slow. What should you do first?
- Buy a GPU
+ Profile which step takes the time
- Switch to Spark
- Remove the slow step
! It may be CSV parsing or a Python loop, which a GPU does not fix.
:::
