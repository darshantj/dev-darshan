import { defineConfig } from 'vitepress';
import { withMermaid } from 'vitepress-plugin-mermaid';
import { sidebar } from './sidebar';

const repo = 'https://github.com/darshantj/dev-darshan';

export default withMermaid(
  defineConfig({
    title: 'Full-Stack AI, End to End',
    description: 'Building a production-style, AI-powered full-stack application from scratch.',
    lang: 'en-US',
    base: '/dev-darshan/',
    cleanUrls: true, // /guide/local-setup instead of /guide/local-setup.html
    lastUpdated: true, // "Last updated" from git history on every page

    themeConfig: {
      nav: [
        { text: 'Guide', link: '/guide/what-we-are-building' },
        { text: 'Build it', link: '/build/' },
        { text: 'GPT from scratch', link: '/gpt/' },
        { text: 'Glossary', link: '/concepts/glossary' },
        { text: 'GitHub', link: repo },
      ],
      sidebar,
      search: { provider: 'local' },
      outline: [2, 3],
      editLink: {
        pattern: `${repo}/edit/main/docs/:path`,
        text: 'Edit this page on GitHub',
      },
      socialLinks: [{ icon: 'github', link: repo }],
    },

    // Mermaid follows the site's light/dark switch; no colours are hard-coded in diagrams.
    mermaid: {},

    vite: {
      // Mermaid imports CommonJS packages such as dayjs. Under pnpm they aren't pre-bundled
      // automatically, so the dev server serves them raw and the browser fails with
      // "does not provide an export named 'default'". Pre-bundling mermaid converts them.
      optimizeDeps: { include: ['mermaid'] },
    },
  }),
);
