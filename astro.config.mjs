import { defineConfig } from 'astro/config';
import remarkPoints from './src/lib/remark-points.mjs';
import remarkMedia from './src/lib/remark-media.mjs';
import externalLinks from './src/integrations/external-links.mjs';

export default defineConfig({
  site: 'https://ypoklopes.gr',
  trailingSlash: 'always',
  build: { format: 'directory', assets: 'assets' },
  markdown: { remarkPlugins: [remarkPoints, remarkMedia] },
  devToolbar: { enabled: false },
  integrations: [externalLinks()],
});
