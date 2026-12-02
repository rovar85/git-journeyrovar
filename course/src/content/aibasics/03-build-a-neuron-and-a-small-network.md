---
track: aibasics
title: "Build a brain in miniature: one neuron, the maths of learning, and a network that solves what a neuron cannot"
short: Neuron by hand
sub: Write a single artificial neuron in a few lines, train it with gradient descent and watch its error fall step by step, find the problem one neuron can never learn, then add a hidden layer and backpropagation and solve it. Every line of the maths is visible.
---

:::goals
- describe an artificial neuron: inputs, weights, bias, activation
- compute a prediction and a loss by hand, and explain what a gradient tells you
- train a neuron with gradient descent and read the learning curve
- explain why one neuron cannot learn XOR, and how a hidden layer fixes it
- connect these pieces to the billions of neurons inside a language model
:::

## A neuron is a weighted vote

An artificial neuron takes some numbers in, multiplies each by a **weight**, adds them up together with a **bias**, and passes the total through an **activation function** that squashes it into a useful range:

`output = activation(w1·x1 + w2·x2 + ... + b)`

With the **sigmoid** activation, `σ(z) = 1 / (1 + e^(-z))`, the output lies between 0 and 1, so it can be read as a probability. A large positive total gives nearly 1, a large negative total nearly 0, and a total of 0 gives exactly 0.5.

The weights are what the neuron **learns**. A weight near zero means "ignore this input", a large positive weight means "this input pushes towards yes", a large negative one "pushes towards no". The bias shifts the whole decision up or down.

Our neuron will decide whether a MailArchive server needs attention from two readings: disk usage and error count, both scaled to between 0 and 1.

```run
mkdir -p ~/lab/neuron && cd ~/lab/neuron
cat > one_step.py <<'EOF'
import numpy as np
sigmoid = lambda z: 1 / (1 + np.exp(-z))
x = np.array([0.9, 0.7])          # disk 90% full, errors high
w = np.array([0.5, -0.3])         # starting weights (a guess)
b = 0.0
z = w @ x + b                     # weighted sum
p = sigmoid(z)
print(f"weighted sum z = {w[0]}*{x[0]} + ({w[1]})*{x[1]} + {b} = {z:.3f}")
print(f"prediction p = sigmoid(z) = {p:.3f}   (the true answer is 1: needs attention)")
loss = -np.log(p)                 # cross-entropy loss when the answer is 1
print(f"loss = -log(p) = {loss:.3f}")
grad_w = (p - 1) * x              # how the loss changes if each weight grows a little
grad_b = (p - 1)
print("gradient for the weights:", np.round(grad_w, 3), " for the bias:", round(grad_b, 3))
lr = 1.0
w, b = w - lr * grad_w, b - lr * grad_b      # step against the gradient
p2 = sigmoid(w @ x + b)
print(f"after one step: weights {np.round(w, 3)}, bias {b:.3f}, prediction {p2:.3f}, loss {-np.log(p2):.3f}")
EOF
python3 one_step.py
```

That is all of learning, in four lines:

1. **Predict** with the current weights.
2. Measure how wrong the prediction is with a **loss** (cross-entropy here: small when the probability of the right answer is high).
3. Compute the **gradient**: for each weight, does the loss go up or down if this weight grows a little, and how strongly?
4. **Step** every weight a little in the direction that lowers the loss. The step size is the **learning rate**.

For a sigmoid neuron with cross-entropy loss, the gradient works out to the neat formula `(prediction − answer) × input`. The prediction rose from about 0.56 towards 1, and the loss fell, after a single step.

## Train it on many examples

Repeat those four steps over many examples and many rounds (**epochs**) and the weights settle where the loss is lowest. Here the neuron learns a rule we hide from it: "attention needed when disk usage plus errors is above 1".

