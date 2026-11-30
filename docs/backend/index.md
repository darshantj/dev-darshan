# A simple backend: API, gateway and database

> Tutorials teach you a todo app. Jobs expect you to know how a real backend holds together. This tutorial is the bridge.

::: tip TL;DR

- **You build:** an HTTP API with a Postgres database, tests and CI, then an API gateway in front of it, one small step at a time.
- **You learn:** monorepos, shared types and validation, database migrations, structured logging, testing with fakes and with a real database.
- **You can:** read each page, read the real code in the repo, and rebuild each step yourself with the prompt at the end of each page.

:::

## What we're building

A backend that a web or mobile client can talk to:

- A **gateway** is the single front door. It receives every request and passes it on to the right service.
- The **API** checks each request, runs the business logic and answers in a consistent shape, errors included.
- **Postgres** stores the data. Its tables are defined in code and changed only through reviewed migrations.

The first feature is **guest users**: the API can create a user without a sign-up form. Sign-in and sessions come next.

## The big picture

Solid boxes exist in the repo today; the dashed one is planned.

```mermaid
flowchart LR
  client([Client]) -->|HTTPS| gateway[API gateway]:::planned
  gateway -->|forwards| api[API · Fastify]
  api -->|SQL| pg[(Postgres 18)]
  classDef planned stroke-dasharray: 5 5
```

_Notice: the API and Postgres are real today. The gateway goes in front later, without changing what's already built._

Inside the repo, the code is split into small packages that the API builds on:

```mermaid
flowchart TB
  api[apps/api] -->|request/response shapes| contracts[packages/contracts]
  api -->|config, logger, errors| platform[packages/platform]
  api -->|schema + client| db[packages/db]
  platform -->|error shapes| contracts
```

_Notice: arrows only point downwards. Shared packages never import from the app._

## Where it runs

Everything runs on your own machine: Node 22 for the API, and Postgres in Docker. CI runs the same checks on GitHub Actions.

## What exists today

Fourteen steps are done: the monorepo, shared TypeScript, contracts, linting, Turborepo, Postgres with migrations, the platform package, a Fastify API with health checks, git hooks and CI, integration tests, and the first feature module (guest users). The [roadmap](./roadmap) shows what's next.

---

**Next:** [How to use these docs](./how-to-use-these-docs)
