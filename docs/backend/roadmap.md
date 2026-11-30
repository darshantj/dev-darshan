# Roadmap

> Where we've been, where we're going, and what's only a plan so far.

::: tip TL;DR

- ✅ Steps 01–14 are done: foundations, data, API, quality and the first feature.
- 🔜 Next: sessions and the HTTP routes for signing in.
- 🗺️ After that: Google sign-in and the API gateway.

:::

## The legend

| Status     | Meaning                                                                |
| ---------- | ---------------------------------------------------------------------- |
| ✅ Done    | The code is in the repo; Build pages are published in batches          |
| 🔜 Next    | Being worked on now                                                    |
| 🗺️ Planned | Decided in principle; no code yet, so no Build page and no step number |

## ✅ Done

| #   | Step                                   | What you end up with                                                         |
| --- | -------------------------------------- | ---------------------------------------------------------------------------- |
| 01  | Monorepo with pnpm                     | One repo, many packages, one pinned package manager                          |
| 02  | Shared TypeScript config               | Strict settings every package inherits; `tsc` checks types, nothing else     |
| 03  | Contracts with Zod                     | One schema gives you runtime validation _and_ the TypeScript type            |
| 04  | ESLint and Prettier                    | Bugs caught by the linter, formatting arguments ended by the formatter       |
| 05  | Turborepo task graph                   | `pnpm verify` runs everything in the right order, and skips what's unchanged |
| 06  | Postgres 18 in Docker                  | A local database that starts with one command                                |
| 07  | Drizzle schema and the first migration | A `users` table defined in TypeScript, created by a reviewed SQL file        |
| 08  | Changing the schema safely             | New columns added without breaking existing rows                             |
| 09  | Platform: config, logging, errors      | Validated config, structured logs with secrets redacted, typed errors        |
| 10  | Fastify API                            | `buildApp()`, request IDs, one error handler, `/health`                      |
| 11  | Composition root and readiness         | Real dependencies built in one place, `/ready`, graceful shutdown            |
| 12  | Git hooks and CI                       | Bad commits blocked locally, every push checked on GitHub Actions            |
| 13  | Integration tests                      | Tests against a real Postgres, locally and in CI                             |
| 14  | Guest users with ports and adapters    | A service you can test with fakes, and a Postgres adapter behind it          |

## 🔜 Coming next

- **Sessions.** How the API remembers who you are between requests.
- **HTTP auth routes.** Endpoints that turn Step 14's `AuthService` into something a client can call. Today the service exists and is tested, but no route uses it yet.

## 🗺️ Planned

- **Google sign-in** with OpenID Connect.
- **API gateway** in front of the API: one entry point for every request.

::: info Plans change
Anything under "Planned" can still move. Once something is built, it gets a step number and a Build page.
:::

---

**Next:** [The steps](./steps)
