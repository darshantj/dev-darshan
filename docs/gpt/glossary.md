# Glossary

> The terms the GPT from scratch guide uses, in one or two lines.

::: info Work in progress
This page fills up as modules are written. Terms are grouped by the module where you first meet them.
:::

## 00 · Setup

### Tensor

An n-dimensional array where every element has the same type, stored on one device (CPU or GPU).

### dtype

The type of every element in a tensor. Token IDs and labels use `torch.long`; anything you do maths on uses `float32`.

### Broadcasting

How PyTorch combines tensors of different shapes: line them up from the right; each pair must be equal or one of them must be 1.

### ROCm

AMD's platform for running GPU code, the equivalent of NVIDIA's CUDA. PyTorch's ROCm build still uses the `torch.cuda` API.

### Virtual environment

A private copy of Python with its own packages, kept in `.venv/`. Python's version of `node_modules`.

## 01 · The dataset

### DataFrame

pandas' table type. You work on whole columns at once instead of looping over rows.

### Data leakage

When the model sees information during training that it couldn't have in real use. It inflates the score without making the model better.

### Train, validation and test sets

Train is what the model learns from. Validation is for comparing models and settings. Test is used once, at the end, for the final score.

### Distribution drift

When the data changes over time. Here, newer issues tend to get smaller estimates than older ones.

### Label noise

Inconsistent or wrong labels in the training data, such as the same task getting two different estimates.

### Parquet

A columnar file format that keeps column types and is much smaller and faster than CSV.

## 02 · Your first estimator

### Bag of words

Turning a text into one count per vocabulary word. Word order is lost.

### Vocabulary

The tokens a model knows, each with an ID. Built from train only; everything else becomes `<unk>`.

### Baseline

A simple model that doesn't learn from the input, such as "always the most common size". A real model is only as good as its margin over the baselines.

### Macro-F1

The F1 score of each class, averaged so every class counts equally. Our main metric.

### Logits

A model's raw scores, one per class. Any real number; bigger means more likely.

### Softmax

Turns logits into probabilities: `exp` each one, then divide by the sum.

### Cross-entropy

The loss for classification: `-log(probability of the correct class)`.

### Gradient

For every weight, the direction and size of change that would lower the loss.

### Optimizer

The algorithm that updates the weights from the gradients. We use AdamW.

### Epoch

One full pass over the training data.

### Overfitting

When the model keeps improving on train but stops improving, or gets worse, on validation.

### Early stopping

Stopping training when validation stops improving, and keeping the best epoch's weights.

### Checkpoint

A saved model: its weights plus everything needed to use it again.
