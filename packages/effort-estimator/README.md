# effort-estimator

A small transformer, written and trained from scratch, that reads a task description and predicts its effort size (XS, S, M, L or XL).

```text
$ estimate "Add Google OAuth login to the Node API and React app"
→ M  (≈3 story points)  confidence 0.62
```

This is a Python package inside a pnpm monorepo. pnpm and Turborepo only see `package.json`, which runs the Python tools through [uv](https://docs.astral.sh/uv/).

## Quick start

```bash
cd packages/effort-estimator
uv sync          # creates .venv and installs the package plus dev tools
uv run pytest    # unit tests
uv run ruff check .
```

From the repo root, `pnpm verify` runs these together with the TypeScript checks.

## Layout

```text
src/effort_estimator/   code we keep
tests/                  pytest tests
notebooks/              experiments (not linted)
data/, checkpoints/     datasets and weights (git-ignored)
```

## Docs

The step-by-step guide lives in the docs site under **GPT from scratch** (`docs/gpt/`).
