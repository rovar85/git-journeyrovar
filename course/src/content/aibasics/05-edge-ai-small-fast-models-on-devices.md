---
track: aibasics
title: "Edge AI: making models small and fast enough for devices like the Jetson"
short: Edge AI
sub: Take a trained model off the laptop and onto a small device. Export it to ONNX, check it gives the same answers, quantise it to 8-bit integers, and measure size, latency and accuracy against a camera's frame budget. Then see how the same steps look on an NVIDIA Jetson with TensorRT.
---

:::goals
- explain why some AI must run on the device (latency, bandwidth, privacy, offline) and what limits it (memory, power, heat)
- export a model to ONNX and verify it gives the same predictions as the original
- quantise a model to INT8 and measure the change in size, speed and accuracy
- measure latency the right way (per image, percentiles) and compare it with a frame budget
- describe the Jetson deployment path: JetPack, TensorRT, FP16 and INT8 engines, power modes
:::

## Why run AI at the edge

"The edge" means the device where the data is produced: a camera on a factory line, a drone, a robot, a phone, a car, a medical device. Running the model there instead of in a data centre is worth the effort when:

| Reason | Example |
|---|---|
| **Latency** | a robot arm must react in milliseconds; a round trip to the cloud takes 50 to 300 ms |
| **Bandwidth** | 20 cameras at 1080p would need hundreds of megabits a second to stream to the cloud |
| **Privacy** | video of patients or employees never leaves the building; only counts or alerts do |
| **Offline** | a tractor in a field or a ship at sea has no reliable connection |
| **Cost** | sending and processing every frame in the cloud is expensive at scale |

The price is a tight budget: a Jetson Orin Nano has 8 GB of memory **shared** between the CPU and GPU, runs on 7 to 15 watts, and must stay cool in a box. So edge work is mostly about making a model **smaller and faster without losing much accuracy**, and measuring that honestly.

## The deployment path

```
train (any framework)  ->  export to ONNX  ->  optimise for the target  ->  run with the target's runtime
  scikit-learn, PyTorch        one portable file      quantise, fuse, compile        ONNX Runtime, TensorRT
```

**ONNX** (Open Neural Network Exchange) is a standard file format for models. Export once, and many runtimes can run it: ONNX Runtime on CPUs and GPUs, TensorRT on NVIDIA GPUs including the Jetson, OpenVINO on Intel, Core ML on Apple. That decouples how you train from where you run.

## Train and export to ONNX

We reuse the digit reader from the previous lesson, trained a little bigger, and export it.

```run
mkdir -p ~/lab/edge && cd ~/lab/edge
cat > export.py <<'EOF'
import numpy as np, onnx
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
d = load_digits()
X, y = (d.data / 16.0).astype(np.float32), d.target
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
model = MLPClassifier(hidden_layer_sizes=(256, 128), max_iter=600, random_state=0).fit(X_tr, y_tr)
print(f"scikit-learn model accuracy: {model.score(X_te, y_te):.2%}")
onx = convert_sklearn(model, initial_types=[("pixels", FloatTensorType([None, 64]))],
                      options={id(model): {"zipmap": False}}, target_opset=17)
onnx.save(onx, "digits.onnx")
np.save("X_te.npy", X_te); np.save("y_te.npy", y_te)
print("graph inputs :", [(i.name, [d.dim_value or "batch" for d in i.type.tensor_type.shape.dim]) for i in onx.graph.input])
print("graph outputs:", [o.name for o in onx.graph.output])
print("operators    :", sorted({n.op_type for n in onx.graph.node}))
EOF
python3 export.py
ls -l digits.onnx | awk '{print "digits.onnx:", $5, "bytes"}'
```

The ONNX file is a graph of standard operators (`MatMul`, `Add`, `Relu`, `Softmax`...) with the learned weights inside. Any ONNX runtime can execute it without scikit-learn installed.

## Verify before you optimise

An exported model must give the **same answers** as the original. Check it on real data before doing anything else; a silent mismatch (wrong input scaling, wrong channel order) is the most common edge AI bug.

