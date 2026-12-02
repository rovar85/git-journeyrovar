---
track: aibasics
title: "Video AI: object detection, YOLO outputs, NMS, tracking and DeepStream-style pipelines"
short: Video AI pipelines
sub: Turn a video into counts and alerts. Make a real video of parcels on a conveyor, detect objects in every frame, remove duplicate boxes with non-maximum suppression, follow each parcel with a tracker, count the ones that cross a line, score the detector against ground truth, and time every stage of the pipeline the way DeepStream does.
---

:::goals
- tell classification, detection, segmentation and tracking apart
- explain what a YOLO-style detector outputs: boxes, confidences and classes, in one pass
- compute intersection over union (IoU) and implement non-maximum suppression (NMS)
- track objects across frames and count line crossings
- measure a detector with precision and recall at an IoU threshold, and explain mAP
- describe a DeepStream pipeline and size it in streams and frames per second
:::

## What video AI does

| Task | Answers | Output per frame |
|---|---|---|
| **Classification** | what is in this image? | one label ("parcel") |
| **Detection** | what is where? | boxes, each with a class and a confidence |
| **Segmentation** | exactly which pixels belong to what? | a mask per object or per pixel |
| **Tracking** | is this the same object as in the last frame? | the same boxes, plus a stable ID per object |
| **Analytics** | what happened? | counts, line crossings, time in a zone, alerts |

Most real systems are a **pipeline** of these: decode the video, detect, track, then turn tracks into events ("parcel 17 crossed the line", "person in the restricted zone for 30 seconds"). The detector gets the attention, but counting correctly depends just as much on everything around it.

## Make a real video

We render 150 frames (5 seconds) of a conveyor belt with parcels moving right at different speeds, with sensor noise, and save it as a real video file. Because we generate it, we also know exactly where every parcel is: the **ground truth** a labelling team would normally produce by hand.

```run
mkdir -p ~/lab/video && cd ~/lab/video
cat > make_video.py <<'EOF'
import json, cv2, numpy as np
rng = np.random.default_rng(2)
W, H, N = 320, 180, 150
parcels = [dict(id=i, x=-40 - 55 * i, y=int(rng.integers(30, 120)), w=int(rng.integers(28, 44)), h=int(rng.integers(22, 36)),
                speed=float(rng.uniform(3.0, 5.0)), shade=int(rng.integers(150, 230))) for i in range(7)]
out = cv2.VideoWriter("conveyor.avi", cv2.VideoWriter_fourcc(*"MJPG"), 30, (W, H))
truth = []
for f in range(N):
    img = np.full((H, W, 3), 40, np.uint8)
    cv2.rectangle(img, (0, 20), (W, 160), (70, 70, 70), -1)                  # the belt
    boxes = []
    for p in parcels:
        x = int(p["x"] + p["speed"] * f)
        if -p["w"] < x < W:
            cv2.rectangle(img, (x, p["y"]), (x + p["w"], p["y"] + p["h"]), (p["shade"],) * 3, -1)
            boxes.append([p["id"], max(x, 0), p["y"], min(x + p["w"], W - 1), p["y"] + p["h"]])
    img = np.clip(img + rng.normal(0, 6, img.shape), 0, 255).astype(np.uint8)  # sensor noise
    out.write(img); truth.append(boxes)
out.release()
json.dump(truth, open("truth.json", "w"))
cap = cv2.VideoCapture("conveyor.avi")
print("frames:", int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), " size:", int(cap.get(3)), "x", int(cap.get(4)), " fps:", cap.get(5))
print("parcels that appear:", len({b[0] for fr in truth for b in fr}))
EOF
python3 make_video.py
ls -l conveyor.avi | awk '{print "conveyor.avi:", $5, "bytes"}'
```

## Detection, and why detectors output duplicates

A **YOLO** ("you only look once") detector reads the whole image in one pass of a neural network and outputs thousands of **candidate boxes**, each with a position, an **objectness confidence** and **class probabilities**. Many candidates land on the same object, slightly shifted. The raw output therefore always goes through **non-maximum suppression (NMS)**: keep the most confident box, delete every other box that overlaps it too much, repeat.

"Overlaps too much" is measured with **intersection over union (IoU)**: the area two boxes share, divided by the area they cover together. 1 means identical, 0 means no overlap.

Our stand-in detector finds bright regions with classic image processing and then, like a neural detector, proposes several jittered candidates per object with different confidences. Everything after it is exactly what a YOLO pipeline does.

