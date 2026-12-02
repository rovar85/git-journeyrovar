---
track: aibasics
title: "Your first trained models: collect and label data, train a classifier and a regressor, and judge them honestly"
short: First models
sub: Look at image data the way a model sees it, split it properly, beat a baseline, read a confusion matrix, see what bad labels and unrepresentative data do to accuracy, fix a weakness with augmentation, and train a regression model that predicts a position, the same steps edge AI projects use with a camera.
---

:::goals
- inspect image data as numbers, check class balance, and split into train, validation and test sets
- train and compare a baseline, a linear model and a small neural network
- read a confusion matrix and find which classes are confused
- show the effect of wrong labels and of training data that does not match reality, and fix the second with augmentation
- train a regression model that predicts a position, and measure its error in pixels
- save a trained model for deployment
:::

## The project

Edge AI courses usually start the same way: point a camera at things, collect a few hundred images, label them, train a model, and see it work. The steps are identical whether the images come from a Jetson camera, a phone or a dataset, so we use a dataset that ships with scikit-learn: **1,797 photos of handwritten digits**, each 8 by 8 pixels, labelled 0 to 9. Picture a sorting station that reads handwritten bin numbers on parcels.

## Look at the data as the model sees it

An image is just a grid of numbers. Here each pixel is a brightness from 0 (white) to 16 (black):

```run
mkdir -p ~/lab/firstmodels && cd ~/lab/firstmodels
cat > look.py <<'EOF'
import numpy as np
from sklearn.datasets import load_digits
d = load_digits()
print("images:", d.images.shape, " labels:", d.target.shape)
img = d.images[0]
print("label of the first image:", d.target[0])
for row in img.astype(int):
    print(" ".join(f"{v:2d}" for v in row), "  ", "".join(" .:-=+*#%@@@@@@@@@"[v] for v in row))
counts = np.bincount(d.target)
print("images per class:", {i: int(n) for i, n in enumerate(counts)})
EOF
python3 look.py
```

Two checks before any training: you can see the digit in the numbers, so the data contains the signal; and the classes are **balanced** (about 180 images each). With unbalanced data (say 95% "no defect"), accuracy becomes misleading, as later lessons show.

## Split before you train

The golden rule: the model must be judged on images it has never seen. We split once, at the start:

- **training set** (60%): the model learns from it
- **validation set** (20%): we use it to compare models and settings
- **test set** (20%): touched **once**, at the very end, for the honest final number

```run
cd ~/lab/firstmodels
cat > split.py <<'EOF'
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
d = load_digits()
X, y = d.data / 16.0, d.target                      # flatten to 64 numbers per image, scale to 0..1
X_tmp, X_test, y_tmp, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
X_train, X_val, y_train, y_val = train_test_split(X_tmp, y_tmp, test_size=0.25, stratify=y_tmp, random_state=0)
EOF
cat > compare.py <<'EOF'
import time
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from split import X_train, X_val, y_train, y_val
print(f"train {len(y_train)}, validation {len(y_val)} images")
models = {
    "baseline (always the most common digit)": DummyClassifier(strategy="most_frequent"),
    "logistic regression (one layer)": LogisticRegression(max_iter=2000),
    "small neural network (64 hidden)": MLPClassifier(hidden_layer_sizes=(64,), max_iter=800, random_state=0),
}
for name, m in models.items():
    t = time.time(); m.fit(X_train, y_train)
    print(f"{name:42s} validation accuracy {m.score(X_val, y_val):.1%}")
EOF
python3 compare.py
```

Always start with a **baseline**: a model that does something trivial. Any real model must beat it clearly; if it does not, something is wrong with the data or the setup. Here the baseline gets about 10% (it always guesses one digit), and both real models are far above it.

## Read the confusion matrix

Accuracy is one number; the **confusion matrix** shows **which** mistakes the model makes. Rows are the true digit, columns the predicted one; everything off the diagonal is an error.

```run
cd ~/lab/firstmodels
cat > confusion.py <<'EOF'
import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.linear_model import LogisticRegression
from split import X_train, X_val, y_train, y_val
m = LogisticRegression(max_iter=2000).fit(X_train, y_train)
cm = confusion_matrix(y_val, m.predict(X_val))
print("true\\pred " + " ".join(f"{i:3d}" for i in range(10)))
for i, row in enumerate(cm):
    print(f"   {i}      " + " ".join(f"{v:3d}" if v else "  ." for v in row))
off = [(cm[i, j], i, j) for i in range(10) for j in range(10) if i != j and cm[i, j]]
for n, i, j in sorted(off, reverse=True)[:3]:
    print(f"most common mistake: a {i} read as a {j}, {n} times")
EOF
python3 confusion.py
```

