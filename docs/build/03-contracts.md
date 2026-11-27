# 03 · Contracts with Zod

> TypeScript types vanish the moment your code runs. So who checks the JSON a stranger just POSTed to your API? A schema does, and with Zod, the same schema gives you the type too.

::: tip TL;DR

- **You build:** `packages/contracts`, the first workspace package, holding Zod schemas for the API's requests.
- **Remember:** one Zod [schema](/concepts/glossary#schema) gives you runtime validation _and_ the TypeScript type, so they can never disagree.
- **You end up with:** `CreateGenerationRequest`, with defaults, limits and four unit tests.

:::

## Where we are

**You are here:** Foundations: 01 Monorepo › 02 TypeScript › **03 Contracts** › 04 Lint › 05 Turborepo › Data › API › Quality › Features

## The problem

Say the API declares `type Request = { prompt: string; guidance: number }`. A client sends `{ "prompt": "", "guidance": "lots" }`. TypeScript can't stop it: types are erased at runtime, and the data came from the network, not from your code. Your handler happily passes `"lots"` to the image model.

So you write validation by hand, and now you have the type in one place and the checks in another. Add a field to one, forget the other, and they drift apart.

## The mental model

A contract is a **customs checkpoint with a printed rulebook**. Everything crossing the border (the API boundary) gets checked against the rulebook. And since both the API and the web client read the same printed rulebook, they always agree on the rules.

Precisely: a Zod schema is a runtime object that validates unknown data. `z.infer` derives a TypeScript type from it. The schemas live in a shared package so every app imports the same ones.

## Key concepts

### One schema, two outputs

`CreateGenerationRequest.safeParse(data)` checks data at runtime. `z.infer<typeof CreateGenerationRequest>` is the TypeScript type. Change the schema and both change.

### Input vs output types

Defaults make these differ. A client may leave out `guidance` (input), but after parsing it's always a number (output). `z.input<>` is what a client may send; `z.infer<>` is what your server works with.

### `safeParse` at boundaries

`parse()` throws on bad data. `safeParse()` returns `{ success, data, error }` instead, so you decide what to do: usually, turn it into a clean 422 response (Step 09 wraps this as `parseOrThrow`).

### `as const` for enums

`['crimson', 'amber', ...] as const` makes TypeScript keep the exact strings instead of widening to `string[]`, so `z.enum(PALETTE)` knows the precise set of allowed values.

## Build it

### 1. Create the package

```jsonc
// packages/contracts/package.json (as first committed)
{
  "name": "@dev-darshan/contracts",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "exports": {
    ".": "./src/index.ts",
  },
  "scripts": {
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
  },
  "dependencies": {
    "zod": "^4.6.7",
  },
}
```

`"exports": { ".": "./src/index.ts" }` points straight at the TypeScript source. There's no build step (Step 02): whoever imports the package runs the `.ts` file directly. The scope `@dev-darshan/` keeps internal packages from ever clashing with names on npm.

### 2. Write the schema

```ts
// packages/contracts/src/generation.ts
import { z } from 'zod';

export const PALETTE = ['crimson', 'amber', 'lime', 'teal', 'azure', 'violet', 'rose'] as const;
export const ColorId = z.enum(PALETTE);

export const AspectRatio = z.enum(['1:1', '4:3', '3:4', '16:9', '9:16']);

export const CreateGenerationRequest = z.object({
  prompt: z.string().trim().min(1).max(1000),
  negativePrompt: z.string().trim().max(500).default(''),
  color: ColorId.nullable().default(null),
  aspectRatio: AspectRatio.default('1:1'),
  guidance: z.number().min(1).max(20).multipleOf(0.5).default(7),
  seed: z.number().int().min(0).max(4_294_967_295).optional(),
});

// What a client may send (defaults not yet applied)
export type CreateGenerationInput = z.input<typeof CreateGenerationRequest>;
// What the server works with after parse() (defaults filled in)
export type CreateGenerationRequest = z.infer<typeof CreateGenerationRequest>;
```

- `.trim().min(1)` runs in order: `"   "` becomes `""` and then fails, so whitespace-only prompts are rejected.
- `.default(...)` means a client only has to send `prompt`. Everything else gets a sensible value.
- `seed` is `.optional()` with no default: no seed means "pick a random one", which is different from any particular number. Its maximum is the largest 32-bit unsigned integer.
- The schema and the type share a name. TypeScript keeps values and types in separate namespaces, so `CreateGenerationRequest` is the schema in code and the type in annotations.

```ts
// packages/contracts/src/index.ts (at this step)
export * from './generation';
```

### 3. Test it

```ts
// packages/contracts/src/generation.test.ts
import { describe, expect, it } from 'vitest';
import { CreateGenerationRequest } from './generation';

describe('CreateGenerationRequest', () => {
  it('fills in defaults for everything except the prompt', () => {
    // Arrange
    const input = { prompt: '  a lighthouse at dusk  ' };

    // Act
    const result = CreateGenerationRequest.parse(input);

    // Assert
    expect(result).toEqual({
      prompt: 'a lighthouse at dusk',
      negativePrompt: '',
      color: null,
      aspectRatio: '1:1',
      guidance: 7,
    });
  });

  it('rejects an empty prompt', () => {
    const result = CreateGenerationRequest.safeParse({ prompt: '   ' });
    expect(result.success).toBe(false);
  });

  // ... plus: guidance not a multiple of 0.5, and a colour outside the palette
});
```

The first test uses **Arrange, Act, Assert**: set up the input, do the one thing, check the result. It's a simple shape that keeps tests readable. The rejection tests use `safeParse` so they can check `success` without catching exceptions.

### 4. Poke it by hand

The repo also has a scratch file, `packages/contracts/src/try.ts`, that runs one good and one bad request through the schema and prints what happens. It's a quick way to see Zod's error messages (the output is below).

## Check it works

```bash
cd packages/contracts
pnpm test
```

```text
 Test Files  1 passed (1)
      Tests  4 passed (4)
```

And the scratch script:

```bash
pnpm exec tsx src/try.ts
```

```text
good → true {
  prompt: 'a lighthouse at dusk',
  negativePrompt: '',
  color: 'teal',
  aspectRatio: '1:1',
  guidance: 7
}
bad → false
[
  'prompt: Too small: expected string to have >=1 characters',
  'color: Invalid option: expected one of "crimson"|"amber"|"lime"|"teal"|"azure"|"violet"|"rose"',
  'guidance: Invalid number: must be a multiple of 0.5'
]
```

Notice that Zod reports **every** problem at once, not just the first. That's what lets an API return one helpful 422 instead of making the client fix errors one by one.

**Break it on purpose:** change the default `guidance` to `7.3` and run `pnpm test`. The first test now fails: a default doesn't have to pass the schema's own rules, so your test is what catches a bad one.

## Why this approach (and the alternatives)

Zod gives us validation and types from one source, works the same in Node and the browser, and its errors are easy to turn into API responses. Putting the schemas in their own package means the API and the future web client import the exact same rules.

| Option                             | Good at                                       | Weak at                                 | Pick it when                                    |
| ---------------------------------- | --------------------------------------------- | --------------------------------------- | ----------------------------------------------- |
| ✅ Zod in a shared package         | One source for types and checks, great errors | Larger bundle than the leanest options  | Most TypeScript full-stack apps                 |
| TypeBox                            | Produces JSON Schema; fast validation         | Less natural to write for complex rules | You want JSON Schema/OpenAPI as the main output |
| Valibot                            | Very small bundles, similar ideas to Zod      | Smaller ecosystem                       | Bundle size in the browser matters most         |
| Hand-written types + manual checks | No dependency                                 | Types and checks drift apart            | One or two tiny endpoints                       |

## Common mistakes

::: warning `does not provide an export named CreateGenerationRequest`
**Cause:** `generation.ts` was empty or unsaved when tsx ran, so it "is not a module".
**Fix:** save the file and run `pnpm typecheck`. Fix the first error; the rest are usually cascades.
:::

::: warning Using `z.infer` for what the client sends
**Symptom:** the web client is forced to send `guidance` even though it has a default.
**Cause:** `z.infer` is the _output_ type, with defaults filled in.
**Fix:** use `z.input<typeof Schema>` (here, `CreateGenerationInput`) for client-side types.
:::

## Test yourself

**1. A client sends `{ "prompt": "cat", "seed": -1 }`. What does `safeParse` return?**

::: details Answer
`success: false`, with an issue on `seed`, because it must be at least 0.
:::

**2. Why does `PALETTE` need `as const`?**

::: details Answer
Without it, TypeScript widens the array to `string[]`, and `z.enum` can't know the exact allowed values, so the inferred type of `color` would just be `string`.
:::

**3. Why not just use `parse()` in the API?**

::: details Answer
`parse()` throws Zod's own error. At a boundary you want to decide the response yourself (a 422 with a consistent body), and `safeParse()` gives you the result without exceptions.
:::

## 🧪 Build it yourself: copy this prompt

Swap the placeholders, change the tools if you prefer, and ask "why?" whenever something isn't obvious.

```text
My pnpm monorepo <your-app-name> has a root tsconfig.base.json (strict, noEmit, Bundler resolution) and vitest 5.x, tsx 4.x at the root. No packages yet.

Create packages/contracts as @<your-scope>/contracts:
- package.json with "exports": { ".": "./src/index.ts" } (no build step), scripts typecheck (tsc --noEmit) and test (vitest run), dependency zod 4.x
- tsconfig.json extending the base
- A Zod schema for my app's main request: <describe your request, e.g. a prompt plus optional settings>, with trimming, limits, defaults and one enum built from an "as const" array
- Export both z.input and z.infer types and explain the difference

Teach while you build: explain each file before writing it, give one line of "why" for each important choice, and end with a short table comparing Zod, TypeBox, Valibot and hand-written validation.

Write real Vitest unit tests (Arrange/Act/Assert): defaults applied, and at least three rejections.

Give me the commands to run them, plus one "break it on purpose" experiment.

Work in small steps and wait for me to say "continue" after each one.

Suggested commit message: feat(contracts): add request schemas with Zod
```

## Commit

```text
test(contracts): contracts package and add unit tests for CreateGenerationRequest
```

---

**Next:** [04 · ESLint and Prettier](./04-lint-format)