```run
cd ~/lab/video
cat > detect.py <<'EOF'
import cv2, numpy as np
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0

def detect(frame, rng):
    """Stand-in detector: bright blobs, each proposed several times with jitter, like raw detector output."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(cv2.GaussianBlur(gray, (5, 5), 0), 120, 255, cv2.THRESH_BINARY)
    cands = []
    for c in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c)
        if w < 10 or h < 10: continue                             # minimum object size: noise specks and slivers at the edge
        for _ in range(4):
            j = rng.integers(-3, 4, 4)
            x1, y1 = max(0, x + j[0]), max(0, y + j[1])
            cands.append([x1, y1, max(x1 + 5, x + w + j[2]), max(y1 + 5, y + h + j[3]), float(rng.uniform(0.5, 0.95))])
    return cands

def nms(boxes, thr=0.5):
    boxes = sorted(boxes, key=lambda b: -b[4]); keep = []
    while boxes:
        best = boxes.pop(0); keep.append(best)
        boxes = [b for b in boxes if iou(best, b) < thr]
    return keep
EOF
cat > nms_demo.py <<'EOF'
import cv2, numpy as np
from detect import detect, nms, iou
print("IoU examples: same box", iou([0,0,10,10],[0,0,10,10]), "| half overlap", round(iou([0,0,10,10],[5,0,15,10]), 3), "| apart", iou([0,0,10,10],[20,20,30,30]))
cap = cv2.VideoCapture("conveyor.avi"); rng = np.random.default_rng(0)
for _ in range(40): ok, frame = cap.read()
raw = detect(frame, rng)
kept = nms(raw)
print(f"frame 40: {len(raw)} raw candidate boxes -> {len(kept)} after NMS")
for b in kept: print("  box", [int(v) for v in b[:4]], "confidence", round(b[4], 2))
EOF
python3 nms_demo.py
```

Without NMS every parcel would be counted four times. The detector also ignores anything smaller than 10 pixels: parcels entering at the edge appear first as thin slivers, and boxes for slivers are unreliable and create false tracks. Real detectors have the same kind of minimum size. The IoU threshold is a trade-off: too low and two parcels touching each other merge into one; too high and duplicates survive.

## Tracking: the same parcel across frames

Detection works frame by frame and knows nothing about identity. A **tracker** links detections over time: a box in this frame that overlaps a box from the previous frame is probably the same object, so it keeps that object's ID. This is the simplest tracker there is (IoU matching); production trackers (SORT, DeepSORT, ByteTrack, and NVIDIA's NvDCF in DeepStream) add motion prediction and appearance features so that IDs survive fast motion and short occlusions.

With stable IDs, counting becomes reliable: count each **ID** once when its centre crosses a line, instead of counting boxes.

```run
cd ~/lab/video
cat > track_count.py <<'EOF'
import cv2, json, time, numpy as np
from detect import detect, nms, iou
LINE_X = 160
centre = lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)

def run(step):
    """Process every `step`-th frame (step 2 = a 15 fps camera). Returns counts and timings."""
    cap = cv2.VideoCapture("conveyor.avi"); rng = np.random.default_rng(0)
    tracks, next_id, counted, naive, frames = {}, 1, set(), 0, 0
    timing = dict(decode=0.0, detect=0.0, nms=0.0, track=0.0)
    f = -1
    while True:
        t = time.perf_counter(); ok, frame = cap.read(); timing["decode"] += time.perf_counter() - t
        if not ok: break
        f += 1
        if f % step: continue
        frames += 1
        t = time.perf_counter(); raw = detect(frame, rng); timing["detect"] += time.perf_counter() - t
        t = time.perf_counter(); boxes = nms(raw); timing["nms"] += time.perf_counter() - t
        t = time.perf_counter(); new_tracks = {}
        for b in boxes:
            free = {k: v for k, v in tracks.items() if k not in new_tracks}
            def score(kv):                                   # overlap first, then distance between centres
                (cx, cy), (px, py) = centre(b), centre(kv[1])
                return iou(kv[1], b) - 0.001 * ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5
            best = max(free.items(), key=score, default=None)
            near = best and (iou(best[1], b) > 0.1 or abs(centre(best[1])[0] - centre(b)[0]) < 12 * step and abs(centre(best[1])[1] - centre(b)[1]) < 8)
            tid = best[0] if near else next_id
            if not near: next_id += 1
            if tid in tracks and centre(tracks[tid])[0] < LINE_X <= centre(b)[0]:
                counted.add(tid)
            new_tracks[tid] = b
        naive += sum(1 for b in boxes if abs(centre(b)[0] - LINE_X) < 3)   # counting boxes near the line instead
        tracks = new_tracks; timing["track"] += time.perf_counter() - t
    return len(counted), naive, next_id - 1, frames, timing

truth = json.load(open("truth.json"))
really = len({p for fr in truth for p, x1, y1, x2, y2 in fr if (x1 + x2) / 2 >= LINE_X})
print(f"parcels that really crossed the line: {really}")
for step, label in ((1, "30 fps"), (2, "15 fps")):
    tracked, naive, ids, frames, timing = run(step)
    print(f"{label}: counted with tracking {tracked}, counted as boxes near the line {naive}, track IDs created {ids}")
total = sum(timing.values())
print(f"pipeline speed: {frames / total:.0f} frames per second on one CPU core")
for k, v in timing.items(): print(f"  {k:6s} {v / frames * 1000:6.2f} ms per frame ({v / total:4.0%})")
EOF
python3 track_count.py
```

