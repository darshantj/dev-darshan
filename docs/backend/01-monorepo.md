# 01 · Monorepo with pnpm

> An API, a gateway and the code they share. Put them in separate repos and you'll spend your life syncing versions. Put them in one folder with no structure and you'll get chaos. A monorepo is the middle path.

::: tip TL;DR

- **You build:** an empty repo that pnpm treats as a workspace, with Node and pnpm versions pinned for everyone.
- **Remember:** a monorepo is one repo with many packages that can depend on each other like they came from npm.
- **You end up with:** `package.json`, `pnpm-workspace.yaml` and `.nvmrc`, ready for the first package.

:::

## Where we are

**You are here:** **Foundations: 01 Monorepo** › 02 TypeScript › 03 Contracts › 04 Lint › 05 Turborepo › Data › API › Quality › Features

## The problem

This backend will have an API and a gateway in front of it. Both need to agree on what a request looks like, such as "create a user".

With separate repos, you'd publish a shared package, bump its version, then update every repo that uses it, every time you change one field. Forget one and production breaks in a way no test caught. Meanwhile, if one teammate runs Node 20 with npm and another runs Node 22 with pnpm, "works on my machine" becomes a daily event.

## The mental model

Think of a **monorepo** as a shared kitchen. Every cook (app) has their own station, but the pantry (shared packages) is right there. No ordering ingredients from another building and waiting for delivery.

