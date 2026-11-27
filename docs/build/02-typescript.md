# 02 · Shared TypeScript config

> Five packages, five `tsconfig.json` files, five slightly different ideas of what "strict" means. One shared base file fixes that before it starts.

::: tip TL;DR

- **You build:** `tsconfig.base.json` at the root, which every package extends in one line.
- **Remember:** `tsc` is only a [type checker](/concepts/glossary#type-checker) here. It never writes JavaScript; other tools run your TypeScript directly.
- **You end up with:** strict type checking that's identical in every package.

:::

## Where we are

**You are here:** Foundations: 01 Monorepo › **02 TypeScript** › 03 Contracts › 04 Lint › 05 Turborepo › Data › API › Quality › Features

## The problem

TypeScript has dozens of compiler options. Copy a `tsconfig.json` into each package and they drift: one package turns off `strict` "just for now", another targets an older JavaScript version, and a bug that one package would catch sails through another.

There's a second, sneakier problem. Classic TypeScript projects compile `.ts` into `.js` in a `dist/` folder and run that. In a monorepo, that means building every shared package before anything can import it, and remembering to rebuild after every change.

## The mental model

The base config is the **house rules on the fridge**. Every room (package) follows them, and a room only writes its own note when it really needs something different.

Precisely: `tsconfig.base.json` holds the shared `compilerOptions`. Each package has a tiny `tsconfig.json` that uses `extends` to inherit them and only adds `include`.

## Key concepts

### `strict` and friends

`strict: true` switches on a family of checks, the most important being that `null` and `undefined` aren't silently allowed everywhere. We add a few more on top; the one you'll notice most is `noUncheckedIndexedAccess`.

### `noEmit`: type check only

With `noEmit`, `tsc` reads your code, reports errors, and writes nothing. Running the code is someone else's job: `tsx` in development and tests, and later Vite for the web client. Both strip the types and run the JavaScript underneath.

### `moduleResolution: "Bundler"`

This tells TypeScript to resolve imports the way modern tools (tsx, Vite, esbuild) do: you can write `import { x } from './generation'` without a `.js` extension, and package `exports` fields are respected.

## Build it

### 1. Write the base config

```jsonc
// tsconfig.base.json
{
  "compilerOptions": {
    "target": "ES2023",
    "lib": ["ES2023"],
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "esModuleInterop": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "skipLibCheck": true,
    "noEmit": true,
    "types": ["node"],
  },
}
```

The lines worth understanding:

- `target`/`lib: ES2023`: Node 22 supports ES2023, so there's no reason to pretend otherwise.
- `noUncheckedIndexedAccess`: `array[0]` has type `T | undefined`, not `T`. It's annoying for a day, then it catches real bugs. You'll see it in Step 14, where `const [user] = await ... .returning()` needs `user!`.
- `noImplicitOverride`: a subclass must write `override` to replace a parent method, so renaming the parent's method can't silently break it.
- `isolatedModules`: guarantees each file can be compiled on its own, which is exactly what tsx and Vite do. Without it, some TypeScript features would type check but break at runtime.
- `skipLibCheck`: don't type check every `.d.ts` file inside `node_modules`. Faster, and errors there aren't yours to fix.
- `noEmit`: check, don't build.
- `types: ["node"]`: load Node's global types (`process`, `Buffer`) and nothing else by accident.

### 2. Install the tools at the root

```bash
pnpm add -D -w typescript @types/node tsx vitest
```

`-w` installs into the workspace root, so every package shares one copy of each tool. When this commit landed, it installed TypeScript 7. That changed one step later, when ESLint didn't support it yet (Step 04).

### 3. Extend it from each package

```jsonc
// packages/contracts/tsconfig.json
{
  "extends": "../../tsconfig.base.json",
  "include": ["src"],
}
```

That's the whole file. Every later package (`platform`, `db`, `apps/api`) has the same two lines.

### 4. Add a `typecheck` script to each package

```jsonc
// packages/contracts/package.json (excerpt)
"scripts": {
  "typecheck": "tsc --noEmit"
}
```

`--noEmit` repeats what the config already says. Belt and braces: even if someone overrides the config, this script never writes files.

## Check it works

```bash
cd packages/contracts
pnpm typecheck
```

No output means no errors.

**Break it on purpose:** create `src/oops.ts` containing `export const n: number = 'one';` and run `pnpm typecheck` again:

```text
src/oops.ts(1,14): error TS2322: Type 'string' is not assignable to type 'number'.
```

Delete the file afterwards.

## Why this approach (and the alternatives)

Running TypeScript directly and using `tsc` only for checking means there's no build step between editing a shared package and using it. That keeps the monorepo simple. We'll add a real build only for things that ship, such as the web client.

| Option                                    | Good at                                 | Weak at                                   | Pick it when                               |
| ----------------------------------------- | --------------------------------------- | ----------------------------------------- | ------------------------------------------ |
| ✅ `tsc --noEmit` + tsx/Vite run the code | No build step, instant feedback         | Type errors don't stop code from running  | Apps and internal packages in a monorepo   |
| `tsc` builds to `dist/`                   | Plain JavaScript output, works anywhere | Rebuild shared packages after each change | You publish libraries to npm               |
| Project references (`tsc -b`)             | Incremental builds across packages      | More config, ordering to manage           | Very large codebases where checks get slow |
| Plain JavaScript + JSDoc types            | No compile step at all                  | Verbose, weaker tooling                   | Small scripts, or a team that avoids TS    |

## Common mistakes

::: warning `tsx` says a module "does not provide an export named CreateGenerationRequest"
**Cause:** the file was empty or not saved yet, so to the runtime it "is not a module". The other errors you see after that are cascades of the first one.
**Fix:** run `pnpm typecheck`, fix the **first** error, and re-run. Most of the rest disappear.
:::

::: warning Code with type errors still runs
**Symptom:** `pnpm exec tsx src/file.ts` runs fine even though `pnpm typecheck` fails.
**Cause:** that's by design: tsx strips types without checking them.
**Fix:** always run `pnpm typecheck` (Step 05 makes this one command for the whole repo, and Step 12 makes CI do it).
:::

## Test yourself

**1. With `noUncheckedIndexedAccess` on, what's the type of `names[0]` when `names` is `string[]`?**

::: details Answer
`string | undefined`. The array might be empty, and TypeScript now makes you handle that.
:::

**2. If `tsc` never produces JavaScript, what actually runs your code?**

::: details Answer
tsx during development and in tests (Vitest uses a similar transform), and later Vite for the web client. They remove the types and run the JavaScript that's left.
:::

**3. Why is `isolatedModules` important when tsx runs your code?**

::: details Answer
tsx compiles one file at a time, without looking at others. `isolatedModules` makes TypeScript reject the few features that need information from other files, so what type checks also runs.
:::

## 🧪 Build it yourself: copy this prompt

Swap the placeholders, change the tools if you prefer, and ask "why?" whenever something isn't obvious.

```text
My pnpm monorepo <your-app-name> exists (root package.json, pnpm-workspace.yaml with apps/* and packages/*, Node 22). No packages yet.

Add a shared TypeScript setup:
- Root devDependencies: typescript 6.x, @types/node 22.x, tsx 4.x, vitest 5.x
- tsconfig.base.json with: target/lib ES2023, module ESNext, moduleResolution Bundler, strict, noUncheckedIndexedAccess, noImplicitOverride, noFallthroughCasesInSwitch, isolatedModules, skipLibCheck, noEmit, types ["node"]
- Explain that tsc is only a type checker here, and tsx runs the code

Teach while you build:
- Explain each compiler option in one line before writing the file.
- Show me a two-line tsconfig.json a package would use to extend the base.
- End with a short table: tsc --noEmit + tsx vs tsc building to dist vs project references.

Give me a command to type check, plus one "break it on purpose" experiment with a type error.

Work in small steps and wait for me to say "continue" after each one.

Suggested commit message: chore: add shared TypeScript config
```

## Commit

This step landed in the same commit as Step 03, together with the first package:

```text
test(contracts): contracts package and add unit tests for CreateGenerationRequest
```

---

**Next:** [03 · Contracts with Zod](./03-contracts)
