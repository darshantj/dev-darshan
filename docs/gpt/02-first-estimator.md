# 02 · Your first estimator

> Before building a GPT, build the simplest model that could possibly work, and measure it honestly. Word counts go in, a size comes out. Whatever it scores becomes the bar the GPT has to clear.

::: tip TL;DR

- **You build:** a complete estimator: issue text → word counts → a small neural network → a size, trained, saved and loaded again.
- **Remember:** a score means nothing without a baseline. Train on the loss, judge by macro-F1, and measure on validation, never on test.
- **You end up with:** `checkpoints/bow-within.pt`, a scoreboard against two baselines, and `est.estimate("...")` answering with a size.

:::

## The problem

A neural network takes a fixed-size list of numbers, and an issue is a string of any length. Even once that's solved, "the model is 38% accurate" says nothing on its own. Is that good? What would guessing score? And while training, how do you know the model is learning the task and not just memorising the training issues?

## The idea

```text
issue text → word counts → MLP → 6 logits → softmax → "M (55%)"
```

**Bag of words** turns any issue into the same number of numbers: one count per vocabulary word. Word order is thrown away. That's a real loss, and it's exactly what attention wins back later. Starting without it means we can _measure_ what order is worth.

**Baselines first:** before training, score models that never read the text. The trained model is only interesting by how much it beats them.

**Training** is a loop: predict a batch, measure how wrong (the loss), work out which way each weight should move (the gradients), nudge every weight a little, and repeat.

## Key concepts

### Vocabulary

The words the model knows: the 5,000 most common in **train**, plus `<unk>` for everything else. Built from train only: building it from val or test would leak their words into training.

### Baseline

A model that doesn't learn from the text. **Majority** always answers the most common size. **Project majority** answers each team's most common size.

### Macro-F1

The F1 score of each size, averaged, so XXL counts as much as S. Our main metric, because "always S" can get decent accuracy but a terrible macro-F1.

### Logits, softmax, cross-entropy

Logits are the model's raw scores, one per size. Softmax turns them into probabilities. Cross-entropy is `-log(probability of the right size)`: 0 when right and sure, large when confidently wrong.

### Gradient and optimizer

The gradient says, for every weight, which direction makes the loss go down. The optimizer (AdamW) takes a small step that way.

### Epoch, overfitting and early stopping

An epoch is one pass over the training data. Overfitting is when train loss keeps falling but validation stops improving: the model is memorising, not learning. Early stopping keeps the epoch with the best validation score.

## Build it

### 1. Text to numbers

```python
TOKEN_RE = re.compile(r"<code>|<url>|<stacktrace>|[a-z0-9]+")

vocab = Vocabulary.build(train["text"].tolist(), min_count=5, max_size=5000)
X = vectorize(texts, vocab)  # (N, 5000) floats: log1p(count of each word)
```

Full file: [`bow.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/bow.py)

- The cleaning placeholders stay single tokens, so "this issue had code" is a feature the model can use.
- `log1p(count)` stops long issues from shouting: 1 → 0.69, 10 → 2.4, 100 → 4.6.
- Ties between equally common words are broken alphabetically, so the same data always gives the same vocabulary.

**What the vocabulary looks like:** 9,857 words appear at least 5 times in train. The top 5,000 cover 92.5% of train tokens, and 10% of val tokens become `<unk>`, mostly IDs, names and new topics like `kafka`. The words that predict size are partly what you'd expect (`implement` and `epic` lean large, `rename` small), but the strongest are **project names**: much of the signal is _which team wrote it_.

### 2. Baselines and metrics

```python
MajorityBaseline().fit(train).predict(val)         # always "S"
ProjectMajorityBaseline().fit(train).predict(val)  # each team's usual size
```

Full files: [`baselines.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/baselines.py) · [`metrics.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/metrics.py)

| Model            | Split  | Macro-F1 | Accuracy | Within-one |
| ---------------- | ------ | -------: | -------: | ---------: |
| Majority         | within |    0.086 |    0.346 |      0.750 |
| Project majority | within |    0.261 |    0.377 |      0.786 |
| Majority         | cross  |    0.119 |    0.558 |      0.938 |
| Project majority | cross  |    0.119 |    0.558 |      0.938 |

Knowing the team alone triples macro-F1 in `within`, without reading a word. **That's the bar.** In `cross`, every val team is new, so project majority falls back to "always S", and the high accuracy there means nothing: 56% of cross val issues are S.

### 3. The network

```python
model = MLP(len(vocab), [64], 6)  # 5,000 → 64 → ReLU → 6 logits
```

Full file: [`mlp.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/mlp.py)

That's 320,454 parameters, 99.9% of them in the first layer: one weight per word per hidden unit. `MLP(len(vocab), [], 6)`, with no hidden layer, is a logistic regression, which is worth training too as a comparison.

Untrained, it's worse than guessing: its random biases favour XL and XXL, so it answers one of those for almost every issue (macro-F1 0.027).

### 4. Logits to loss

```python
shifted = logits - logits.max(dim=-1, keepdim=True).values  # stops exp() overflowing
probs = shifted.exp() / shifted.exp().sum(dim=-1, keepdim=True)
loss = -torch.log(probs[torch.arange(B), targets]).mean()
```

