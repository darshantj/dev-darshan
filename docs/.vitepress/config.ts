import { defineConfig } from 'vitepress';
import { withMermaid } from 'vitepress-plugin-mermaid';
import { sidebar } from './sidebar';

const repo = 'https://github.com/darshantj/dev-darshan';

export default withMermaid(
  defineConfig({
    title: 'Learn AI with Darshan',
    description:
      'Step-by-step tutorials, each built in a real repo: a backend with an API gateway and a database, and a GPT from scratch.',
    lang: 'en-US',
    base: '/dev-darshan/',
    cleanUrls: true, // /backend/roadmap instead of /backend/roadmap.html
    lastUpdated: true, // "Last updated" from git history on every page

    themeConfig: {
      // One entry per tutorial. Each tutorial lives in its own folder with its own sidebar.
      nav: [
        { text: 'Backend', link: '/backend/', activeMatch: '^/backend/' },
        { text: 'GPT from scratch', link: '/gpt/', activeMatch: '^/gpt/' },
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