With only a handful of errors, each confused pair appears once or twice here, but notice which digits the wrong answers land on: shapes that share strokes, such as 1, 8 and 9. On a bigger or harder dataset the same pairs come back again and again, and the matrix tells you what to do next: collect more examples of exactly those classes, or check whether their labels are reliable.

## Bad labels and unrepresentative data

Two problems cause most disappointing models, and neither is about the algorithm.

**Wrong labels.** People label data, and people make mistakes. Watch what happens as a growing share of training labels is wrong:

```run
cd ~/lab/firstmodels
cat > noise.py <<'EOF'
import numpy as np
from sklearn.linear_model import LogisticRegression
from split import X_train, X_val, y_train, y_val
rng = np.random.default_rng(0)
for share in (0.0, 0.1, 0.3, 0.5):
    y_bad = y_train.copy()
    flip = rng.random(len(y_bad)) < share
    y_bad[flip] = rng.integers(0, 10, flip.sum())        # replace with a random digit
    acc = LogisticRegression(max_iter=2000).fit(X_train, y_bad).score(X_val, y_val)
    print(f"{share:4.0%} wrong labels in training -> validation accuracy {acc:.1%}")
EOF
python3 noise.py
```

Random mistakes hurt gradually, because they partly cancel out. **Systematic** mistakes, such as one labeller who always marks 7s as 1s, hurt much more, because the model learns them as a rule.

**Data that does not match reality.** The digits in this dataset are neatly centred. A real camera on a sorting line sees them shifted a pixel or two. Here is the model trained on centred images, tested on images shifted by one pixel, and then retrained with **augmentation**: extra training copies shifted in every direction.

```run
cd ~/lab/firstmodels
cat > augment.py <<'EOF'
import numpy as np
from sklearn.neural_network import MLPClassifier
from split import X_train, X_val, y_train, y_val
def shift(X, dx, dy):
    imgs = X.reshape(-1, 8, 8)
    out = np.roll(np.roll(imgs, dy, axis=1), dx, axis=2)
    if dy > 0: out[:, :dy, :] = 0
    if dy < 0: out[:, dy:, :] = 0
    if dx > 0: out[:, :, :dx] = 0
    if dx < 0: out[:, :, dx:] = 0
    return out.reshape(len(X), 64)
moves = [(1, 0), (-1, 0), (0, 1), (0, -1)]
X_val_shifted = np.vstack([shift(X_val, dx, dy) for dx, dy in moves]); y_val_shifted = np.tile(y_val, 4)
plain = MLPClassifier(hidden_layer_sizes=(64,), max_iter=800, random_state=0).fit(X_train, y_train)
X_aug = np.vstack([X_train] + [shift(X_train, dx, dy) for dx, dy in moves]); y_aug = np.tile(y_train, 5)
augmented = MLPClassifier(hidden_layer_sizes=(64,), max_iter=800, random_state=0).fit(X_aug, y_aug)
print(f"trained on centred images:  centred {plain.score(X_val, y_val):.1%}   shifted by 1 px {plain.score(X_val_shifted, y_val_shifted):.1%}")
print(f"trained with augmentation:  centred {augmented.score(X_val, y_val):.1%}   shifted by 1 px {augmented.score(X_val_shifted, y_val_shifted):.1%}")
EOF
python3 augment.py
```

A one-pixel shift costs the plain model a large share of its accuracy; augmentation recovers most of it, without collecting a single new image. When you collect your own data, vary what will vary in real use: lighting, angle, distance, background, position.

## A regression model: predict a position

Classification picks a class; **regression** predicts a number. Edge AI courses often train a camera to follow something, for example to predict where a face is in the frame. We do the same with a synthetic camera: each image is a dark 16×16 frame with one bright blob, and the model must predict the blob's x and y position.

```run
cd ~/lab/firstmodels
cat > regress.py <<'EOF'
import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import train_test_split
rng = np.random.default_rng(4)
def frame(x, y):
    yy, xx = np.mgrid[0:16, 0:16]
    img = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 3.0)          # a soft bright spot
    return (img + rng.normal(0, 0.08, img.shape)).ravel()          # plus camera noise
pos = rng.uniform(2, 14, (1500, 2))
X = np.array([frame(x, y) for x, y in pos])
X_tr, X_te, p_tr, p_te = train_test_split(X, pos, test_size=0.2, random_state=0)
model = MLPRegressor(hidden_layer_sizes=(64,), max_iter=1500, random_state=0).fit(X_tr, p_tr)
err = np.abs(model.predict(X_te) - p_te)
print(f"mean error: {err.mean():.2f} pixels (x {err[:,0].mean():.2f}, y {err[:,1].mean():.2f}) on a 16-pixel frame")
for (tx, ty), (px, py) in list(zip(p_te, model.predict(X_te)))[:3]:
    print(f"  true ({tx:4.1f}, {ty:4.1f})  predicted ({px:4.1f}, {py:4.1f})")
EOF
python3 regress.py
```