Full file: [`from_scratch.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/from_scratch.py)

Written by hand, then tested against `F.cross_entropy`, with and without class weights. With weights, PyTorch divides by the **sum of the weights used**, not by the batch size. The sanity check: an untrained model's loss should start near `log(6) ≈ 1.79`.

### 5. The training loop

```python
for *inputs, y in iterate_batches(train, batch_size, shuffle=True, generator=g):
    loss = F.cross_entropy(model(*inputs), y, weight=class_weight)
    optimizer.zero_grad(set_to_none=True)  # 1. forget the last batch's gradients
    loss.backward()                        # 2. how does each weight affect the loss?
    nn.utils.clip_grad_norm_(trainable, 1.0)
    optimizer.step()                       # 3. nudge every weight downhill
```

Full file: [`training.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/training.py)

After every epoch it scores val. It keeps a copy of the weights whenever val macro-F1 improves, stops after a few epochs without improvement, and puts the best weights back. Any model that returns logits works with it, including the GPT in Module 6.

### 6. Save, load, predict

```python
est = load_estimator(Path("checkpoints/bow-within.pt"))
est.estimate("Fix typo in the README")  # Prediction(bucket="XS", points=1.0, confidence=…)
```

Full files: [`checkpoint.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/checkpoint.py) · [`estimator.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/estimator.py) · [`train_bow.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/scripts/train_bow.py)

A checkpoint holds everything needed to use the model again: weights, layer sizes, the vocabulary, and the typical story points per size. `estimate` cleans raw text exactly as the training data was cleaned. It's loaded with `weights_only=True`, so a checkpoint from anywhere else can't run code.

## Check it works

```bash
cd packages/effort-estimator
uv run --group gpu pytest
uv run --group gpu python scripts/train_bow.py               # one hidden layer
uv run --group gpu python scripts/train_bow.py --hidden --out checkpoints/bow-within-linear.pt
uv run --group gpu python scripts/train_bow.py --split cross
```

<!-- Fill in from your runs: val scores at the best epoch. -->

| Model                   | Split  | Macro-F1 | Accuracy | Within-one |
| ----------------------- | ------ | -------: | -------: | ---------: |
| Project majority        | within |    0.261 |    0.377 |      0.786 |
| BoW logistic regression | within |          |          |            |
| BoW MLP [64]            | within |          |          |            |
| Project majority        | cross  |    0.119 |    0.558 |      0.938 |
| BoW MLP [64]            | cross  |          |          |            |

**Watch the training log:** train loss keeps falling, while val loss bottoms out after a few epochs and then rises. That's overfitting, live, and the reason early stopping exists.

**Break it on purpose:** in `MLP`, store the layers in a plain Python list instead of `nn.Sequential`. The gradient test fails, because PyTorch can't see the parameters, so training "runs" without learning anything.

## Common mistakes

**Building the vocabulary from all the data.** Words that only appear in val get their own slots: leakage. Fix: `Vocabulary.build(train[...])`, and val unknowns map to `<unk>`.

**Counting tokens instead of issues when looking for size words.** One long issue with a pasted log repeats the same IDs dozens of times and tops every list. Fix: count how many _issues_ mention a word.

**Softmax before `F.cross_entropy`.** It applies softmax itself; doing it twice trains badly without any error. Fix: the model returns logits, and softmax only appears when you want probabilities to show.

**Weighted loss divided by the batch size.** PyTorch divides by the sum of the weights used. Fix: `(w * losses).sum() / w.sum()`, tested against `F.cross_entropy`.

**Judging the model on test.** Every look at test that changes a decision turns it into another validation set. Fix: everything in this module is scored on val; test waits for Module 7.

## Test yourself

**1. "Always S" gets 35% accuracy on within val. Why is its macro-F1 only 0.086?**

::: details Answer
Only S gets a non-zero F1 (about 0.51); the other five sizes are never predicted, so their F1 is 0. The average over six sizes is about 0.51 / 6.
:::

**2. Why is project majority the baseline that matters in `within`?**

::: details Answer
It shows how far knowing the team gets you without reading the task. A model that can't beat it has learned to recognise teams, not to judge tasks.
:::

**3. What should an untrained model's loss be, and why?**

::: details Answer
About `log(6) ≈ 1.79`. Its logits are small and similar, so every size gets about 1/6, and `-log(1/6) = log(6)`. Far above that means it starts out confidently wrong: a bug in the setup.
:::

**4. What are the three steps inside every training batch, in order?**

::: details Answer
`optimizer.zero_grad()` to forget the last batch's gradients, `loss.backward()` to compute new ones, `optimizer.step()` to move the weights. Skip the first and gradients pile up across batches.
:::

**5. Train loss keeps falling, but val macro-F1 stopped improving three epochs ago. What's happening, and what does the training loop do?**

::: details Answer
Overfitting: the model is memorising train issues. The loop stops (early stopping) and restores the weights from the best val epoch.
:::

---

**Next:** Module 03 · Tokens and batches (coming soon)
