import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vitest/config';

const BACKEND = `http://127.0.0.1:${process.env.MONJIN_BACKEND_PORT ?? 8770}`;

export default defineConfig({
	// No server rendering (routes/+layout.ts): every page is one static app that talks to the backend.
	plugins: [
		tailwindcss(),
		sveltekit({
			adapter: adapter({ fallback: 'index.html' }),
			// A script from anywhere else never runs, and nothing a page holds can be sent to another website.
			csp: {
				mode: 'hash', // the built page is one static file, and a nonce in it would never change
				directives: {
					'default-src': ['self'],
					'script-src': ['self'],
					'style-src': ['self', 'unsafe-inline'],
					'img-src': ['self', 'data:'],
					// Besides Monjin, only programs on the learner's own computer. Anki's port can be chosen.
					'connect-src': ['self', 'http://127.0.0.1:*'],
					'object-src': ['none'],
					'base-uri': ['none'],
					'form-action': ['self'],
					// Only counts as a header. The built page carries the rest in a <meta>.
					'frame-ancestors': ['none']
				}
			}
		})
	],
	// The messages of scripts/dev.sh about the database stand above Vite's and must stay visible.
	clearScreen: false,
	server: {
		// This machine only: without https, passwords would cross a network unprotected.
		host: '127.0.0.1',
		port: Number(process.env.MONJIN_FRONTEND_PORT ?? 8771),
		strictPort: true,
		proxy: { '/api': BACKEND }
	},
	// The demo runs at the same address. What a page keeps in the browser must not mix with the real website's.
	define: {
		'import.meta.env.MONJIN_DB_NAME': JSON.stringify(process.env.MONJIN_DB_NAME ?? 'monjin'),
		// Only the demo sets another one, so that it never reads the real Anki.
		'import.meta.env.MONJIN_ANKI_PORT': JSON.stringify(process.env.MONJIN_ANKI_PORT ?? '8775')
	},
	test: { include: ['src/**/*.test.ts'], environment: 'node' }
});
