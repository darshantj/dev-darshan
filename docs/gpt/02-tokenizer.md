# 02 · The tokenizer

> A model reads numbers, not text. The tokenizer decides what one number stands for: a character, or a whole chunk of a word.

::: tip TL;DR

- The video gives every **character** its own number. We train a **BPE** tokenizer instead, which gives common chunks like `" the"` or `"ing"` their own number.
- Same text, a few times fewer tokens, so the model sees more of a story at once.
- Every story becomes token IDs in one long stream per split: `train.bin` and `val.bin`.

:::

## 2.1 · Characters or chunks?

**Problem:** the model reads a fixed number of tokens at a time (256 in our GPT). With one token per character, that's only a few sentences of a story.

**What we did:** compared the video's character-level approach with BPE on the same validation stories.

**Why:** fewer tokens per story means the model sees more context, and each prediction is a bigger step.

**How:**

```text
characters: O|n|c|e| |u|p|o|n| |a| |t|i|m|e|,| |L|i|l|y| …
BPE:        Once| upon| a| time|,| Lily| …
```

**Result:** <!-- fill in from train_tokenizer.py: characters per token, median story length in tokens vs characters -->

## 2.2 · Learning the chunks (BPE)

**Problem:** which chunks deserve their own number? Nobody writes that list by hand.

**What we did:** start from the 256 possible bytes, then repeatedly merge the most frequent neighbouring pair into a new token, 3,836 times.

**Why:** frequent chunks get merged first, so common words end up as one token while rare words still work, as several smaller pieces.

**How:**

```text
"the cat" → t|h|e| |c|a|t
merge (t, h) → th|e| |c|a|t
merge (th, e) → the| |c|a|t
… a few thousand merges later: the| cat
```

**Result:** <!-- fill in from train_tokenizer.py: training time, first and last merges -->

## 2.3 · Special tokens

**Problem:** the model needs to know where one story ends, and later, where a chat message starts and stops.

**What we did:** reserved four tokens that merging can never produce: `<|endoftext|>`, `<|user|>`, `<|assistant|>` and `<|end|>`.

**Why:** a special token is one unambiguous number. Plain text like `"<|end|>"` typed by a user is encoded as ordinary characters, so it can't fake one.

**How:**

```python
tok.encode("<|user|>hi<|end|>")   # → [4093, …, 4095]: one ID each for the markers
```

**Result:** 4,092 learned tokens + 4 special tokens = a vocabulary of 4,096.

## 2.4 · Encode everything

**Problem:** training reads millions of tokens; tokenizing on the fly would be far too slow.

**What we did:** encoded every story once, each followed by `<|endoftext|>`, into one long stream per split, saved as 2-byte integers.

**Why:** the video does the same with Shakespeare (`data = torch.tensor(encode(text))`, then a train/val split). TinyStories already comes with its own validation split.

**How:**

```bash
uv run python scripts/train_tokenizer.py   # data/processed/tokenizer.json
uv run python scripts/tokenize_data.py     # data/processed/train.bin, val.bin
```

**Result:** <!-- fill in from tokenize_data.py: tokens and MB per split, time -->

## Gotchas

- The tokenizer learns from **train stories only**, like everything that learns.
- Decoding a single token can show `�`: it may be half of a multi-byte character, like part of an emoji. Whole sequences always decode correctly.
- Changing the tokenizer changes every token ID, so `train.bin` and `val.bin` must be rebuilt after it.

## Go deeper

Code: [`bpe.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/src/mini_gpt/bpe.py) · [`train_tokenizer.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/scripts/train_tokenizer.py) · [`tokenize_data.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/scripts/tokenize_data.py)

## Test yourself

**1. Why does BPE give the model more context than characters?**

::: details Answer
Each token covers several characters, so the same 256-token window holds several times more of the story.
:::

**2. Which pair does BPE merge first?**

::: details Answer
The most frequent pair of neighbouring tokens in the training text.
:::

**3. Why can't a user fake `<|end|>` by typing it?**

::: details Answer
User text is encoded as ordinary text, so the typed string becomes several normal tokens, never the special token's ID.
:::

---

**Next:** Module 03 · Batches and the bigram model (coming soon)
