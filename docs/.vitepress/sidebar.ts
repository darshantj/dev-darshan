import type { DefaultTheme } from 'vitepress';

/** One entry per page that exists. Add to this as each docs step lands. */
export const sidebar: DefaultTheme.Sidebar = [
  {
    text: 'Guide',
    items: [
      { text: 'What we are building', link: '/guide/what-we-are-building' },
      { text: 'How to use these docs', link: '/guide/how-to-use-these-docs' },
      { text: 'Roadmap', link: '/guide/roadmap' },
    ],
  },
  {
    text: 'Build it step by step',
    items: [
      { text: 'Overview: the journey so far', link: '/build/' },
      { text: '01 · Monorepo with pnpm', link: '/build/01-monorepo' },
      { text: '02 · Shared TypeScript config', link: '/build/02-typescript' },
      { text: '03 · Contracts with Zod', link: '/build/03-contracts' },
      { text: '04 · ESLint and Prettier', link: '/build/04-lint-format' },
      { text: '05 · Turborepo task graph', link: '/build/05-turborepo' },
    ],
  },
  {
    text: 'GPT from scratch',
    items: [{ text: 'Overview: what we build', link: '/gpt/' }],
  },
  {
    text: 'Concepts',
    items: [{ text: 'Glossary', link: '/concepts/glossary' }],
  },
];
