# 02 · Your first estimator

> Before building a GPT, build the simplest model that could work, and measure it honestly. Its score becomes the bar the GPT has to clear.

```text
issue text → word counts → small neural network → 6 scores → "M (55%)"
```

::: tip TL;DR

- Bag of words turns any issue into 5,000 numbers; a small network turns those into a size.
- Two baselines that never read the text set the bar. The one to beat: **project majority, macro-F1 0.261**.
- Training keeps the epoch with the best validation score and saves it for reuse.

:::

## 2.1 · Text to numbers

**Problem:** a network needs a fixed-size list of numbers, and issues have any length.

**What we did:** counted how often each of the 5,000 most common train words appears in an issue (bag of words).

**Why:** it's the simplest representation that works. It ignores word order, which is exactly what attention adds later, so we can measure what order is worth.

**How:**

```text
vocabulary:  [<unk>, fix, add, test, slow, ...]
"Fix slow test, fix it"  →  [1, 2, 0, 1, 1, ...]      ("it" isn't known → <unk>)
```

**Result:** the top 5,000 words cover 92.5% of train text. The strongest size words are partly expected (`epic` and `implement` lean large, `rename` small), but mostly project names: much of the signal is _which team wrote it_.

## 2.2 · Baselines and metrics

**Problem:** "38% accurate" means nothing without something to compare it with.

**What we did:** scored two models that never read the text, using **macro-F1** as the main metric.

**Why:** macro-F1 gives every size an equal say, so guessing the common size can't hide. Accuracy can.

**How:**

| Model (within val) | Rule                         | Macro-F1 | Accuracy |
| ------------------ | ---------------------------- | -------: | -------: |
| Majority           | always "S"                   |    0.086 |    0.346 |
| Project majority   | each team's most common size |    0.261 |    0.377 |

**Result:** knowing the team alone triples macro-F1. A model that can't beat 0.261 has learned to recognise teams, not tasks.

## 2.3 · The network

**Problem:** we need something that can learn which word combinations point to which size.

**What we did:** a small MLP, 5,000 inputs → 64 hidden units → 6 outputs.

**Why:** it's the smallest network with a hidden layer. With no hidden layer it's a plain logistic regression, which we train too as a comparison.

**How:**

```python
model = MLP(len(vocab), [64], 6)  # 320,454 learnable numbers
```

**Result:** untrained, it scores _below_ guessing (macro-F1 0.027): its random starting values favour XL and XXL for almost every issue.

## 2.4 · Scores to loss

**Problem:** training needs one number that says how wrong the model is.

**What we did:** softmax turns the 6 scores into probabilities; cross-entropy scores the probability of the right size.

**Why:** the loss rewards every small improvement in confidence, even when the predicted size doesn't change. Accuracy doesn't.

**How:**

| Probability on the right size | Loss |
| ----------------------------- | ---: |
| 1.0 (sure and right)          | 0.00 |
| 1/6 (a guess)                 | 1.79 |
| 0.01 (sure and wrong)         | 4.61 |

**Result:** an untrained model should start near `log(6) ≈ 1.79`. That's a free check that the setup is correct.

## 2.5 · The training loop

**Problem:** the network starts random and has to learn from 13,696 examples.

**What we did:** repeat for every batch: predict, compute the loss, compute gradients, nudge the weights.

**Why:** after each pass we score validation and keep only the best epoch, which protects against overfitting.

**How:**

```python
loss = F.cross_entropy(model(X), y, weight=class_weight)
optimizer.zero_grad()
loss.backward()
optimizer.step()
```

**Result:**

<!-- Fill in from `scripts/train_bow.py`: the "best epoch" line of each run. -->

| Model (within val)      | Macro-F1 | Accuracy |
| ----------------------- | -------: | -------: |
| Project majority        |    0.261 |    0.377 |

## 2.6 · Save, load, predict

**Problem:** a model that only exists in memory can't be used again.

**What we did:** save the weights with everything needed to use them (vocabulary, layer sizes, typical points per size) in one checkpoint file.

**Why:** the model has to give the same answer tomorrow, from raw issue text, cleaned exactly as the training data was.

**How:**

```python
est = load_estimator(Path("checkpoints/bow-within.pt"))
est.estimate("Fix typo in the README")  # → XS (≈1 point), confidence …
```

**Result:** a working estimator, and the bar for the GPT.

## Gotchas

- Build the vocabulary from **train only**. Words from val or test would leak.
- Don't apply softmax before `F.cross_entropy`. It does that itself, and training silently gets worse.
- Score on validation. Test stays sealed until the final evaluation.

## Go deeper

Notebook: [`02_first_estimator.ipynb`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/notebooks/02_first_estimator.ipynb): vocabulary, size words, baselines and the untrained model, in detail.

Code: [`bow.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/bow.py) · [`baselines.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/baselines.py) · [`metrics.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/metrics.py) · [`mlp.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/mlp.py) · [`from_scratch.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/from_scratch.py) · [`training.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/training.py) · [`estimator.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/estimator.py) · [`train_bow.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/scripts/train_bow.py)

## Test yourself

**1. "Always S" gets 35% accuracy. Why is its macro-F1 only 0.086?**

::: details Answer
Only S gets a non-zero F1 (about 0.51). The other five sizes score 0, and the average over six is about 0.51 / 6.
:::

**2. What should an untrained model's loss be?**

::: details Answer
About `log(6) ≈ 1.79`, because every size gets about 1/6. Much higher means a bug in the setup.
:::

**3. Train loss keeps falling, but validation stopped improving. What's happening?**

::: details Answer
Overfitting: the model is memorising train issues. Training stops and keeps the best validation epoch.
:::

---

**Next:** Module 03 · Tokens and batches (coming soon)