```run
cd ~/lab/neuron
cat > train.py <<'EOF'
import numpy as np
rng = np.random.default_rng(0)
X = rng.random((200, 2))                          # 200 servers: [disk, errors] between 0 and 1
y = (X[:, 0] + X[:, 1] > 1.0).astype(float)       # the hidden rule the neuron must discover
sigmoid = lambda z: 1 / (1 + np.exp(-z))
w, b, lr = np.zeros(2), 0.0, 2.0
for epoch in range(1, 401):
    p = sigmoid(X @ w + b)                        # predict all 200 at once
    loss = -np.mean(y * np.log(p + 1e-9) + (1 - y) * np.log(1 - p + 1e-9))
    w -= lr * (X.T @ (p - y)) / len(y)            # average gradient over the examples
    b -= lr * np.mean(p - y)
    if epoch in (1, 10, 50, 100, 200, 400):
        acc = np.mean((p > 0.5) == y)
        print(f"epoch {epoch:3d}  loss {loss:.3f}  accuracy {acc:.0%}")
print(f"learned weights {np.round(w, 2)}, bias {b:.2f}")
print(f"decision boundary: {w[0]:.2f}*disk + {w[1]:.2f}*errors + {b:.2f} = 0  ->  disk + errors = {-b / w[0]:.2f} (approximately)")
EOF
python3 train.py
```

The loss falls quickly at first and then slowly, the typical **learning curve**. The neuron rediscovered the hidden rule on its own: equal weights for disk and errors, and a bias that puts the boundary close to "disk + errors = 1". Nobody wrote that rule into the code; the examples taught it.

:::note Learning rate
Try `lr = 0.05` and the loss falls painfully slowly; try `lr = 50` and it may jump around instead of settling. Choosing the learning rate is the first thing to adjust when training misbehaves, for a single neuron or for a model with billions of weights.
:::

## The problem one neuron cannot solve

A single neuron draws one **straight line** (in more dimensions, a flat plane) between yes and no. Some problems cannot be split by any straight line. The classic example is **XOR**: the answer is yes when exactly one of two inputs is on. In our world: alert when **exactly one** of two replicas reports a problem (both reporting means a known maintenance window).

```run
cd ~/lab/neuron
cat > xor_one.py <<'EOF'
import numpy as np
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([0, 1, 1, 0], dtype=float)                   # XOR
sigmoid = lambda z: 1 / (1 + np.exp(-z))
w, b = np.zeros(2), 0.0
for _ in range(5000):
    p = sigmoid(X @ w + b)
    w -= 1.0 * X.T @ (p - y) / 4
    b -= 1.0 * np.mean(p - y)
print("one neuron, after 5000 steps:")
for xi, yi, pi in zip(X, y, sigmoid(X @ w + b)):
    print(f"  input {xi.astype(int)}  want {int(yi)}  predicts {pi:.2f}")
EOF
python3 xor_one.py
```

It gives up and answers about 0.5 for everything: no straight line can put `[0,1]` and `[1,0]` on one side and `[0,0]` and `[1,1]` on the other.

## Add a hidden layer: a small network

Put a **hidden layer** of a few neurons between the inputs and the output. Each hidden neuron draws its own line; the output neuron combines those lines, and together they can carve out any shape. Training needs one more idea: **backpropagation**, which applies the chain rule to pass the error from the output back to the hidden weights, so every weight knows its share of the blame.

```run
cd ~/lab/neuron
cat > xor_net.py <<'EOF'
import numpy as np
rng = np.random.default_rng(1)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
sigmoid = lambda z: 1 / (1 + np.exp(-z))
W1, b1 = rng.normal(0, 1, (2, 4)), np.zeros(4)     # 2 inputs -> 4 hidden neurons
W2, b2 = rng.normal(0, 1, (4, 1)), np.zeros(1)     # 4 hidden -> 1 output
lr = 1.0
for step in range(1, 5001):
    h = sigmoid(X @ W1 + b1)                       # forward pass: hidden layer
    p = sigmoid(h @ W2 + b2)                       #               output
    loss = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    d_out = (p - y) / 4                            # backward pass: error at the output
    d_hid = (d_out @ W2.T) * h * (1 - h)           # chain rule: error passed back to the hidden layer
    W2 -= lr * h.T @ d_out;  b2 -= lr * d_out.sum(0)
    W1 -= lr * X.T @ d_hid;  b1 -= lr * d_hid.sum(0)
    if step in (1, 500, 1000, 2000, 5000):
        print(f"step {step:4d}  loss {loss:.3f}")
print("network with one hidden layer:")
for xi, yi, pi in zip(X, y, p):
    print(f"  input {xi.astype(int)}  want {int(yi[0])}  predicts {pi[0]:.2f}")
print("weights learned:", W1.size + b1.size + W2.size + b2.size)
EOF
python3 xor_net.py
```

