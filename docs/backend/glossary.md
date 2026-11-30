# Glossary

> Every term this tutorial uses, in one or two lines. Build pages link here the first time a term appears.

::: info Work in progress
This page fills up as the Build pages are written. Terms are grouped by where you first meet them.
:::

## Foundations

### Monorepo

One git repository holding several apps and packages that are developed together.

### Workspace

A package inside a monorepo that the package manager knows about and can link to other packages.

### Package manager

The tool that installs dependencies and runs scripts: pnpm, npm or yarn.

### Type checker

A tool that reads your code and reports type errors without running it. Here, that's `tsc --noEmit`.

### Schema

A description of what valid data looks like. A Zod schema checks data at runtime; a database schema defines tables.

### Task graph

The order tasks must run in, based on which packages depend on which.

## Data

### Migration

A numbered SQL file that moves the database from one version of its schema to the next.

### ORM

Object-relational mapper: a library that lets you query a database from your language instead of writing raw SQL strings.

## API

### Liveness

"Is the process running?" Answered by `/health`.

### Readiness

"Can the process do useful work right now?" Answered by `/ready`, which checks dependencies like Postgres.

### Composition root

The one place where an app creates its real dependencies and wires them together.

## Quality

### Git hook

A script git runs at a fixed moment, such as just before a commit is created.

### Continuous integration (CI)

Running the project's checks automatically on every push or pull request.

### Integration test

A test that runs your code against a real dependency, such as Postgres, rather than a stand-in.

## Features

### Port

An interface that describes what a piece of code needs from the outside world, such as "save a user".

### Adapter

A concrete implementation of a port, such as one that saves users to Postgres.

### Fake

A small working implementation used in tests, such as a repository that keeps users in a `Map`.
