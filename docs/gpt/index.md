# GPT from scratch

> I use ChatGPT every day, and I wanted to know what actually happens inside one. So I'm building my own, small enough to train on one home GPU, following Andrej Karpathy's video one idea at a time.

::: tip TL;DR

- **You build:** a tokenizer, a GPT trained on simple stories, a chat version that answers in turns, and an API to talk to it.
- **You learn:** tokens, embeddings, self-attention, transformers, pretraining and chat fine-tuning.
- **You need:** to be comfortable with JavaScript or TypeScript. No Python or machine-learning experience required.

:::

## What we're building

```text
POST /v1/chat
{ "messages": [{ "role": "user", "content": "Tell me a story about a dog." }] }

→ "Once upon a time, there was a little dog named Max. Max loved to play in the park…"
```

It's a real GPT, the same architecture as the one in the video, trained in two stages, exactly like ChatGPT, just millions of times smaller:

```mermaid
flowchart LR
  S[TinyStories<br/>simple English stories] --> P[1 · Pretrain<br/>predict the next token]
  P -->|a model that can write| F[2 · Chat fine-tune<br/>answer, then stop]
  D[Dolly 15k<br/>questions and answers] --> F
  F --> A[API]
```

::: warning Set your expectations
A model this size learns to write fluent, simple English and to answer in turns. It won't know facts the way ChatGPT does: that takes billions of parameters and most of the internet. The point is to understand every piece.
:::

## The modules

Each module adds working code to the repo and a short page here. Links appear as pages are published.

| Module | What you build                                               | Watch (Karpathy) |
| ------ | ------------------------------------------------------------ | ---------------- |
| 0      | Setup: the Python package, PyTorch on the GPU                | 0:00–7:52        |
| 1      | The data: TinyStories and Dolly 15k, downloaded and explored | 7:52–9:28        |
| 2      | A BPE tokenizer, trained from scratch                        | 9:28–14:27       |
| 3      | Batches and the bigram model: the simplest language model    | 14:27–42:13      |
| 4      | Self-attention                                               | 42:13–1:19:11    |
| 5      | The GPT, pretrained on TinyStories                           | 1:19:11–1:46:22  |
| 6      | Generating text: temperature, top-k and a CLI                | 1:37:49 onwards  |
| 7      | Chat fine-tuning on Dolly 15k                                | 1:48:53–1:54:32  |
| 8      | The API: a FastAPI app serving the model                     | —                |

Two parts go beyond the video: a **BPE tokenizer** (the video uses one token per character) and **chat fine-tuning** (the video explains it but doesn't build it).

## How each page works

Every lesson is five short answers, with one small example:

- **Problem:** what goes wrong without it.
- **What we did:** the step, in one sentence.
- **Why:** the reason for this choice.
- **How:** a small example, not a wall of code.
- **Result:** what it achieved, with a number where there is one.

Every page ends with a few quick questions. Answers are hidden until you open them.

## Where the code lives

```text
packages/mini-gpt/        the model, tokenizer, training and chat (Python)
├── src/mini_gpt/         code we keep
├── scripts/              one script per step: download, prepare, train, chat
├── tests/                pytest tests
└── data/, checkpoints/   datasets and trained weights (git-ignored)

apps/mini-gpt-api/        the HTTP API (Python, FastAPI): Module 8
```

## The data

| Dataset                                                                      | Used for         | Licence          |
| ---------------------------------------------------------------------------- | ---------------- | ---------------- |
| [TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories)        | pretraining      | CDLA-Sharing-1.0 |
| [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) | chat fine-tuning | CC BY-SA 3.0     |

---

**Next:** [Module 0 · Setup](./00-setup)