Seventeen weights, and the network solves what one neuron could not. That is the whole idea of **deep learning**: stack layers so the network can build complex decisions out of simple pieces, and let backpropagation set every weight.

## From here to a language model

| This lesson | Inside a large language model |
|---|---|
| 2 inputs | thousands of numbers per token (its embedding) |
| 1 hidden layer of 4 neurons | dozens of layers, each with thousands of neurons, plus attention |
| 17 weights | billions of weights |
| 4 or 200 examples | trillions of tokens of text |
| predict yes or no | predict the next token among about 100,000 |
| gradient descent with backpropagation | **the same**, run on thousands of GPUs for weeks |

The scale is staggering, but the loop is the one you just wrote: predict, measure the loss, compute gradients by backpropagation, step the weights. Libraries such as PyTorch compute the gradients automatically (automatic differentiation), so nobody writes `d_hid` by hand for a real model, but that is exactly what they compute.

<!-- deeper -->
## A worked solution and common mistakes

Task: show that the learning rate matters by training the XOR network with three learning rates and comparing the final loss.

```run
cd ~/lab/neuron
cat > lr_sweep.py <<'EOF'
import numpy as np
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float); y = np.array([[0], [1], [1], [0]], dtype=float)
sigmoid = lambda z: 1 / (1 + np.exp(-z))
def train(lr, steps=3000):
    rng = np.random.default_rng(1)
    W1, b1, W2, b2 = rng.normal(0, 1, (2, 4)), np.zeros(4), rng.normal(0, 1, (4, 1)), np.zeros(1)
    for _ in range(steps):
        h = sigmoid(X @ W1 + b1); p = sigmoid(h @ W2 + b2)
        d_out = (p - y) / 4; d_hid = (d_out @ W2.T) * h * (1 - h)
        W2 -= lr * h.T @ d_out; b2 -= lr * d_out.sum(0); W1 -= lr * X.T @ d_hid; b1 -= lr * d_hid.sum(0)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)), (p > 0.5).astype(int).ravel()
for lr in (0.05, 1.0, 10.0):
    loss, pred = train(lr)
    print(f"learning rate {lr:5}: final loss {loss:.3f}, predictions {pred}")
EOF
python3 lr_sweep.py
```

Too small and the network is still far from the answer after 3,000 steps; a good value solves it; a large one may solve it faster or may overshoot, depending on the starting weights.

:::warn Common mistakes
- **Thinking neurons "understand".** They compute weighted sums; understanding is an interpretation of what many of them do together.
- **Starting all weights at zero in a network with hidden layers.** Every hidden neuron then learns the same thing; start with small random values (as `xor_net.py` does).
- **Judging training only by the final accuracy.** Watch the loss curve: falling, flat or jumping each mean something different.
- **Forgetting the bias.** Without it, every decision line must pass through zero.
:::
<!-- /deeper -->

:::recap
- A neuron computes `activation(weights · inputs + bias)`; the weights are what it learns.
- Learning repeats four steps: predict, loss, gradient, step; the learning rate sets the step size.
- One neuron draws one straight boundary, so it cannot learn XOR.
- A hidden layer plus backpropagation solves it; stacking layers is what "deep" means.
- Language models run the same loop at a vastly larger scale.
:::

:::try Your turn
Change `train.py` so the hidden rule is "disk above 0.8 **or** errors above 0.8". Does one neuron still reach high accuracy? Then give the XOR network 2 hidden neurons instead of 4, and then 1. At what size does it stop solving XOR reliably, and why?
:::

:::quiz
? What does a neuron learn during training?
- Its activation function
+ Its weights and bias
- The input values
- The number of layers
! Inputs come from data; the weights and bias are adjusted by training.
? What does the gradient tell you for each weight?
+ How the loss changes if that weight increases a little
- The final answer
- The learning rate
- How many examples there are
! Gradient descent then moves each weight against its gradient.
? Why can a single neuron not learn XOR?
- It needs more data
- The learning rate is wrong
+ It can only draw one straight boundary, and XOR cannot be split by one line
- XOR needs a GPU
! A hidden layer combines several boundaries.
? What does backpropagation do?
- Collects more training data
+ Passes the error from the output back through the layers, giving every weight its gradient
- Removes neurons that are not needed
- Chooses the learning rate
! It is the chain rule applied layer by layer.
:::
