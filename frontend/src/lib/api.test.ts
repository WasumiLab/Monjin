import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { api, requestsAreFor } from './api.ts';
import { finish, load, onstorage, session, signOut } from './account.svelte.ts';
import { finishSignOut, NOTE, noteSignOut, signingOut } from './sign-out.ts';

let stored: Map<string, string>;
let go: { replace: ReturnType<typeof vi.fn>; reload: ReturnType<typeof vi.fn> };

beforeEach(() => {
	stored = new Map();
	vi.stubGlobal('localStorage', {
		getItem: (key: string) => stored.get(key) ?? null,
		setItem: (key: string, value: string) => stored.set(key, value),
		removeItem: (key: string) => stored.delete(key)
	});
	// One after the other, as the browser's locks do it across tabs.
	let queue = Promise.resolve();
	vi.stubGlobal('navigator', {
		locks: { request: (_: string, work: () => Promise<void>) => (queue = queue.catch(() => {}).then(work)) }
	});
	go = { replace: vi.fn(), reload: vi.fn() };
	vi.stubGlobal('location', go);
});
afterEach(() => {
	vi.unstubAllGlobals();
	requestsAreFor(undefined);
	Object.assign(session, { account: undefined, signingOut: false, stuck: false, error: '' });
});

const me = { id: 7, name: 'hana', is_admin: false, login: 5 };

/** Answers with the given status codes in turn, 0 for no connection, and lists what was sent. */
function server(...codes: number[]) {
	const sent: { path: string; body: unknown; account: string | null }[] = [];
	vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
		const headers = new Headers(init.headers);
		sent.push({ path, body: init.body && JSON.parse(String(init.body)), account: headers.get('X-Monjin-Account') });
		const status = codes.shift() ?? 200;
		if (!status) throw new TypeError();
		return new Response(status === 204 ? null : JSON.stringify(me), { status });
	});
	return sent;
}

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

it('names the account the page was loaded for', async () => {
	const sent = server();
	requestsAreFor(7);
	await api.get('/x');
	expect(sent[0].account).toBe('7');
});

it('goes to the sign-in page without a login and loads again for another account', async () => {
	server(401, 412);
	const answered = vi.fn();
	api.get('/x').then(answered, answered);
	await vi.waitFor(() => expect(go.replace).toHaveBeenCalledWith('/sign-in'));
	api.get('/x').then(answered, answered);
	await vi.waitFor(() => expect(go.reload).toHaveBeenCalled());
	expect(answered).not.toHaveBeenCalled();
});

it('keeps the page when a login ends before something was saved', async () => {
	server(401);
	await expect(api.post('/profile/kana-check', {})).rejects.toThrow('Sign in in another tab');
	expect(go.replace).not.toHaveBeenCalled();
});

it('finishes a sign-out before any other request', async () => {
	const sent = server(204, 200);
	noteSignOut(5);
	await api.post('/auth/sign-in', { name: 'hana' });
	expect(sent.map((s) => s.path)).toEqual(['/api/auth/sign-out', '/api/auth/sign-in']);
	expect(sent[0].body).toEqual({ login: 5 });
	expect(signingOut()).toBe(false);
});

it.each([0, 500, 502])('sends nothing else while the sign-out fails (%i)', async (failure) => {
	const sent = server(failure, failure);
	noteSignOut(5);
	await expect(api.get('/profile')).rejects.toThrow();
	await expect(api.post('/auth/sign-in', {})).rejects.toThrow();
	expect(sent.map((s) => s.path)).toEqual(['/api/auth/sign-out', '/api/auth/sign-out']);
	expect(stored.get(NOTE)).toBe('5');
});

it('lets only one tab finish it', async () => {
	const sent = server(204, 204);
	noteSignOut(5);
	await Promise.all([finishSignOut(), finishSignOut()]);
	expect(sent).toHaveLength(1);
});

it('hides a page that was opened with a pending sign-out, without asking who is signed in', async () => {
	const sent = server(0, 204);
	noteSignOut(5);
	await load();
	expect(session).toMatchObject({ signingOut: true, account: undefined });
	await finish();
	expect(session.stuck).toBe(true);
	expect(go.replace).not.toHaveBeenCalled();
	await finish();
	expect(go.replace).toHaveBeenCalledWith('/');
	expect(sent.map((s) => s.path)).toEqual(['/api/auth/sign-out', '/api/auth/sign-out']);
});

it('hides the other tabs at once and takes them along when it is done', () => {
	onstorage({ key: 'something else', newValue: null });
	expect(session.signingOut).toBe(false);
	onstorage({ key: NOTE, newValue: '5' });
	expect(session.signingOut).toBe(true);
	expect(go.replace).not.toHaveBeenCalled();
	onstorage({ key: NOTE, newValue: null });
	expect(go.replace).toHaveBeenCalledWith('/');
});

it('signs out the newest login, also from a tab that was opened before it', async () => {
	server();
	await load();
	stored.set('monjin-login', '6'); // another tab, after signing in again
	signOut();
	expect(stored.get(NOTE)).toBe('6');
});
