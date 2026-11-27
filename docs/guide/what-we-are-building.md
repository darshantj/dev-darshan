# What we are building

> Tutorials teach you a todo app. Jobs expect you to know how a real system holds together. This site is the bridge.

::: tip TL;DR

- We build a full-stack, AI-powered app end to end, one small step at a time.
- The example is **Darkroom**, an AI image generator, but every step applies to any app that puts a model behind an API.
- You can read the docs, read the real code in the repo, and rebuild each step yourself with the prompt at the end of each page.

:::

## The example app: Darkroom

You type a prompt like _"a lighthouse at dusk, teal sky"_. A model running on a GPU turns it into an image. Then other people can **browse** what everyone made, **bookmark** their favourites and **remix** an image by starting from its prompt and settings.

That's a small feature list, but it touches almost everything a production app needs: user accounts, a database, an API with validation, slow background jobs, file storage, a web client, tests and CI.

::: info Darkroom is just the example
The docs teach _how to build a full-stack AI app_. Swap "image generator" for "PDF summariser" or "chatbot over your notes" and the structure barely changes.
:::

## The big picture

Here's the whole system we're heading towards. Solid boxes exist in the repo today; dashed ones are planned.

```mermaid
flowchart LR
  browser([Browser]) -->|loads| web[Web client]:::planned
  web -->|HTTPS| gateway[Gateway]:::planned
  gateway -->|forwards| api[API · Fastify]
  api -->|SQL| pg[(Postgres 18)]
  api -->|queues jobs| redis[(Redis)]:::planned
  redis -->|jobs| worker[GPU worker]:::planned
  worker -->|runs models| gpu[ComfyUI + Ollama]:::planned
  worker -->|uploads images| r2[(Object storage · R2)]:::planned
  classDef planned stroke-dasharray: 5 5
```

_Notice: today the API and Postgres are real. Everything else plugs in around them later, without changing what's already built._

Inside the repo, the code is split into small packages that the API builds on:

```mermaid
flowchart TB
  api[apps/api] -->|request/response shapes| contracts[packages/contracts]
  api -->|config, logger, errors| platform[packages/platform]
  api -->|schema + client| db[packages/db]
  platform -->|error shapes| contracts
```

_Notice: arrows only point downwards. Shared packages never import from the app._

## Where it runs: $0, self-hosted

The plan keeps hosting costs at zero. The whole backend (Postgres, Redis, the API, the gateway and the GPU worker running ComfyUI and Ollama) runs on **one Ubuntu machine with an AMD RX 7900 XTX**. It's exposed to the internet through **Tailscale Funnel**. Images go to **Cloudflare R2** (free tier), the frontend to **Firebase Hosting**, and analytics to **PostHog**.

::: warning The trade-off
When that machine is off, the site is down. For a learning project, that's an honest price for $0 a month. Earlier plans used Google Cloud and were dropped to keep costs at zero.
:::

## What exists today

Fourteen steps are done: the monorepo, shared TypeScript, contracts, linting, Turborepo, Postgres with migrations, the platform package, a Fastify API with health checks, git hooks and CI, integration tests, and the first feature module (guest users). The [roadmap](./roadmap) shows what's next.

---

**Next:** [How to use these docs](./how-to-use-these-docs)