```run
cd ~/lab/edge
cat > verify.py <<'EOF'
import numpy as np, onnxruntime as ort
X_te, y_te = np.load("X_te.npy"), np.load("y_te.npy")
sess = ort.InferenceSession("digits.onnx", providers=["CPUExecutionProvider"])
labels, probs = sess.run(None, {"pixels": X_te})
print(f"ONNX Runtime accuracy: {(labels == y_te).mean():.2%}")
print("providers available on this machine:", ort.get_available_providers())
inverted = sess.run(None, {"pixels": 1.0 - X_te})[0]                                   # camera gives light digits on dark
swapped = sess.run(None, {"pixels": X_te.reshape(-1, 8, 8).transpose(0, 2, 1).reshape(-1, 64)})[0]   # rows and columns swapped
print(f"same model, brightness inverted: {(inverted == y_te).mean():.2%}")
print(f"same model, image axes swapped:  {(swapped == y_te).mean():.2%}")
EOF
python3 verify.py
```

Identical accuracy, as it should be. The last two lines show why preprocessing must be copied exactly to the device: the model is unchanged, but a camera that delivers light-on-dark images, or code that reads the image rows and columns the other way round, destroys its accuracy. On real devices the usual culprits are RGB versus BGR colour order, 0 to 255 versus 0 to 1 pixel ranges, height-width versus width-height layouts, and a different resize method.

On a machine with an NVIDIA GPU the list would also include `CUDAExecutionProvider` and `TensorrtExecutionProvider`; the same code then runs on the GPU.

## Quantise: 32-bit floats to 8-bit integers

Every weight is stored as a 32-bit float. **Quantisation** stores them as 8-bit integers plus a scale factor: four times smaller, and integer arithmetic is faster on most edge hardware. The cost is a little precision, which must be measured, not assumed.

```run
cd ~/lab/edge
cat > quantise.py <<'EOF'
import logging, os, time, numpy as np, onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType
logging.getLogger().setLevel(logging.ERROR)                         # hide an advisory message about pre-processing
quantize_dynamic("digits.onnx", "digits_int8.onnx", weight_type=QuantType.QInt8)
X_te, y_te = np.load("X_te.npy"), np.load("y_te.npy")
def measure(path):
    so = ort.SessionOptions(); so.intra_op_num_threads = 1          # one core, like a small device
    sess = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    acc = (sess.run(None, {"pixels": X_te})[0] == y_te).mean()
    times = []
    for i in range(400):                                            # one image at a time, as a camera delivers them
        x = X_te[i % len(X_te)][None, :]
        t = time.perf_counter(); sess.run(None, {"pixels": x}); times.append((time.perf_counter() - t) * 1000)
    times = np.array(times[50:])                                    # drop the warm-up runs
    return os.path.getsize(path), acc, np.percentile(times, 50), np.percentile(times, 99)
for name in ("digits.onnx", "digits_int8.onnx"):
    size, acc, p50, p99 = measure(name)
    print(f"{name:18s} size {size/1024:6.1f} KB  accuracy {acc:.2%}  latency p50 {p50:.3f} ms  p99 {p99:.3f} ms")
EOF
python3 quantise.py
```