For regression the metric is an **error in real units**, here pixels. "On average half a pixel off" is something an engineer can judge against the requirement, which "R² of 0.98" is not.

## Final test and saving the model

Only now, with the model and settings chosen on the validation set, do we touch the test set, once, and save the model for deployment (the next lesson runs it as an edge model).

```run
cd ~/lab/firstmodels
cat > final.py <<'EOF'
import joblib, numpy as np
from sklearn.neural_network import MLPClassifier
from split import X_tmp, y_tmp, X_test, y_test
model = MLPClassifier(hidden_layer_sizes=(64,), max_iter=800, random_state=0).fit(X_tmp, y_tmp)   # train + validation together
print(f"final test accuracy (reported once): {model.score(X_test, y_test):.1%}")
joblib.dump(model, "digits_mlp.joblib")
print("saved digits_mlp.joblib,", sum(w.size for w in model.coefs_) + sum(b.size for b in model.intercepts_), "learned numbers")
EOF
python3 final.py
ls -la digits_mlp.joblib | awk '{print $5, "bytes"}'
```

<!-- deeper -->
## A worked solution and common mistakes

Task: find the five validation images the model is **most confident and wrong** about, the first thing to check for labelling mistakes.

```run
cd ~/lab/firstmodels
cat > worst.py <<'EOF'
import numpy as np
from sklearn.neural_network import MLPClassifier
from split import X_train, X_val, y_train, y_val
m = MLPClassifier(hidden_layer_sizes=(64,), max_iter=800, random_state=0).fit(X_train, y_train)
proba = m.predict_proba(X_val); pred = proba.argmax(1); conf = proba.max(1)
wrong = np.where(pred != y_val)[0]
for i in wrong[np.argsort(-conf[wrong])][:5]:
    print(f"image {i:3d}: labelled {y_val[i]}, model says {pred[i]} with {conf[i]:.0%} confidence")
print(f"{len(wrong)} wrong out of {len(y_val)}")
EOF
python3 worst.py
```

High-confidence mistakes are often **label errors** or genuinely ambiguous images. Reviewing them by eye is one of the most valuable hours in any project.

:::warn Common mistakes
- **No baseline.** Without it you cannot tell whether 90% is good or trivial.
- **Using the test set to choose models.** It then stops being an honest measure; use the validation set for decisions and the test set once.
- **Collecting data in one setting and deploying in another** (studio light versus a factory floor). Vary conditions or augment.
- **Ignoring label quality.** A few percent of wrong labels is normal; much more caps your accuracy no matter the model.
- **Reporting regression quality only as R².** Give the error in real units.
:::
<!-- /deeper -->

:::recap
- Images are grids of numbers; check that the signal is there and the classes are balanced.
- Split into train, validation and test; decide with validation, report test once.
- Always beat a baseline; read the confusion matrix to see which classes are confused.
- Wrong labels and unrepresentative data hurt more than the choice of algorithm; augmentation fixes some of the second.
- Regression predicts numbers; judge it by the error in real units.
:::

:::try Your turn
Add rotation by a small angle to the augmentation (hint: `scipy.ndimage.rotate`, or move pixels diagonally) and measure accuracy on rotated validation images before and after. Then change the regression task so the frame contains two blobs and the model must predict the brighter one. What happens to the error, and why?
:::

:::quiz
? Why do we need a separate test set in addition to a validation set?
+ Decisions made with the validation set make it optimistic; the test set gives one honest final number
- The test set is used for training
- It makes training faster
- Scikit-learn requires three sets
! Every choice tuned on validation data leaks a little information into it.
? A model trained on centred digits does badly on shifted ones. What is the cheapest fix?
- A bigger model
+ Augment the training data with shifted copies
- More epochs
- Remove the shifted images from the test set
! Augmentation teaches the model the variation it will meet in real use.
? What does a confusion matrix show that accuracy does not?
+ Which classes are mistaken for which
- The training time
- The number of weights
- The learning rate
! Off-diagonal cells are the specific mistakes.
? How should you report a model that predicts an object's position?
- Accuracy
+ The average error in real units, such as pixels or centimetres
- The number of epochs
- The confusion matrix
! Engineers compare errors in units with the requirement.
:::