Read the counts carefully, because both methods are imperfect in instructive ways:

- **The tracked count is the same at both frame rates** (one short of the truth). The miss has a clear cause: two parcels crossed the line touching each other, so this simple detector saw one bright blob and the tracker followed one object. Merged and occluded objects are the classic failure of video counting; neural detectors and motion-aware trackers handle them far better, but crowded scenes remain the hard case.
- **The "boxes near the line" count changes when only the frame rate changes.** A fast parcel can jump over the narrow band between two frames and be missed; a slow one is seen in it twice. A count that changes with the frame rate cannot be trusted, even when it happens to land on the right number.
- **Many more track IDs than parcels.** Every time a box merges, splits or is lost for a frame, the tracker starts a new ID. Each extra ID is a chance to count something twice or not at all.

The timing breakdown is the other lesson. Our stand-in detector is so cheap that decoding the video costs more than detecting; with a real neural detector the detect line would dominate, and everything else must stay cheap so the pipeline keeps up with the camera. Production trackers predict each object's motion and remember lost objects for a few frames, which keeps IDs stable through fast motion and short occlusions.

## Scoring a detector: precision, recall and mAP

A predicted box counts as correct (a **true positive**) when it overlaps a ground-truth box with IoU of at least 0.5 and that ground-truth box has not already been matched. Then:

- **precision**: of the boxes the detector reported, how many were real objects?
- **recall**: of the real objects, how many did the detector find?

Raising the confidence threshold trades recall for precision. **Average precision (AP)** summarises the whole precision-recall curve for one class; **mAP** is its mean over classes (and, in the COCO benchmark, over IoU thresholds from 0.5 to 0.95). When a model card says "mAP 0.50:0.95 of 37.3", that is this number.

```run
cd ~/lab/video
cat > score.py <<'EOF'
import cv2, json, numpy as np
from detect import detect, nms, iou
truth = json.load(open("truth.json"))
cap = cv2.VideoCapture("conveyor.avi"); rng = np.random.default_rng(0)
for use_nms in (False, True):
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0); rng = np.random.default_rng(0)
    tp = fp = fn = 0
    for f in range(len(truth)):
        ok, frame = cap.read()
        preds = detect(frame, rng); preds = nms(preds) if use_nms else preds
        gts = [g[1:] for g in truth[f] if g[3] - g[1] >= 10 and g[4] - g[2] >= 10]   # same minimum size as the detector
        matched = set()
        for p in sorted(preds, key=lambda b: -b[4]):
            best = max(range(len(gts)), key=lambda i: iou(p, gts[i]), default=None)
            if best is not None and best not in matched and iou(p, gts[best]) >= 0.5:
                tp += 1; matched.add(best)
            else:
                fp += 1
        fn += len(gts) - len(matched)
    print(f"{'with NMS   ' if use_nms else 'without NMS'}  precision {tp / (tp + fp):.2f}  recall {tp / (tp + fn):.2f}  (TP {tp}, FP {fp}, FN {fn})")
EOF
python3 score.py
```

Without NMS, recall is already high but precision is poor: every extra duplicate box is a false positive. NMS fixes most of the precision while losing very little recall. The few misses are parcels partly outside the frame or touching each other, exactly where real detectors struggle too.

## A real YOLO model and DeepStream

With a trained neural detector, only the `detect` step changes; NMS, tracking, counting and scoring stay the same.

Example (not run here: it needs PyTorch and downloaded model weights, ideally on a GPU):

```
pip install ultralytics
yolo predict model=yolo11n.pt source=conveyor.mp4 conf=0.4 iou=0.5      # detect, with NMS built in
yolo track   model=yolo11n.pt source=conveyor.mp4 tracker=bytetrack.yaml # detect and track
yolo export  model=yolo11n.pt format=onnx                                # then TensorRT on a Jetson (lesson 5)
```

**DeepStream** is NVIDIA's framework for running such pipelines on many video streams at once, on data-centre GPUs and on Jetson. It is built on GStreamer: each stage is a plugin, and video frames stay in GPU memory from decoding to output.

