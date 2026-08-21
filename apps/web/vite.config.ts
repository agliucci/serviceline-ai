import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

// localhost.run HTTPS tunnels break default Vite HMR (browser can't use ws://localhost).
// Start with: VITE_TUNNEL=1 pnpm dev --host --port 5173
const tunnel = process.env.VITE_TUNNEL === '1';

export default defineConfig({
  // Load monorepo root .env (not only apps/web/.env)
  envDir: '../..',
  plugins: [tailwindcss(), sveltekit()],
  server: {
    host: true,
    // Rotating *.lhr.life hosts from localhost.run
    allowedHosts: ['.lhr.life', 'localhost', '127.0.0.1'],
    ...(tunnel ? { hmr: false as const } : {})
  },
  test: {
    include: ['src/**/*.test.ts']
  }
});
