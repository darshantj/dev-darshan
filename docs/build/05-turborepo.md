# 05 · Turborepo task graph

> Five packages, three checks each. Running fifteen commands by hand, in the right order, every time? No. Running them again when nothing changed? Definitely not.

::: tip TL;DR

- **You build:** `turbo.json` and root scripts like `pnpm verify` that run every package's tasks in dependency order.
- **Remember:** Turborepo hashes each task's inputs. Same hash, same result, so it replays the cached output instead of running again.
- **You end up with:** one command for the whole repo, and a second run that takes milliseconds.

:::

## Where we are

**You are here:** Foundations: 01 Monorepo › 02 TypeScript › 03 Contracts › 04 Lint › **05 Turborepo** › Data › API › Quality › Features

## The problem

`pnpm -r run test` runs every package's tests, but it doesn't know that testing `apps/api` only makes sense once its dependencies type check. It also re-runs everything every time, even if you only changed a README. In a growing repo, "run all the checks" goes from seconds to minutes, and people stop running them.

## The mental model

Turborepo is a **build kitchen with a fridge full of leftovers**. It knows which dishes need which ingredients prepared first (the task graph), and if you order the exact same dish with the exact same ingredients again, it serves it from the fridge instead of cooking (the cache).

Precisely: a [task graph](/concepts/glossary#task-graph) is built from `turbo.json` and the workspace dependencies. Each task gets a hash of its inputs: the package's files, its dependencies' hashes, the task config and selected environment variables. If the hash was seen before, Turborepo replays the saved logs and outputs.

## Key concepts

### `dependsOn` and the `^`

`"dependsOn": ["^typecheck"]` means "before running this task in a package, run `typecheck` in every package **it depends on**". The caret means _dependencies_, not the same package.

### Cache hits and misses

A **cache miss** runs the command and stores the result. A **cache hit** replays it. When every task hits, Turborepo prints `>>> FULL TURBO`.

### Tasks that must never be cached

A dev server never "finishes", so its output can't be cached: `"cache": false` plus `"persistent": true`. Step 13 adds another uncached task, integration tests, whose result depends on a database outside the repo.

## Build it

### 1. Install Turborepo

```bash
pnpm add -D -w turbo
```

### 2. Describe the tasks

```jsonc
// turbo.json (as first committed)
{
  "$schema": "https://turborepo.com/schema.json",
  "tasks": {
    "typecheck": {
      "dependsOn": ["^typecheck"],
    },
    "lint": {},
    "test": {
      "dependsOn": ["^typecheck"],
    },
    "build": {
      "dependsOn": ["^build"],
      "outputs": ["dist/**"],
    },
    "dev": {
      "cache": false,
      "persistent": true,
    },
  },
}
```

- `typecheck` waits for its dependencies' `typecheck`: if `contracts` has a type error, there's no point checking `api`, which imports it.
- `lint` has no dependencies at all. Linting one package never needs another package's result, so all of them run in parallel.
- `test` also waits for dependencies to type check, so a test failure is never really a type error somewhere upstream.
- `build` caches `dist/**`. No package builds anything yet; this is ready for later.
- `dev` is never cached and keeps running.

### 3. Point the root scripts at Turborepo

```jsonc
// package.json (scripts after this step)
"scripts": {
  "typecheck": "turbo run typecheck",
  "lint": "turbo run lint",
  "test": "turbo run test",
  "build": "turbo run build",
  "dev": "turbo run dev",
  "verify": "turbo run lint typecheck test",
  "format": "prettier --write .",
  "format:check": "prettier --check ."
}
```

`verify` is the one to remember: it's "everything CI checks, except formatting" (Step 12).

### 4. Ignore the local cache

```text
# .gitignore (added)
.turbo
```

Here's the graph for `apps/api`'s tests once all the packages exist:

```mermaid
flowchart LR
  ct[contracts#typecheck] -->|^typecheck| pt[platform#typecheck]
  ct -->|^typecheck| at[api#test]
  pt -->|^typecheck| at
  dt[db#typecheck] -->|^typecheck| at
  al[api#lint] ~~~ at
```

_Notice: `api#test` waits for the type checks of everything it imports. `api#lint` has no arrows at all, so it can run at any time._

And this is how each task decides whether to run:

```mermaid
flowchart LR
  inputs[Package files + deps' hashes + task config + env vars] -->|hash| key{Seen this hash?}
  key -->|yes| hit[Replay logs and outputs]
  key -->|no| run[Run the command]
  run -->|save| cache[(.turbo cache)]
```

_Notice: the hash includes the dependencies' hashes, so changing `contracts` invalidates the tasks that depend on it._

## Check it works

```bash
pnpm verify
```

```text
 Tasks:    12 successful, 12 total
Cached:    0 cached, 12 total
  Time:    2.411s
```

Run it again without changing anything:

```text
 Tasks:    12 successful, 12 total
Cached:    12 cached, 12 total
  Time:    5ms >>> FULL TURBO
```

(These numbers are from the repo as it is today, with all five packages. At this step, with only `contracts`, you'll see fewer tasks.)

**Break it on purpose:** add a comment to `packages/contracts/src/errors.ts` and run `pnpm verify` again. Only some tasks miss:

```text
@dev-darshan/contracts:lint: cache miss
@dev-darshan/contracts:typecheck: cache miss
@dev-darshan/contracts:test: cache miss
@dev-darshan/platform:typecheck: cache miss
@dev-darshan/platform:test: cache miss
@dev-darshan/api:typecheck: cache miss
@dev-darshan/api:test: cache miss
@dev-darshan/api:lint: cache hit
@dev-darshan/db:typecheck: cache hit
```

`api` and `platform` type checks re-run because they depend on `contracts`. Their `lint` doesn't, because `lint` has no `dependsOn`. Undo the comment and you're back to `FULL TURBO`.

To see the plan without running anything, use `pnpm turbo run test --dry`.

## Why this approach (and the alternatives)

Turborepo adds ordering and caching to the scripts you already have, with one small config file. It doesn't change how packages are structured or require plugins.

| Option                     | Good at                                 | Weak at                               | Pick it when                                     |
| -------------------------- | --------------------------------------- | ------------------------------------- | ------------------------------------------------ |
| ✅ Turborepo               | Simple config, local and remote caching | Fewer features than Nx                | You want caching on top of plain package scripts |
| Nx                         | Generators, fine-grained graph, plugins | More to learn and configure           | Large repos with many teams                      |
| `pnpm -r run <task>`       | Built into pnpm, nothing to add         | No caching; ordering is limited       | Very small repos                                 |
| A Makefile or shell script | Total control                           | You maintain the ordering and caching | Non-JavaScript tooling dominates                 |

## Common mistakes

::: warning Turborepo hangs at "Corepack is about to download pnpm"
**Cause:** the pnpm version in `packageManager` isn't installed locally, and Corepack is waiting for you to answer a prompt.
**Fix:** match the installed version, or run `corepack install`. In CI, set `COREPACK_ENABLE_DOWNLOAD_PROMPT=0` so it never waits (Step 12 does this).
:::

::: warning A task runs in some packages but not others
**Symptom:** `pnpm test` skips a package completely.
**Cause:** Turborepo only runs a task in packages that define that script. `packages/db` has no `test` script, for example.
**Fix:** add the script to the package's `package.json` if it should run there.
:::

::: info Foreshadowing: environment variables
Turborepo only passes a task the environment variables it's told about. That's why `turbo.json` later gets `"passThroughEnv": ["DATABASE_URL"]`, and why leaving it out broke CI for us. Step 13 tells that story.
:::

## Test yourself

**1. What's the difference between `"dependsOn": ["typecheck"]` and `["^typecheck"]`?**

::: details Answer
Without the caret: run `typecheck` in the **same** package first. With it: run `typecheck` in every package this one **depends on** first.
:::

**2. You edit a Markdown file in `packages/platform`. Which tasks miss the cache?**

::: details Answer
All of `platform`'s tasks, because by default every file in the package is an input. Then the tasks in packages that depend on `platform` with `^typecheck` (here, `apps/api`'s `typecheck` and `test`). You could narrow a task's `inputs` in `turbo.json` to avoid this.
:::

**3. Why is `dev` marked `persistent`?**

::: details Answer
It never exits. Turborepo needs to know so it doesn't wait for it to finish, and so nothing else depends on it finishing.
:::

## 🧪 Build it yourself: copy this prompt

Swap the placeholders, change the tools if you prefer, and ask "why?" whenever something isn't obvious.

```text
My pnpm monorepo <your-app-name> has packages with typecheck, lint and test scripts (tsc --noEmit, eslint ., vitest run). Prettier and ESLint are configured at the root.

Add Turborepo 2.x:
- turbo.json with tasks: typecheck (dependsOn ^typecheck), lint (no deps), test (dependsOn ^typecheck), build (dependsOn ^build, outputs dist/**), dev (no cache, persistent)
- Root scripts that call turbo: typecheck, lint, test, build, dev, and verify = lint + typecheck + test
- Add .turbo to .gitignore

Teach while you build: explain what the caret in dependsOn means, how the cache hash is computed, and why dev is never cached. Draw the task graph for one package's test as a Mermaid diagram. End with a short table comparing Turborepo, Nx and pnpm -r.

Give me verification commands that show a cache miss then FULL TURBO, plus one "break it on purpose" experiment that shows which tasks re-run after editing a shared package.

Work in small steps and wait for me to say "continue" after each one.

Suggested commit message: chore: add Turborepo task pipeline
```

## Commit

```text
chore: add Turborepo task pipeline
```

---

**Next:** 06 · Postgres 18 in Docker (coming in the next batch)
