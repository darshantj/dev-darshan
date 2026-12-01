# Glossary

> The terms the GPT from scratch guide uses, in one or two lines.

::: info Work in progress
This page fills up as modules are written. Terms are grouped by the module where you first meet them.
:::

## 00 · Setup

### PyTorch

The Python library we build the model with: tensors, automatic gradients and GPU support.

### Tensor

An n-dimensional array where every element has the same type, stored on one device (CPU or GPU).

### ROCm

AMD's platform for running GPU code, the equivalent of NVIDIA's CUDA. PyTorch's ROCm build still uses the `torch.cuda` API.

### Virtual environment

A private copy of Python with its own packages, kept in `.venv/`. Python's version of `node_modules`.

### Dependency group

A named set of extra packages, like `devDependencies`. We use `dev` for tools and `gpu` for PyTorch.

## 01 · The data

### Pretraining

The first training stage: the model reads lots of text and learns to predict the next token. This is where it learns to write.

### Fine-tuning

Further training on a smaller, targeted dataset, here conversations, to change how the model behaves.

### Validation set

Examples held out from training, used only to measure how well the model does on text it hasn't seen.

### Parquet

A compact, column-based file format. TinyStories is shipped as Parquet files.

### JSONL

A text file with one JSON object per line. Dolly 15k is one JSONL file.

## 02 · The tokenizer

### Token

The unit a model reads and writes: here, a byte, a merged chunk of text, or a special token. Each has an integer ID.

### Tokenizer

Turns text into token IDs (encode) and back (decode).

### BPE (byte-pair encoding)

A tokenizer trained by repeatedly merging the most frequent neighbouring pair of tokens into a new token.

### Vocabulary size

How many different token IDs exist: 4,096 here. The model's input and output layers have one row per token.

### Special token

A token with a job, like marking the end of a story or the start of a reply. Never produced by merging.