Read the three columns together. Size shrinks about four times, because every weight went from 4 bytes to 1. Accuracy barely moves. Latency on this tiny model changes little, because the model is so small that fixed overheads dominate; on real vision models with millions of weights, INT8 typically runs two to four times faster on hardware with integer units (the Jetson's GPU and its deep learning accelerators among them).

There are two flavours. **Dynamic** quantisation (used here) converts weights ahead of time and activations on the fly; it needs no extra data. **Static** quantisation also fixes the activation ranges ahead of time using a few hundred **calibration** images, which is faster at run time and what TensorRT INT8 uses.

## Measure latency the right way

Three rules from the script above apply to every edge benchmark:

- **One input at a time.** A camera delivers frames one by one; batch throughput numbers flatter the model.
- **Warm up first.** The first runs include memory allocation and caching; drop them.
- **Report percentiles.** The p99 decides whether you miss frames, not the average.

Then compare with the **frame budget**: a 30 frames per second camera gives 33 ms per frame for everything, including capture, preprocessing, inference, tracking and sending results. If inference alone takes 25 ms, there is no room left.

## On an NVIDIA Jetson

The same steps map directly onto the Jetson tool chain. **JetPack** is NVIDIA's software stack for Jetson (Linux, CUDA, cuDNN, TensorRT, multimedia libraries). **TensorRT** takes an ONNX model and builds an **engine** optimised for that exact GPU: it fuses layers, picks the fastest kernels and runs in FP16 or INT8.

Example (not run here: it needs a Jetson or an NVIDIA GPU with TensorRT):

```
# build an FP16 engine from the ONNX file and benchmark it
trtexec --onnx=detector.onnx --fp16 --saveEngine=detector_fp16.engine

# INT8 needs calibration images (or a model trained with quantisation)
trtexec --onnx=detector.onnx --int8 --calib=calib.cache --saveEngine=detector_int8.engine

# choose a power mode and lock the clocks before benchmarking
sudo nvpmodel -m 0
sudo jetson_clocks
tegrastats            # live CPU, GPU, memory, temperature and power readings
```

Engines are specific to the GPU and TensorRT version they were built on: build them on the device (or one identical to it), not on your laptop. And always benchmark in the power mode the product will use; a Jetson running at 7 W can be half as fast as the same board at 15 W.

<!-- deeper -->
## A worked solution and common mistakes

Task: check whether a much smaller model is good enough for the device. Train a model with one hidden layer of 32 neurons, export and quantise it, and compare it with the large one on size and accuracy.

```run
cd ~/lab/edge
cat > small.py <<'EOF'
import os, numpy as np, onnx, onnxruntime as ort
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
from onnxruntime.quantization import quantize_dynamic, QuantType
import logging; logging.getLogger().setLevel(logging.ERROR)
d = load_digits(); X, y = (d.data / 16.0).astype(np.float32), d.target
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
small = MLPClassifier(hidden_layer_sizes=(32,), max_iter=1500, random_state=0).fit(X_tr, y_tr)
onnx.save(convert_sklearn(small, initial_types=[("pixels", FloatTensorType([None, 64]))], options={id(small): {"zipmap": False}}, target_opset=17), "small.onnx")
quantize_dynamic("small.onnx", "small_int8.onnx", weight_type=QuantType.QInt8)
for f in ("digits.onnx", "digits_int8.onnx", "small.onnx", "small_int8.onnx"):
    acc = (ort.InferenceSession(f, providers=["CPUExecutionProvider"]).run(None, {"pixels": X_te})[0] == y_te).mean()
    print(f"{f:18s} {os.path.getsize(f)/1024:6.1f} KB  accuracy {acc:.2%}")
EOF
python3 small.py
```

A model a tenth of the size may lose only a little accuracy. The right choice is the smallest model that meets the accuracy requirement within the latency and memory budget, which you can only know by measuring candidates like this.

:::warn Common mistakes
- **Different preprocessing on the device.** Copy the exact scaling, colour order and resize method; verify outputs against the original model.
- **Benchmarking with large batches or without warm-up.** Measure one frame at a time and report p99.
- **Assuming INT8 costs no accuracy.** Measure it on your validation data, per class if some classes matter more.
- **Building a TensorRT engine on one GPU and running it on another.** Engines are hardware- and version-specific.
- **Benchmarking at full power and shipping in a low power mode** (or in a hot enclosure that throttles).
:::
<!-- /deeper -->

:::recap
- Edge AI runs models where data is produced, for latency, bandwidth, privacy, offline use and cost, within tight memory, power and heat limits.
- ONNX decouples training from deployment; always verify the exported model against the original.
- INT8 quantisation makes models about 4 times smaller and often faster; measure the accuracy cost.
- Benchmark one frame at a time, after warm-up, with percentiles, against the frame budget.
- On a Jetson: JetPack, TensorRT engines in FP16 or INT8 built on the device, and a fixed power mode.
:::

:::try Your turn
Measure the latency of `small_int8.onnx` with the same method as `quantise.py`, then compute how many cameras at 30 frames per second one CPU core could serve with it, leaving half of each frame budget for everything else.
:::

:::quiz
? Why export a model to ONNX?
+ One portable file that many runtimes (ONNX Runtime, TensorRT, OpenVINO) can run, whatever framework trained it
- ONNX models are always more accurate
- ONNX trains models faster
- It encrypts the model
! It decouples training from deployment.
? After quantising weights from FP32 to INT8, roughly how much smaller is the model?
- The same size
- Twice as small
+ About four times smaller
- A hundred times smaller
! 4 bytes per weight become 1.
? A model takes 25 ms per frame on the device and the camera runs at 30 frames per second. What is the problem?
+ The frame budget is 33 ms for everything, so almost nothing is left for capture, preprocessing and tracking
- There is no problem
- 30 fps cameras cannot be used with AI
- The model must be retrained
! 1000 / 30 = 33 ms per frame in total.
? Where should a TensorRT engine for a Jetson be built?
- On any laptop
+ On the Jetson (or an identical device with the same TensorRT version)
- In the cloud, once for all devices
- It does not need building
! Engines are tuned to the exact GPU and software version.
:::
