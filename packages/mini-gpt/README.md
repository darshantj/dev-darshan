# mini-gpt

A small ChatGPT built from scratch, following Andrej Karpathy's
[Let's build GPT](https://www.youtube.com/watch?v=kCc8FmEb1nY): a BPE tokenizer, a GPT
pretrained on [TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories), then
fine-tuned for chat on [Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k).

This is a Python package inside a pnpm monorepo. pnpm and Turborepo only see `package.json`,
which runs the Python tools through [uv](https://docs.astral.sh/uv/).

## Quick start

```bash
cd packages/mini-gpt
uv sync --group gpu                              # PyTorch for AMD GPUs (ROCm)
uv run --group gpu python scripts/check_gpu.py   # does PyTorch see the GPU?
uv run --group gpu pytest
```

## Docs

The step-by-step guide lives in the docs site under **GPT from scratch** (`docs/gpt/`).