```
camera/RTSP/file -> nvv4l2decoder -> nvstreammux -> nvinfer -> nvtracker -> nvdsanalytics -> nvdsosd -> sink / message broker
   (decode on GPU)    (batch N streams)  (TensorRT model) (IDs)     (lines, zones)  (draw boxes)   (display, Kafka, MQTT)
```

Example (not run here): a DeepStream inference configuration points `nvinfer` at the model and sets batch size and precision.

```
[property]
onnx-file=yolo11n.onnx
model-engine-file=yolo11n_b4_fp16.engine
batch-size=4                 # 4 camera streams processed together
network-mode=2               # 0=FP32, 1=INT8, 2=FP16
num-detected-classes=80
cluster-mode=2               # NMS
```

Sizing such a system is arithmetic: 16 cameras at 30 fps need 480 inferences a second. If the GPU runs the detector in 4 ms per batch of 8, it does about 250 batches, 2,000 frames, a second: enough, with room for the tracker and the analytics.

<!-- deeper -->
## A worked solution and common mistakes

Task: find how the NMS IoU threshold changes the number of boxes kept on one frame where two parcels are close together.

```run
cd ~/lab/video
cat > nms_sweep.py <<'EOF'
import cv2, json, numpy as np
from detect import detect, nms
truth = json.load(open("truth.json"))
cap = cv2.VideoCapture("conveyor.avi")
f = max(range(len(truth)), key=lambda i: len(truth[i]))          # the busiest frame
cap.set(cv2.CAP_PROP_POS_FRAMES, f); ok, frame = cap.read()
raw = detect(frame, np.random.default_rng(1))
print(f"frame {f}: {len(truth[f])} parcels in view, {len(raw)} raw boxes")
for thr in (0.1, 0.3, 0.5, 0.7, 0.9):
    print(f"  NMS IoU threshold {thr}: {len(nms(raw, thr))} boxes kept")
EOF
python3 nms_sweep.py
```

A high threshold keeps duplicates (too many boxes). Notice also that even at low thresholds there are fewer boxes than parcels: two parcels touching on the belt form one bright blob, so this simple detector sees them as one object. Neural detectors separate touching objects far better, but crowded scenes are still where they fail first, so choose thresholds on validation video that contains crowds, not on easy footage.

:::warn Common mistakes
- **Counting boxes instead of tracks.** Counts then depend on speed and frame rate.
- **Judging a detector by accuracy.** Use precision and recall at a stated IoU, or mAP.
- **Tuning on easy footage.** Crowds, occlusion, night, rain and motion blur are where detectors fail; include them in validation video.
- **Copying frames between CPU and GPU at every stage.** It can cost more than the inference; DeepStream keeps frames on the GPU.
- **Ignoring the frame budget.** If the pipeline is slower than the camera, frames are dropped and tracks break.
:::
<!-- /deeper -->

:::recap
- Classification says what, detection says what and where, segmentation gives pixels, tracking keeps identity, analytics turns tracks into events.
- YOLO-style detectors output many candidate boxes in one pass; NMS keeps the best and removes overlapping duplicates (IoU).
- Trackers link detections over time; count track IDs crossing a line, not boxes.
- Score detectors with precision and recall at an IoU threshold; mAP summarises the precision-recall curve.
- DeepStream chains decode, batch, TensorRT inference, tracking and analytics on the GPU; size it in streams times frames per second.
:::

:::try Your turn
Make two parcels overlap on the belt (give them the same `y` and a small gap) and rerun `track_count.py`. Does the tracker swap or lose their IDs? Then add a simple motion prediction: before matching, shift each previous box by its last movement, and see whether that fixes it.
:::

:::quiz
? What does non-maximum suppression do?
+ Keeps the most confident box and removes other boxes that overlap it above an IoU threshold
- Removes the least confident class
- Increases the resolution
- Tracks objects across frames
! Detectors propose many overlapping candidates per object.
? Two boxes share 25 square pixels and together cover 175. What is their IoU?
- 0.25
+ About 0.14
- 0.5
- 7
! 25 / 175 ≈ 0.14.
? Why count track IDs crossing a line instead of boxes near the line?
+ Box counts depend on object speed and frame rate; each tracked object is counted exactly once
- Tracking is faster than detection
- Boxes cannot be counted
- It removes the need for a detector
! Fast objects skip the band, slow ones appear in it twice.
? A detector has precision 0.95 and recall 0.60. What does that mean?
- It finds almost everything but makes many false alarms
+ Its detections are almost always right, but it misses 40% of the objects
- It is 77% accurate
- It needs NMS
! Precision is about what it reports; recall is about what exists.
:::
