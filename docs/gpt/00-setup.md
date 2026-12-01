# 00 · Setup

> Get a Python package running inside the JavaScript monorepo, with PyTorch using the GPU.

::: tip TL;DR

- `packages/mini-gpt` is a Python package that `pnpm verify` checks like any other package.
- PyTorch for AMD GPUs (ROCm) installs only on the machine with the GPU, never in CI.
- One script proves the GPU works and how fast it is.

:::

## 0.1 · A Python package in a JS monorepo

**Problem:** pnpm and Turborepo don't know Python exists, so nobody would run its tests.

**What we did:** gave the Python package a tiny `package.json` whose scripts call Python tools through `uv`.

**Why:** Turborepo talks to `package.json`; `package.json` runs `pytest` and `ruff`.

**How:**

```json
"scripts": { "test": "uv run pytest", "lint": "uv run ruff check ." }
```

**Result:** `pnpm verify` at the repo root checks TypeScript and Python together.

## 0.2 · PyTorch on an AMD GPU

**Problem:** the PyTorch build for AMD GPUs is several gigabytes, and CI has no GPU.

**What we did:** put PyTorch in its own `gpu` dependency group, installed from PyTorch's ROCm package index.

**Why:** CI never downloads it, and tests that need it skip themselves there.

**How:**

```bash
cd packages/mini-gpt
uv sync --group gpu
```

**Result:** the video's `device="cuda"` code runs unchanged: ROCm builds of PyTorch answer to `"cuda"` too.

## 0.3 · Check the GPU

**Problem:** a wrong install often fails silently: training runs, just on the CPU, 50× slower.

**What we did:** a script that prints what PyTorch can see and times a big matrix multiply.

**Why:** a matrix multiply is what a GPT does most, so its speed predicts training speed.

**How:**

```bash
uv run --group gpu python scripts/check_gpu.py
```

```text
         torch: 2.x.x+rocm…
       backend: rocm
 gpu_available: True
           gpu: AMD Radeon RX 7900 XTX
        matmul: 4096×4096 on cuda in … ms (… TFLOPS)
```

**Result:** <!-- fill in: your TFLOPS --> If `gpu_available` is `False`, see the first gotcha.

## Gotchas

- `gpu_available: False` usually means your user isn't in the `render` and `video` groups: `sudo usermod -aG render,video $USER`, then log out and in.
- Always run GPU code with `uv run --group gpu …`. Plain `uv run` doesn't install PyTorch.
- The first GPU call is slow because kernels compile. Time the second one, as the script does.

## Go deeper

Code: [`device.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/src/mini_gpt/device.py) · [`check_gpu.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/scripts/check_gpu.py) · [`pyproject.toml`](https://github.com/darshantj/dev-darshan/blob/main/packages/mini-gpt/pyproject.toml)

## Test yourself

**1. Why does PyTorch live in a separate `gpu` group?**

::: details Answer
It's several gigabytes and AMD-specific. CI doesn't need it, and the tests that do skip themselves there.
:::

**2. Why does `device="cuda"` work on an AMD card?**

::: details Answer
ROCm builds of PyTorch reuse the `torch.cuda` API, so `"cuda"` means "the GPU" either way.
:::

**3. Why time the second matrix multiply, not the first?**

::: details Answer
The first call also compiles GPU kernels, so it's much slower than normal.
:::

---

**Next:** Module 01 · The data (coming soon)
