# How to use these docs

> You've got 15 minutes and a phone. Here's how to get something real out of them.

::: tip TL;DR

- Every "Build it" page covers one step, in the order the repo was actually built.
- Each page has the same sections, so you always know where to look.
- Each page ends with a prompt you paste into your own AI assistant to rebuild that step yourself.

:::

## Three ways to read

**Skim.** Read the TL;DR and "The mental model" on each page. Ten minutes per step, and you'll understand how the system fits together.

**Follow along.** Read "Build it" next to the real repo. Every code sample is copied from an actual file, with its path above the block.

**Build your own.** Use the prompt at the end of each page to rebuild the step in _your_ project. This is the one that sticks.

## What's on every Build page

| Section               | What it gives you                                       |
| --------------------- | ------------------------------------------------------- |
| **TL;DR**             | The step in three lines                                 |
| **Where we are**      | Where this step sits in the bigger system               |
| **The problem**       | What goes wrong without it                              |
| **The mental model**  | One analogy, then the precise definition                |
| **Key concepts**      | The handful of terms you need, linked to the glossary   |
| **Build it**          | The real steps, the real code, and why each line exists |
| **Check it works**    | Commands to run, and one way to break it on purpose     |
| **Why this approach** | What we chose, and what else would have worked          |
| **Common mistakes**   | Real errors we hit, with the fix                        |
| **Test yourself**     | A few questions, answers hidden                         |
| **Build it yourself** | The prompt for your AI assistant                        |
| **Commit**            | The commit message used for this step                   |

## Using the "Build it yourself" prompts 🧪

Each prompt is written so your assistant **teaches while it builds**: it explains each file before writing it, says why each choice was made, and pauses after each small step so you can ask questions.

A few habits make them work much better:

- **Replace the placeholders.** `<your-scope>`, `<your-app-name>` and friends are there for you to fill in.
- **Change the tools if you like.** Prefer npm over pnpm, or Prisma over Drizzle? Say so in the prompt. The alternatives table on each page is a good starting point.
- **Ask "why?"** whenever something isn't obvious. That's the whole point.
- **Run the checks yourself.** Don't move on until "Check it works" passes on your machine.

::: warning Don't paste and walk away
If you accept every file without reading it, you'll have a repo you don't understand. Go one step at a time.
:::

## What you need

You should be comfortable with a terminal, git and basic TypeScript or JavaScript. You don't need to have built a backend before.

On your machine:

- **Linux or macOS** (on Windows, use WSL 2)
- **nvm**, to install Node 22 (Step 01 explains why not your system package manager)
- **Docker** with Docker Compose, for Postgres (Step 06)
- **git**, and a GitHub account if you want CI (Step 12)
- An editor; VS Code works well with TypeScript and ESLint

## Conventions

- Commands run from the **repo root** unless the page says otherwise.
- `pnpm <script>` runs a script from the root `package.json`.
- The real repo uses the package scope `@dev-darshan/*`. In your project, use your own, such as `@your-scope/*`.

---

**Next:** [Roadmap](./roadmap)
