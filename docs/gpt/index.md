# GPT from scratch

> I use AI models every day, and I wanted to know what actually happens inside one. So I'm building a small GPT in Python, one idea at a time, and then giving it a real job from my own work: reading a software task and guessing how big it is.

::: tip TL;DR

- **You build:** a small transformer, written from scratch in PyTorch, that predicts a task's effort size (XS, S, M, L or XL).
- **You learn:** tokens, embeddings, self-attention, transformers, pretraining and fine-tuning, and how to tell whether a model is any good.
- **You need:** to be comfortable with JavaScript or TypeScript. No Python or machine-learning experience required. I started with neither.

:::

## Why I'm doing this

Every sprint planning I've sat in has the same moment: someone reads a ticket out loud and the room tries to agree on a number. Sometimes it's quick. Often it isn't. I wanted to know whether a model could learn that instinct from past tickets, and building one myself seemed like the best way to understand how these models work, not just how to call them.

## What we're building

A command that reads a task description and answers with a size:

```text
$ estimate "Add Google OAuth login to the Node API and React app"
→ M  (≈3 story points)  confidence 0.62
```

That's the whole of Phase 1. No chat, no planner, no UI. One narrow job that a small model can actually learn, with a score that tells us whether it worked.

::: info Why so narrow?
A model you train at home on one GPU can't plan a project the way a large chat model can. It _can_ learn one well-defined task from a few thousand examples. Starting narrow means every result can be measured, and every line of code can be explained.
:::

## How it fits together

The same model is trained in two stages:

```mermaid
flowchart LR
  D[Thousands of real<br/>issue descriptions] --> P[1 · Pretrain<br/>predict the next token]
  P -->|a model that knows<br/>how developers write| F[2 · Fine-tune<br/>predict the size]
  L[Issues labelled<br/>with story points] --> F
  F --> E[estimate CLI]
```

1. **Pretrain.** The model reads issue text and learns to guess the next token. By the end it can write issues that sound like a developer wrote them.
2. **Fine-tune.** We add a small classification head on top and train it to predict the size label.

_This two-stage pattern is how large models are trained too, just at a much smaller scale._

## The modules

Each module gets its own page on this site. Links appear as pages are published.

| Module | What you learn                                                          |
| ------ | ----------------------------------------------------------------------- |
| 0      | Setup, Python for JavaScript developers, tensors, PyTorch on the GPU    |
| 1      | The minimum ML theory: logits, softmax, loss, gradients, train/val/test |
| 2      | The dataset: finding, cleaning and splitting labelled issues            |
| 3      | Tokenization, batching, baselines and a bigram model                    |
| 4      | How self-attention works, one version at a time                         |
| 5      | Building and pretraining the transformer                                |
| 6      | Fine-tuning it to predict effort size                                   |
| 7      | Evaluating honestly: macro-F1, confusion matrix, error analysis         |
| 8      | Shipping: the `estimate` CLI, README and model card                     |

## Quizzes along the way

I learn best when I have to answer a question before moving on, so every module has quizzes built in:

- **Checkpoints** in the middle of the module: a few quick questions after each big idea, so you find a gap before you build on it.
- **A five-question quiz** at the end, covering the whole module.

Answers are hidden until you open them. Try each question before you look.

## Timeline

This is the pace I'm working at: about one hour on weekdays and three to four hours at the weekend.

| Week | Modules | You finish with                                             |
| ---- | ------- | ----------------------------------------------------------- |
| 1    | 0, 1    | Python and PyTorch running on the GPU; tensors make sense   |
| 2    | 2       | A clean, split dataset                                      |
| 3    | 3       | A tokenizer, two baselines and a bigram model on issue text |
| 4    | 4       | A self-attention head you can explain line by line          |
| 5    | 5       | A small GPT that writes believable issues                   |
| 6    | 6       | The effort classifier, fine-tuned                           |
| 7    | 7, 8    | A results table against the baselines, and a tagged release |

## Where the code lives

Everything is in one package: [`packages/effort-estimator`](https://github.com/darshantj/dev-darshan/tree/main/packages/effort-estimator). It's a Python package inside the pnpm monorepo.

```text
packages/effort-estimator/
├── package.json          lets pnpm and Turborepo run the Python checks
├── pyproject.toml        Python's package.json
├── src/effort_estimator/ code we keep
├── tests/                pytest tests
├── notebooks/            experiments
└── data/, checkpoints/   datasets and weights (git-ignored)
```

Code samples on these pages are pulled straight from that folder when the site builds, so they always match the repo. Here's the package's `pyproject.toml`, included that way:

<<< @/../packages/effort-estimator/pyproject.toml

## What's on every module page

| Section             | What it gives you                                        |
| ------------------- | -------------------------------------------------------- |
| **TL;DR**           | The module in three lines                                |
| **Where we are**    | Where this module sits in the journey                    |
| **The idea**        | One analogy first, then the precise version              |
| **Key concepts**    | The terms you need, linked to the glossary               |
| **Build it**        | The real code from the package, and why each line exists |
| **Checkpoint**      | A few quick questions after each big idea                |
| **Check it works**  | Commands to run, and one way to break it on purpose      |
| **Common mistakes** | Errors I actually hit, with the fix                      |
| **Test yourself**   | The five-question end-of-module quiz, answers hidden     |
| **Commit**          | The commit message for this module                       |

---

**Next:** Module 0 · Setup and Python for JavaScript developers (coming soon)
