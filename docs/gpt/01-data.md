# 01 · The data

> A language model learns only from what it reads. Get the two datasets, and look at them before doing anything else.

::: tip TL;DR

- **TinyStories** teaches the model to write: short stories in simple English.
- **Dolly 15k** teaches it to chat: questions and instructions with human-written answers.
- One script downloads both; another shows how big they are and what they look like.

:::

## 1.1 · Download

**Problem:** we need a lot of text the model can learn to write from, and examples of answering questions.

**What we did:** download two public datasets from the Hugging Face Hub into `data/raw/`.

**Why:** TinyStories was made for training small models: its simple vocabulary lets a model of a few million parameters write coherent stories. Dolly's answers were written by people, not copied from another AI.

**How:**

```bash
cd packages/mini-gpt
uv sync --group gpu
uv run python scripts/download_data.py
```

**Result:** <!-- fill in: download size and time --> `data/raw/` holds the TinyStories parquet files and the Dolly JSONL file. Both are git-ignored.

## 1.2 · Explore TinyStories

**Problem:** you can't make good choices about a model without knowing what it'll read.

**What we did:** counted stories and characters, measured story lengths, and listed every distinct character, as the video does with Shakespeare at 7:52.

**Why:** the number of distinct characters is the video's `vocab_size`. Module 2 starts from it.

**How:**

```bash
uv run python scripts/explore_data.py
```

**Result:** <!-- fill in from explore_data.py: stories, characters, story length, distinct characters -->

## 1.3 · Explore Dolly 15k

**Problem:** chat fine-tuning needs to know how long questions and answers are, and what kinds there are.

**What we did:** loaded every record as a prompt and a response, counted them by category, and held out 5% for validation.

**Why:** some records include a reference text (a paragraph to summarise, say). It goes into the prompt after the instruction, the way you'd paste it into a chat.

**How** (a made-up example of the format):

```text
USER: Summarise this.

      Cats sleep for 12 to 16 hours a day…
ASSISTANT: Cats sleep most of the day.
```

**Result:** <!-- fill in from explore_data.py: pairs, train/val split, categories, lengths -->

## Gotchas

- TinyStories is about 1 GB to download. The script skips files you already have, so re-running is cheap.
- The data folders are git-ignored on purpose: datasets are big and anyone can download them again.
- The validation split is fixed by a seed, so every run compares on the same examples.

## Go deeper

Code: [`data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/src/mini_gpt/data.py) · [`download_data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/scripts/download_data.py) · [`explore_data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/scripts/explore_data.py)

Datasets: [TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories) (CDLA-Sharing-1.0) · [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) (CC BY-SA 3.0)

## Test yourself

**1. Why pretrain on TinyStories rather than Wikipedia?**

::: details Answer
A small model can't learn Wikipedia's huge vocabulary and range of facts. TinyStories uses simple words, so a few million parameters are enough to write coherent text.
:::

**2. What does pretraining teach, and what does chat fine-tuning teach?**

::: details Answer
Pretraining teaches the model to write. Fine-tuning on Dolly teaches it to answer a message and then stop.
:::

**3. Why hold out part of Dolly?**

::: details Answer
To measure how well the chat model does on questions it never trained on.
:::

---

**Next:** [Module 02 · The tokenizer](./02-tokenizer)
