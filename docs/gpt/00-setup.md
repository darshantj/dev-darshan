# 00 · Setup, Python and tensors

> Before we can build a GPT, we need three things: Python running inside our JavaScript monorepo, PyTorch talking to the GPU, and enough [tensor](./glossary#tensor) fluency to read Karpathy's code without stopping every line.

::: tip TL;DR

- **You build:** a Python package inside the pnpm monorepo, PyTorch running on an AMD GPU, and the first real project code: size buckets and label encoding.
- **Remember:** a tensor is an n-dimensional array with one [dtype](./glossary#dtype), living on one device. Shapes are everything.
- **You end up with:** `packages/effort-estimator` with tests that run in CI, and a GPU that answers `True`.

:::

## The problem

Every ML tutorial assumes you already know Python and NumPy. If you come from JavaScript, the first ten minutes of Karpathy's video are fine, and then lines like `B, T, C = logits.shape` or `logits[:, -1, :]` stop you cold. You end up learning the language and the ideas at the same time, and both suffer.

There's a second problem: this monorepo is built around pnpm and Turborepo, which don't know Python exists. If the Python code lives outside that system, nobody runs its tests and CI never checks it.

## The idea

**Python inside a monorepo:** think of the Python package as a guest who speaks another language, with an interpreter at the door. The interpreter is a tiny `package.json` whose scripts call Python tools. Turborepo talks to the interpreter, and the interpreter runs `uv`, `pytest` and `ruff`.

**Tensors:** a tensor is a spreadsheet that can have any number of dimensions. Precisely, it is an n-dimensional array where every element has the same type (`dtype`), stored in one block of memory, on one `device` (CPU or GPU).

## Key concepts

### uv and the [virtual environment](./glossary#virtual-environment)

`uv` is Python's npm and nvm in one. `.venv/` is a private copy of Python with its own packages, Python's `node_modules`. `pyproject.toml` is Python's `package.json`, and `uv.lock` is its lockfile.

### Dependency groups

Like `devDependencies`, but you can have as many as you like. We use `dev` (pytest and ruff, installed everywhere) and `gpu` (PyTorch, only on the machine with the GPU). CI never downloads the multi-gigabyte [ROCm](./glossary#rocm) build.

### ROCm

AMD's version of NVIDIA's CUDA. The ROCm build of PyTorch reuses the `torch.cuda` API, so `device="cuda"` runs on an AMD card and Karpathy's code works unchanged.

### Shape, dtype, device

Every tensor carries all three. Most errors you will see are one of them being wrong: shapes that don't line up, `long` where `float` was expected, or one tensor on the CPU and another on the GPU.

### (B, T, C)

The shape you'll see more than any other. **B**atch: how many examples at once. **T**ime: positions in the text. **C**hannels: the numbers describing each token.

### [Broadcasting](./glossary#broadcasting)

When shapes differ, PyTorch lines them up **from the right**. Each pair of dimensions must be equal, or one of them must be 1, which gets stretched to fit.

## Build it

### 1. A Python package

```json
"scripts": {
  "lint": "uv run ruff check . && uv run ruff format --check .",
  "test": "uv run pytest"
}
```

Full file: [`package.json`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/package.json)

`uv run` creates the virtual environment if it's missing, installs what the lockfile says, then runs the command. So `pnpm verify` at the repo root now checks Python too.

```toml
[dependency-groups]
dev = ["pytest>=8", "ruff>=0.8"]
gpu = ["torch"]

[[tool.uv.index]]
name = "pytorch-rocm"
url = "https://download.pytorch.org/whl/rocm10.0"
```

Full file: [`pyproject.toml`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/pyproject.toml)

- `[dependency-groups]` splits tools (`dev`) from the GPU-only PyTorch (`gpu`).
- `[[tool.uv.index]]` points torch at PyTorch's ROCm package index, like a scoped registry in `.npmrc`.
- `environments` limits the lockfile to Linux, because ROCm builds only exist there.

### 2. Story points to size buckets

The model will predict a **size**, not an exact number of story points. Teams disagree about 5 versus 8 points, but they mostly agree on "medium" versus "large". So we group the points into buckets:

```python
BUCKETS = [(1, "XS"), (3, "S"), (5, "M"), (8, "L"), (13, "XL")]  # (upper limit, label)

points_to_bucket(3)  # "S"
points_to_bucket(8.5)  # "XL": fractions round up to the next bucket
points_to_bucket(40)  # "XXL": anything above 13
points_to_bucket(None)  # None: no estimate, so no label
```

Full file: [`buckets.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/buckets.py)

The order of `BUCKET_LABELS` matters: it becomes the class IDs the model predicts (0 = XS, 1 = S, …).

### 3. Labels to tensors

Models only understand numbers. `encode_labels` turns `"M"` into `2`. `class_weights` gives rare sizes a bigger say in the loss, so the model can't score well by always guessing the most common size.

```python
encode_labels(["S", "XS", "L"])  # tensor([1, 0, 3]), dtype torch.long

class_weights({"XS": 1, "S": 3})
# tensor([0.6667, 0.2222, 0., 0., 0., 0.]): the rarer XS gets the bigger weight
```

Full file: [`labels.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/src/effort_estimator/labels.py)

### 4. Tests that run where torch exists

The tests start with `pytest.importorskip("torch")`. On your machine they run; in CI, where torch isn't installed, the file is skipped instead of failing.

```python
torch = pytest.importorskip(
    "torch"
)  # skips the file when torch isn't installed (as in CI)


def test_encode_labels_docstring_example():
    assert encode_labels(["S", "XS", "L"]).tolist() == [1, 0, 3]
```

Full file: [`test_labels.py`](https://github.com/darshantj/dev-darshan/blob/main/packages/effort-estimator/tests/test_labels.py)

## Check it works

```bash
cd packages/effort-estimator
uv sync --group gpu
uv run --group gpu python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
uv run --group gpu pytest
cd - && pnpm verify
```

You should see `True` and your GPU's name, then every test passing.

**Break it on purpose:** in `points_to_bucket`, remove `math.isnan(points)` and run the tests. The NaN case now lands in `XXL`. (If no test fails, that's the lesson: add one.)

## Common mistakes

**`NaN` silently becoming `XXL`.** pandas stores a missing number as `NaN`, and every comparison with `NaN` is `False`, so it fell through every `<=` check to the last bucket. Fix: `math.isnan(points)` returns `None`, and a test locks the fix in.

**`ruff` failing in CI but not in the editor.** Imports weren't sorted and the test file wasn't formatted. Fix: `uv run ruff check --fix . && uv run ruff format .`, and turn on format-on-save with the Ruff VS Code extension.

**PyPI's empty `rocm` package.** With `explicit = true`, torch's ROCm runtime packages were looked up on PyPI, which only has a placeholder named `rocm`. Fix: `explicit = false`. The catch: other packages can now come from PyTorch's index too, so check `uv.lock` after adding dependencies.

**`torch.cuda.is_available()` returns `False`.** Your user isn't in the `render` and `video` groups. Fix: `sudo usermod -aG render,video $USER`, then log out and back in.

## Test yourself

**1. What is the shape of `torch.arange(12).view(2, -1)`?**

::: details Answer
`(2, 6)`. `-1` means "work it out": 12 elements in 2 rows gives 6 columns.
:::

**2. Which fails: `(3, 4) + (4,)` or `(3, 4) + (3,)`?**

::: details Answer
`(3, 4) + (3,)`. Shapes line up from the right, so 3 is compared with 4. They aren't equal and neither is 1.
:::

**3. Why do token IDs and labels use `torch.long` and not `float32`?**

::: details Answer
They're used as indexes: into an embedding table, or to pick the correct class in the loss. Indexes must be integers.
:::

**4. Why does calling `model(x)` run `forward()`?**

::: details Answer
Calling an object runs its `__call__` method. `nn.Module.__call__` does some bookkeeping, then calls your `forward()`.
:::

**5. Why is PyTorch in a separate `gpu` dependency group?**

::: details Answer
The ROCm build is several gigabytes and only works on Linux with an AMD GPU. CI doesn't need it yet, and the torch tests skip themselves there.
:::

---

**Next:** [Module 01 · The dataset](./01-dataset)
