import type { DefaultTheme } from 'vitepress';

/**
 * One sidebar per tutorial, picked by URL. Each tutorial is self-contained:
 * its pages, its steps and its glossary live in its own folder.
 * Add to these as each page lands.
 */
export const sidebar: DefaultTheme.Sidebar = {
  '/backend/': [
    {
      text: 'Start here',
      items: [
        { text: 'What we are building', link: '/backend/' },
        { text: 'How to use these docs', link: '/backend/how-to-use-these-docs' },
        { text: 'Roadmap', link: '/backend/roadmap' },
      ],
    },
    {
      text: 'Build it step by step',
      items: [
        { text: 'The steps', link: '/backend/steps' },
        { text: '01 · Monorepo with pnpm', link: '/backend/01-monorepo' },
        { text: '02 · Shared TypeScript config', link: '/backend/02-typescript' },
        { text: '03 · Contracts with Zod', link: '/backend/03-contracts' },
        { text: '04 · ESLint and Prettier', link: '/backend/04-lint-format' },
        { text: '05 · Turborepo task graph', link: '/backend/05-turborepo' },
      ],
    },
    {
      text: 'Reference',
      items: [{ text: 'Glossary', link: '/backend/glossary' }],
    },
  ],
  '/gpt/': [
    {
      text: 'GPT from scratch',
      items: [
        { text: 'Overview: what we build', link: '/gpt/' },
        { text: '00 · Setup, Python and tensors', link: '/gpt/00-setup' },
        { text: '01 · The dataset', link: '/gpt/01-dataset' },
        { text: '02 · Your first estimator', link: '/gpt/02-first-estimator' },
      ],
    },
    {
      text: 'Reference',
      items: [{ text: 'Glossary', link: '/gpt/glossary' }],
    },
  ],
};
