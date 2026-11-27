# The journey so far

> Fourteen steps from an empty folder to an API with a database, tests, CI and its first real feature.

::: tip TL;DR

- The steps are in the order the repo was actually built. Each one leaves you with something that works.
- They fall into five groups: foundations, data, API, quality and features.
- Each page ends with a prompt so you can rebuild the step in your own project.

:::

## The map

```mermaid
flowchart LR
  F[Foundations<br/>01–05] -->|a repo you can build on| D[Data<br/>06–08]
  D -->|a database with a schema| A[API<br/>09–11]
  A -->|a running, observable API| Q[Quality<br/>12–13]
  Q -->|guard rails and real tests| X[Features<br/>14]
```

_Notice: features come last. Everything before Step 14 exists so that the first feature is easy to build, test and ship._

## The steps

### Foundations

1. **[01 · Monorepo with pnpm](./01-monorepo)**: one repo for every app and shared package.
2. **[02 · Shared TypeScript config](./02-typescript)**: strict settings in one file; `tsc` only checks types.
3. **[03 · Contracts with Zod](./03-contracts)**: shared schemas that validate data and give you types.
4. **[04 · ESLint and Prettier](./04-lint-format)**: catch mistakes, stop arguing about formatting.
5. **[05 · Turborepo task graph](./05-turborepo)**: run tasks in the right order and cache the results.

### Data

6. **06 · Postgres 18 in Docker**: a local database in one command.
7. **07 · Drizzle schema and the first migration**: tables in TypeScript, changes in SQL.
8. **08 · Changing the schema safely**: adding columns to a table that already has rows.

### API

9. **09 · Platform: config, logging, errors**: the shared plumbing every service needs.
10. **10 · Fastify API**: an app you can test without opening a port.
11. **11 · Composition root and readiness**: real dependencies in one place, `/ready`, clean shutdown.

### Quality

12. **12 · Git hooks and CI**: checks on every commit and every push.
13. **13 · Integration tests**: tests against a real Postgres, locally and in CI.

### Features

14. **14 · Guest users**: ports and adapters, fakes instead of mocks, and a retry on clashes.

::: info Pages are arriving in batches
Steps become links here as their pages are published.
:::

## Before you start

Read [How to use these docs](/guide/how-to-use-these-docs) for the prerequisites. Then start at Step 01, or jump to whichever step you're curious about. Each page says what it builds on.
