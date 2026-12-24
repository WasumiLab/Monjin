import { afterEach, expect, it, vi } from 'vitest';
import { api } from './api.ts';

afterEach(() => vi.unstubAllGlobals());

const answer = (body: string, status: number) => vi.stubGlobal('fetch', async () => new Response(body, { status }));

it('says the backend is unreachable only when it is', async () => {
	answer('', 502);
	await expect(api.get('/x')).rejects.toThrow('scripts/dev.sh');
	vi.stubGlobal('fetch', async () => Promise.reject(new TypeError()));
	await expect(api.get('/x')).rejects.toThrow('scripts/dev.sh');
	answer('Internal Server Error', 500);
	await expect(api.get('/x')).rejects.toThrow('Error 500');
});

it('passes on what the backend says', async () => {
	answer('{"detail": "Set up a deck first."}', 409);
	await expect(api.get('/x')).rejects.toThrow('Set up a deck first.');
	answer('{"detail": [{"msg": "too short"}]}', 422);
	await expect(api.get('/x')).rejects.toThrow('too short');
});
