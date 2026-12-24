import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vitest/config';

const BACKEND = `http://127.0.0.1:${process.env.MONJIN_BACKEND_PORT ?? 8770}`;

export default defineConfig({
	// No server rendering (routes/+layout.ts): every page is one static app that talks to the backend.
	plugins: [tailwindcss(), sveltekit({ adapter: adapter({ fallback: 'index.html' }) })],
	// The messages of scripts/dev.sh about the database stand above Vite's and must stay visible.
	clearScreen: false,
	server: {
		// This machine only. There is no login.
		host: '127.0.0.1',
		port: Number(process.env.MONJIN_FRONTEND_PORT ?? 8771),
		strictPort: true,
		proxy: { '/api': BACKEND }
	},
	test: { include: ['src/**/*.test.ts'], environment: 'node' }
});
