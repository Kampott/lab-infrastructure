import { defineConfig } from 'astro/config';

export default defineConfig({
  redirects: {
    '/': '/ru/',
  },
  vite: {
    server: {
      allowedHosts: ['landing-dev'],
    },
  },
});