Precisely: a [monorepo](/backend/glossary#monorepo) is one git repository containing several packages. A [workspace](/backend/glossary#workspace) tool links those packages together locally, so `apps/api` can import `@dev-darshan/contracts` as if it came from npm, but it always gets the current code.

## Key concepts

### pnpm workspaces

`pnpm-workspace.yaml` tells pnpm which folders hold packages. pnpm then symlinks them into each other's `node_modules` when one depends on another with `"workspace:*"`.

### Strict dependency isolation

pnpm only lets a package import what it declares in its own `package.json`. npm and classic yarn "hoist" everything to the top, so a missing dependency often works by accident on your machine and breaks somewhere else. pnpm makes the mistake fail immediately.

### The `packageManager` field

`"packageManager": "pnpm@10.28.0"` pins the exact pnpm version. Corepack, a tool that ships with Node, reads this field and runs that version, so you, your teammates and CI all use the same one.

### `.nvmrc`

A one-line file naming the Node version. `nvm use` reads it locally; CI reads it too (Step 12).

## Build it

### 1. Install Node with nvm, then enable Corepack

```bash
nvm install 22
nvm use 22
corepack enable
```

Why nvm and not your system package manager? Node installed with `apt` lives in system folders, and `corepack enable` then fails with `EACCES` when it tries to link `pnpm` into `/usr/bin`. With nvm, Node lives in your home folder and Corepack can write wherever it needs to. (This bit us; see Common mistakes.)

### 2. Create the root `package.json`

```jsonc
// package.json (as first committed)
{
  "name": "dev-darshan",
  "private": true,
  "type": "module",
  "packageManager": "pnpm@10.28.0",
  "engines": { "node": ">=22.12" },
}
```

- `"private": true` stops the root from ever being published to npm by accident.
- `"type": "module"` makes every `.js` file an ES module, so `import` works everywhere.
- `"packageManager"` pins pnpm for everyone, CI included.
- `"engines"` documents the minimum Node version. Node 22.12 is the first 22.x release where you can `require()` ES modules without a flag.

### 3. Tell pnpm where the packages live

```yaml
# pnpm-workspace.yaml (as first committed)
packages:
  - apps/*
  - packages/*
```

`apps/` holds things you run (the API, later the web client). `packages/` holds code that's shared. Any folder under these with a `package.json` becomes a workspace package. (The docs site was added later as a third entry, `docs`.)

### 4. Ignore what shouldn't be committed

```text
# .gitignore (as first committed)
node_modules
dist
coverage
.env
```

`.env` is on this list from day one. It will hold your database password soon, and secrets must never reach git.

### 5. Pin the Node version

```text
# .nvmrc
22
```

This file arrived with the next commit, but it belongs here. Anyone who clones the repo runs `nvm use` and gets the right Node.

The packages you'll build over the next steps end up depending on each other like this:

```mermaid
flowchart TB
  api[apps/api] -->|workspace:*| contracts[packages/contracts]
  api -->|workspace:*| platform[packages/platform]
  api -->|workspace:*| db[packages/db]
  platform -->|workspace:*| contracts
```

_Notice: dependencies only point down, from the app to shared packages. A shared package never imports from an app._

## Check it works

```bash
node -v          # v22.x
pnpm -v          # 10.28.0, the version from packageManager
pnpm install     # creates pnpm-lock.yaml
```

Once there are packages (from Step 03 on), list them:

```bash
pnpm ls -r --depth -1
```

```text
dev-darshan /home/you/dev-darshan (PRIVATE)
@dev-darshan/api@0.0.0 …/apps/api (PRIVATE)
@dev-darshan/contracts@0.0.0 …/packages/contracts (PRIVATE)
@dev-darshan/db@0.0.0 …/packages/db (PRIVATE)
@dev-darshan/platform@0.0.0 …/packages/platform (PRIVATE)
```

**Break it on purpose:** change `packageManager` to `pnpm@10.27.0` and run `pnpm -v`. Corepack offers to download that exact version, which proves the field is in charge. Change it back afterwards.

## Why this approach (and the alternatives)

We picked pnpm workspaces plus Turborepo (Step 05) because pnpm's strict isolation catches missing dependencies early, it stores each package version once on disk however many projects use it, and Turborepo adds caching without forcing a framework on us.

| Option                         | Good at                                         | Weak at                                | Pick it when                                       |
| ------------------------------ | ----------------------------------------------- | -------------------------------------- | -------------------------------------------------- |
| ✅ pnpm workspaces + Turborepo | Strict deps, fast installs, simple cached tasks | Turborepo is a second tool to learn    | You want structure without a heavy framework       |
| npm or yarn workspaces         | Nothing extra to install                        | Hoisting can hide missing dependencies | It's a tiny project, or the team already uses them |
| Nx                             | Code generators, deep monorepo tooling          | More concepts and config up front      | A large team wants generators and strict rules     |
| Separate repos                 | Clear ownership, independent releases           | Version syncing, duplicated config     | Teams and release cycles are truly separate        |

## Common mistakes

::: warning `corepack enable` fails with `EACCES` creating a symlink in `/usr/bin`
**Cause:** Node was installed with `apt`, so its folders belong to root and Corepack can't write there.
**Fix:** install Node 22 with nvm, then `corepack enable`. If you'd installed pnpm globally before, remove that copy and run `hash -r` so your shell forgets the old path.
:::

::: warning A package imports something it never declared
**Symptom:** `Cannot find module 'zod'` in one package while another package works fine.
**Cause:** pnpm only lets a package see its own dependencies.
**Fix:** add it to the package that imports it: `pnpm add zod --filter @dev-darshan/contracts`.
:::

## Test yourself

**1. Why is `"private": true` in the root `package.json`?**

::: details Answer
So `npm publish` can never publish the root by accident. The root is a container for the workspace, not a library.
:::

**2. Your teammate gets a different lockfile every time they install. What's the first thing you check?**

::: details Answer
Their pnpm version. If it doesn't match `packageManager`, Corepack probably isn't enabled on their machine, and they're running some other global pnpm.
:::

**3. Why do `apps/` and `packages/` live in separate folders?**

::: details Answer
It makes the direction of dependencies obvious: apps depend on packages, never the other way round. It also lets the workspace config find both with two globs.
:::

## 🧪 Build it yourself: copy this prompt

Swap the placeholders, change the tools if you prefer, and ask "why?" whenever something isn't obvious.

```text
I'm starting a full-stack TypeScript monorepo called <your-app-name>. Nothing exists yet.

Set up the repository root as a pnpm workspace:
- Node 22 installed with nvm (explain why not the OS package manager), plus an .nvmrc
- Corepack enabled, and a "packageManager" field pinning pnpm 10.x
- Root package.json: private, "type": "module", engines.node >=22.12
- pnpm-workspace.yaml with apps/* and packages/*
- A .gitignore that includes node_modules, dist, coverage and .env

Teach while you build:
- Before each file, explain what it's for. After it, give one line of "why" for each important field.
- End with a short table comparing pnpm workspaces with npm/yarn workspaces, Nx and separate repos.

Then give me commands to verify the setup (node, pnpm versions, pnpm install) and one "break it on purpose" experiment that shows packageManager is in control.

Work in small steps. After each step, stop and wait for me to say "continue".

Suggested commit message: chore: init pnpm workspace
```

## Commit

```text
chore: init pnpm workspace
```

---

**Next:** [02 · Shared TypeScript config](./02-typescript)
