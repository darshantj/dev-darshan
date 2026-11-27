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
    items: [{ text: 'Overview: the journey so far', link: '/build/' }],
  },
  {
    text: 'Concepts',
    items: [{ text: 'Glossary', link: '/concepts/glossary' }],
  },
];
