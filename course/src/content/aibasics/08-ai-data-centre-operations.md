---
track: aibasics
title: "AI infrastructure and operations: GPU servers, racks, power and cooling, sharing GPUs, and monitoring them with DCGM"
short: AI data-centre operations
sub: What actually sits in an AI data centre and how it is run. Size the power and cooling for a rack of GPU servers, see how GPUs are shared with MIG and time-slicing and scheduled by Kubernetes or Slurm, then monitor a GPU server the way operators do, with DCGM metrics in Prometheus and alerts for heat, hardware errors and expensive idle GPUs.
---

:::goals
- describe a GPU server, a rack and the separate networks of an AI cluster
- calculate power and cooling for GPU racks, and explain why liquid cooling is spreading
- choose between whole GPUs, MIG, time-slicing and MPS for sharing, and how Kubernetes and Slurm schedule GPUs
- read the key DCGM metrics and alert on temperature, hardware errors and idle allocated GPUs
- name the common failure modes of GPU clusters and the routine operations that prevent them
:::

## What is in an AI data centre

The **AI infrastructure** track covers what happens inside one GPU (memory, the KV cache, serving). This lesson zooms out to the building.

**A GPU server** (for example NVIDIA's HGX or DGX designs) typically holds **8 GPUs** connected to each other by **NVLink** through NVSwitch chips, two CPUs, a large amount of system memory, local NVMe disks, and **one high-speed network card per GPU** so that each GPU can talk to GPUs in other servers without sharing a link.

**The networks** are kept separate, because they carry very different traffic:

| Network | Carries | Typical technology |
|---|---|---|
| **Compute fabric** (east-west) | GPU-to-GPU traffic between servers during training: gradients, activations | InfiniBand or RDMA over Ethernet (RoCE), 400 to 800 Gb/s per GPU, often "rail-optimised" |
| **Storage network** | datasets in, checkpoints out | Ethernet or InfiniBand to a parallel file system or object store |
| **Front-end / in-band** | logins, job submission, inference requests, Kubernetes traffic | ordinary data-centre Ethernet |
| **Out-of-band management** | power on/off, console, firmware, sensors through each server's BMC | a separate low-speed network |

**Software layers**, bottom up: firmware and the GPU **driver**; **CUDA** and libraries (cuDNN, NCCL for multi-GPU communication); containers with the NVIDIA Container Toolkit; a scheduler (**Kubernetes** or **Slurm**); and the AI frameworks and serving engines on top. A large part of operations is keeping these versions compatible across thousands of machines.

## Power and cooling: the real limit

A traditional data-centre rack draws 5 to 15 kW. One 8-GPU server draws around 10 kW on its own, and the newest rack-scale systems draw over 100 kW per rack. Power and cooling, not floor space, now decide how many GPUs a building can host.

```run
mkdir -p ~/lab/dcops && cd ~/lab/dcops
cat > power.py <<'EOF'
# Rack planning for an inference and fine-tuning cluster (illustrative figures; use vendor data sheets for real plans)
server_kw   = 10.2      # one 8-GPU server at full load
servers     = 32        # 256 GPUs
rack_limit  = 40        # kW the data hall can power and cool per rack (air-cooled racks are often 15-40)
pue         = 1.3       # power usage effectiveness: total facility power / IT power
price_kwh   = 8.0       # rupees per kWh
it_kw = server_kw * servers
per_rack = int(rack_limit // server_kw)
racks = -(-servers // per_rack)
facility_kw = it_kw * pue
print(f"IT load: {it_kw:.0f} kW for {servers * 8} GPUs")
print(f"servers per rack at a {rack_limit} kW limit: {per_rack}  ->  {racks} racks")
print(f"facility power with PUE {pue}: {facility_kw:.0f} kW (cooling and losses add {facility_kw - it_kw:.0f} kW)")
print(f"heat to remove: {it_kw * 3412 / 12000:.0f} tons of cooling ({it_kw:.0f} kW of heat)")
print(f"energy cost per month at full load: Rs {facility_kw * 24 * 30 * price_kwh / 1e5:.1f} lakh")
for limit in (15, 40, 80, 130):
    print(f"  rack limit {limit:3d} kW -> {max(1, int(limit // server_kw))} servers per rack, {-(-servers // max(1, int(limit // server_kw))):2d} racks")
EOF
python3 power.py
```

Every kilowatt of electricity becomes a kilowatt of heat. Air can only carry so much away from a rack, which is why dense GPU racks increasingly use **direct liquid cooling** (cold plates on the GPUs and CPUs) or rear-door heat exchangers. The **PUE** figure shows the overhead: at 1.3, every 10 kW of computing needs another 3 kW for cooling and power conversion.

## Sharing GPUs

A big GPU is often far more than one workload needs: a small model serving a few users might use 10% of an 80 GB GPU. Leaving the rest idle is expensive, so there are four ways to share:

| Method | How | Isolation | Good for |
|---|---|---|---|
| **Whole GPU** | one workload per GPU | complete | training, large models |
| **MIG** (Multi-Instance GPU, on A100, H100 and newer) | the GPU is split in hardware into up to 7 instances, each with its own memory and compute slice | strong: memory and faults are isolated | many small inference services, notebooks |
| **Time-slicing** | workloads take turns on the whole GPU | none: shared memory, one can starve another | development, bursty light jobs |
| **MPS** (Multi-Process Service) | several processes run kernels on the GPU at the same time | limited | many small cooperating processes |

MIG instances come in fixed profiles such as `1g.10gb` (one seventh of the compute, 10 GB) or `3g.40gb`. Planning is a packing problem:

```run
cd ~/lab/dcops
cat > mig_plan.py <<'EOF'
# Place inference services on 80 GB GPUs: whole GPUs versus MIG slices (simplified: slices are counted in sevenths)
PROFILES = {"1g.10gb": 1, "2g.20gb": 2, "3g.40gb": 3, "7g.80gb": 7}
services = {"ticket-classifier": "1g.10gb", "embedder": "1g.10gb", "reranker": "2g.20gb", "summariser-8b": "3g.40gb",
            "ocr": "1g.10gb", "search-api": "1g.10gb", "translation": "2g.20gb", "chat-70b": "7g.80gb",
            "pii-detector": "1g.10gb", "code-assist-14b": "3g.40gb"}
whole = len(services)                                    # one full GPU each
gpus = []                                                # first-fit decreasing into 7-slice GPUs
for name, prof in sorted(services.items(), key=lambda kv: -PROFILES[kv[1]]):
    need = PROFILES[prof]
    for g in gpus:
        if 7 - sum(PROFILES[p] for _, p in g) >= need: g.append((name, prof)); break
    else:
        gpus.append([(name, prof)])
print(f"whole GPU per service: {whole} GPUs")
print(f"with MIG slices:       {len(gpus)} GPUs")
for i, g in enumerate(gpus):
    used = sum(PROFILES[p] for _, p in g)
    print(f"  GPU {i}: {used}/7 used  " + ", ".join(f"{n} ({p})" for n, p in g))
EOF
python3 mig_plan.py
```

Same services, a fraction of the GPUs, and each service still gets dedicated, isolated memory. The catch: MIG layouts are configured per GPU in advance, so you plan them from the service mix, and changing them means draining the GPU.

## Scheduling GPUs: Kubernetes and Slurm

**Kubernetes** sees GPUs through the NVIDIA **device plugin**, usually installed with the **GPU Operator**, which also manages drivers, the container toolkit, MIG configuration and the DCGM exporter on every node. Pods request GPUs like CPU or memory, but only whole units (or MIG profiles):

Example (not run here: it needs a Kubernetes cluster with NVIDIA GPUs and the GPU Operator):

```
apiVersion: v1
kind: Pod
metadata:
  name: summariser
spec:
  containers:
    - name: model
      image: registry.example.com/summariser:1.4
      resources:
        limits:
          nvidia.com/gpu: 1               # a whole GPU
          # nvidia.com/mig-3g.40gb: 1     # or one MIG slice (with the "mixed" MIG strategy)
  nodeSelector:
    nvidia.com/gpu.product: NVIDIA-H100-80GB-HBM3
```

**Slurm** is the traditional scheduler of supercomputers and still common for large training: jobs ask for nodes and GPUs (`sbatch --nodes=4 --gpus-per-node=8 train.sh`), wait in a queue with priorities and fair-share, and get **all** their nodes at once. That "all or nothing" start (gang scheduling) matters for distributed training: a job that gets 31 of 32 nodes just sits idle. Kubernetes adds it with tools such as Kueue or Volcano.

## Monitoring GPUs with DCGM

`nvidia-smi` shows one machine at a time. At scale, operators run **DCGM** (Data Center GPU Manager) and its Prometheus exporter, `dcgm-exporter`, on every node. The metrics that matter most:

| Metric | Means | Watch for |
|---|---|---|
| `DCGM_FI_DEV_GPU_UTIL` | % of time a kernel was running | low on an allocated GPU = money wasted |
| `DCGM_FI_DEV_FB_USED` | GPU memory used (MiB) | near the limit: out-of-memory crashes ahead |
| `DCGM_FI_DEV_GPU_TEMP` | temperature (°C) | above about 85: thermal throttling, cooling problem |
| `DCGM_FI_DEV_POWER_USAGE` | power (W) | far below normal under load: throttling |
| `DCGM_FI_DEV_XID_ERRORS` | last XID error code | non-zero: driver or hardware fault, often needs a drain |
| `DCGM_FI_DEV_ECC_DBE_VOL_TOTAL` | uncorrectable memory errors | any increase: the GPU should leave service |

This lab has no GPU, so we run a small exporter that publishes **the same metric names and format** for a simulated 8-GPU server in which three things are wrong: one GPU running hot, one reporting a hardware error, and one allocated to a job but idle. Prometheus (the same native one as in the Monitoring track) scrapes it, and real alert rules find all three.

@setup promlab

```run
cd ~/lab/dcops
cat > fake_dcgm.py <<'EOF'
import http.server, random
random.seed(1)
def gpu(i):
    util, temp, power, xid, mem = random.uniform(85, 98), random.uniform(62, 74), random.uniform(560, 680), 0, random.uniform(60000, 76000)
    if i == 3: temp, power = 91.0, 410.0                  # hot and throttling
    if i == 5: xid = 79                                   # "GPU has fallen off the bus"
    if i == 6: util, power, mem = 0.0, 92.0, 1200.0       # allocated to a job but doing nothing
    return dict(DCGM_FI_DEV_GPU_UTIL=util, DCGM_FI_DEV_GPU_TEMP=temp, DCGM_FI_DEV_POWER_USAGE=power,
                DCGM_FI_DEV_XID_ERRORS=xid, DCGM_FI_DEV_FB_USED=mem)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        lines = []
        for i in range(8):
            for name, v in gpu(i).items():
                lines.append(f'{name}{{gpu="{i}",Hostname="gpu-node-07",modelName="NVIDIA H100 80GB HBM3",namespace="ml-team",pod="job-{1000 + i}"}} {v:.1f}')
        body = ("\n".join(lines) + "\n").encode()
        self.send_response(200); self.send_header("Content-Type", "text/plain"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 9400), H).serve_forever()
EOF
cat > gpu-rules.yml <<'EOF'
groups:
  - name: gpu-health
    rules:
      - alert: GPUTooHot
        expr: DCGM_FI_DEV_GPU_TEMP > 85
        labels: {severity: page}
      - alert: GPUXidError
        expr: DCGM_FI_DEV_XID_ERRORS > 0
        labels: {severity: page}
        annotations: {action: "cordon the node, drain jobs, run diagnostics (dcgmi diag)"}
      - alert: GPUAllocatedButIdle
        expr: DCGM_FI_DEV_GPU_UTIL < 5 and DCGM_FI_DEV_FB_USED > 0
        labels: {severity: ticket}
EOF
cat > prometheus.yml <<'EOF'
global: {scrape_interval: 1s, evaluation_interval: 1s}
rule_files: [/home/student/lab/dcops/gpu-rules.yml]
scrape_configs:
  - job_name: dcgm
    static_configs: [{targets: ["127.0.0.1:9400"]}]
EOF
python3 fake_dcgm.py > /dev/null 2>&1 &
promtool check rules gpu-rules.yml | tail -1
prom_start prometheus.yml
sleep 6
echo "--- average utilisation of the node:"; promq 'round(avg(DCGM_FI_DEV_GPU_UTIL))'
echo "--- hottest GPUs (degrees C):"; promq 'topk(2, max by (gpu) (DCGM_FI_DEV_GPU_TEMP))'
echo "--- power draw (W): the hot GPU against the node average"; promq 'max by (gpu) (DCGM_FI_DEV_POWER_USAGE{gpu="3"})'; promq 'round(avg(DCGM_FI_DEV_POWER_USAGE))'
echo "--- firing alerts:"
cat > show_alerts.py <<'EOF'
import sys, json
for a in sorted(json.load(sys.stdin)["data"]["alerts"], key=lambda a: a["labels"]["alertname"]):
    l = a["labels"]
    print(f"{l['alertname']:20s} gpu={l['gpu']} pod={l['pod']} state={a['state']}")
EOF
curl -s $PROM/api/v1/alerts | python3 show_alerts.py
echo "--- rupees wasted per day by idle allocated GPUs (at Rs 250 per GPU-hour):"
promq 'count(DCGM_FI_DEV_GPU_UTIL < 5) * 250 * 24'
```

One query each finds the overheating GPU, the hardware fault and the waste. Note that the hot GPU also draws far less power than its neighbours: that is **thermal throttling**, the GPU slowing itself down to survive, and a distributed training job runs at the speed of its slowest GPU.

## Failure modes and routine operations

| Problem | Symptom | Response |
|---|---|---|
| **XID errors** (driver-reported GPU faults; for example 79 "fallen off the bus", 48 double-bit ECC) | jobs crash or hang, XID in kernel logs and DCGM | cordon the node, drain, run `dcgmi diag`, reset or replace the GPU |
| **Uncorrectable ECC / row-remapping** | memory errors | retire the GPU; check remapped rows |
| **Thermal throttling** | lower clocks and power, slow steps | check airflow, fans, coolant, dust, neighbours |
| **Network or NCCL hangs** | a multi-node job stops making progress | link and switch checks, NCCL tests, restart from checkpoint |
| **Driver and CUDA mismatch** | containers fail to start or fall back to CPU | pin and test versions; roll upgrades node by node |
| **Idle allocated GPUs** | low utilisation, high cost | alert, reclaim, right-size with MIG |

The routine that keeps a cluster healthy: **health checks before scheduling** (a node that fails diagnostics never receives a job), **checkpoints** for long training (so a failure costs minutes, not days), **rolling upgrades** of drivers and firmware with a canary node first, and **capacity reports** that show utilisation per team, because GPU hours are the largest line in the budget.

<!-- deeper -->
## A worked solution and common mistakes

Task: a team needs inference capacity for 12 services. Seven need `1g.10gb`, three `2g.20gb`, two `3g.40gb`. How many 80 GB GPUs with MIG, and how much better is that than one GPU per service?

```run
cd ~/lab/dcops
cat > worked.py <<'EOF'
sizes = [1] * 7 + [2] * 3 + [3] * 2                      # in sevenths of a GPU
gpus = []
for need in sorted(sizes, reverse=True):
    for g in gpus:
        if sum(g) + need <= 7: g.append(need); break
    else: gpus.append([need])
print(f"one GPU per service: {len(sizes)} GPUs; with MIG: {len(gpus)} GPUs")
print("slices per GPU:", [f"{sum(g)}/7" for g in gpus])
print(f"saving: {1 - len(gpus) / len(sizes):.0%} of the GPUs")
EOF
python3 worked.py
```

:::warn Common mistakes
- **Planning GPUs by count only.** Power, cooling and network ports per rack usually run out first.
- **Treating GPU utilisation as "how busy".** `GPU_UTIL` counts time any kernel runs; a GPU can show 100% while using a fraction of its compute. Use profiling metrics (SM activity, tensor core activity) for efficiency.
- **Time-slicing production services together.** There is no memory isolation; one service can crash or starve the others. Use MIG for isolation.
- **Ignoring XID and ECC errors.** A flaky GPU wastes the time of every job scheduled on it; drain first, investigate second.
- **Upgrading drivers on all nodes at once.** Roll them out gradually with a canary and a tested container stack.
:::
<!-- /deeper -->

:::recap
- GPU servers hold about 8 NVLink-connected GPUs with a network card per GPU; clusters separate compute, storage, front-end and management networks.
- Power and cooling are the binding limits; every kW of power is a kW of heat, and dense racks need liquid cooling.
- Share GPUs with MIG for isolation, time-slicing or MPS for light work; Kubernetes (GPU Operator) and Slurm schedule them, with gang scheduling for training.
- dcgm-exporter metrics in Prometheus catch heat, XID and ECC errors, and idle allocated GPUs.
- Health checks, checkpoints, rolling upgrades and utilisation reports keep a GPU cluster reliable and affordable.
:::

:::try Your turn
Change `fake_dcgm.py` so that GPU 2 slowly uses more and more memory on each scrape, and write an alert that fires when its used memory is above 95% of 80 GB. Then extend `power.py` with a choice between air-cooled racks at 35 kW and liquid-cooled racks at 120 kW, and compare the number of racks for 512 GPUs.
:::

:::quiz
? Why does each GPU in a server often get its own network card?
+ So each GPU can exchange data with GPUs in other servers at full speed without sharing a link
- For redundancy only
- To connect to the internet
- Because GPUs cannot use NVLink
! The compute fabric carries the heavy GPU-to-GPU traffic of distributed training.
? What does MIG provide that time-slicing does not?
- More total compute
+ Hardware-isolated slices with their own memory and compute
- Support for older GPUs
- Faster training of one large model
! Time-slicing shares the whole GPU without memory isolation.
? A GPU shows a non-zero XID error. What is the usual first response?
- Ignore it unless it repeats
+ Cordon the node, drain its jobs and run diagnostics
- Increase the fan speed
- Restart the Prometheus server
! XID errors are driver or hardware faults; a flaky GPU harms every job placed on it.
? Why might one GPU draw much less power than its neighbours under the same load?
- It is more efficient
+ It is thermally throttling, running slower to protect itself
- It has more memory
- It uses MIG
! Throttled GPUs slow down every multi-GPU job they are part of.
:::
