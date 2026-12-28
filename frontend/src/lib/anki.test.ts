import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import * as anki from './anki.ts';
import { FIELD_MAX, SYNC_MAX_BYTES } from './types.ts';

const MAPPING = {
	id: 3,
	deck: 'My "N5"_*',
	note_type: 'Vocab',
	word_field: 'Expression',
	reading_field: null as string | null,
	meaning_field: 'Meaning'
};

const card = (note: number, values: object = {}, fields: Record<string, string> = {}) => ({
	note,
	fields: Object.fromEntries(
		Object.entries({ Expression: '水', Meaning: 'water', Audio: '[sound:x.mp3]', ...fields }).map(([k, value], order) => [
			k,
			{ value, order }
		])
	),
	type: 2,
	queue: 2,
	interval: 30,
	reps: 5,
	lapses: 1,
	...values
});

let stored: Map<string, string>;
/** What Anki answers to an action, and what the page asked. */
let answers: Record<string, (params: { cards: number[]; query: string }) => unknown>;
let asked: { url: string; action: string; params: Record<string, unknown> }[];
/** What the backend answers to a path, and what was sent to it. */
let backend: Record<string, unknown>;
let sent: { path: string; body: { decks: { notes: unknown[] }[] } }[];

beforeEach(() => {
	stored = new Map();
	vi.stubGlobal('localStorage', {
		getItem: (key: string) => stored.get(key) ?? null,
		setItem: (key: string, value: string) => stored.set(key, value),
		removeItem: (key: string) => stored.delete(key)
	});
	asked = [];
	sent = [];
	answers = { version: () => 6, findCards: () => [10, 11, 20], cardsInfo: () => [card(1), card(1), card(2)] };
	backend = { '/api/anki/mappings': [MAPPING], '/api/vocab/stats': { last_sync: { id: 8 } }, '/api/anki/sync': {} };
	vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
		const body = init.body && JSON.parse(String(init.body));
		if (url.startsWith('/')) {
			if (init.method === 'POST') sent.push({ path: url, body });
			return Response.json(backend[url]);
		}
		asked.push({ url, action: body.action, params: body.params });
		try {
			return Response.json({ result: answers[body.action](body.params), error: null });
		} catch (e) {
			if (e instanceof Refusal) return Response.json({ result: null, error: e.message });
			throw e;
		}
	});
});
afterEach(() => vi.unstubAllGlobals());

class Refusal extends Error {}
const refuse = (why: string) => () => {
	throw new Refusal(why);
};
const fail = (error: Error) => () => {
	throw error;
};

it('sends no action outside its list', async () => {
	for (const action of ['addNote', 'updateNoteFields', 'deleteNotes', 'deleteDecks', 'setDueDate', 'multi'])
		await expect(anki.call(action)).rejects.toThrow('not an allowed');
	expect(asked).toEqual([]);
	// Spelled out, so that allowing one more action takes a second, deliberate change here.
	expect(anki.READ_ACTIONS).toEqual(['version', 'deckNames', 'modelNames', 'modelFieldNames', 'findCards', 'cardsInfo']);
	expect(anki.ALLOWED).toEqual([...anki.READ_ACTIONS, 'requestPermission', 'sync']);
});

it('uses only the listed actions, one that asks the learner and one the learner switched on', async () => {
	Object.assign(answers, {
		requestPermission: () => ({ permission: 'granted' }),
		deckNames: () => ['b', 'a'],
		modelNames: () => ['Vocab'],
		modelFieldNames: () => ['Expression', 'Meaning', 'Audio']
	});
	backend['/api/anki/note-types'] = [];
	await anki.isConnected();
	await anki.connect();
	expect(await anki.decks()).toEqual(['a', 'b']);
	await anki.noteTypes('a');
	await anki.sync();
	const usual = [...anki.READ_ACTIONS, 'requestPermission'];
	expect(new Set(asked.map((a) => a.action))).toEqual(new Set(usual));
	answers.sync = () => null;
	anki.syncAnkiWeb(true);
	await anki.sync();
	expect(new Set(asked.map((a) => a.action))).toEqual(new Set([...usual, 'sync']));
});

it('syncs with AnkiWeb first, and only when that is switched on', async () => {
	answers.sync = () => null;
	const steps: string[] = [];
	expect((await anki.sync((step) => steps.push(step))).skipped).toBeUndefined();
	expect(asked.map((a) => a.action)).not.toContain('sync');
	anki.syncAnkiWeb(true);
	asked = [];
	await anki.sync((step) => steps.push(step));
	expect(asked.map((a) => a.action)).toEqual(['sync', 'findCards', 'cardsInfo']);
	expect(steps).toEqual(['words', 'ankiweb', 'words']);
	anki.syncAnkiWeb(false);
	expect(stored.size).toBe(0);
});

it.each([
	['sync: auth not configured', "isn't signed in"],
	['Close editors before changing collection lifecycle.', 'Browse, Add and Edit'],
	['network error', 'Anki reported: network error']
])('still reads the words when AnkiWeb is left out because of: %s', async (why, shown) => {
	anki.syncAnkiWeb(true);
	answers.sync = refuse(why);
	expect((await anki.sync()).skipped).toContain(shown);
	expect(sent).toHaveLength(1);
});

it.each([
	['which side counts', refuse('Full sync cancelled.')],
	['which side counts', refuse('Sync status 3 not one of [0, 1]')],
	['still syncing', refuse('Collection lifecycle operation is active.')],
	['still syncing', refuse('Anki has an active collection operation.')],
	['still syncing', fail(new DOMException('', 'TimeoutError'))],
	["Can't reach", fail(new TypeError('Failed to fetch'))]
])('reads and sends nothing when the sync with AnkiWeb ends with: %s', async (message, answer) => {
	anki.syncAnkiWeb(true);
	answers.sync = answer;
	await expect(anki.sync()).rejects.toThrow(message);
	expect(asked.map((a) => a.action)).toEqual(['sync']);
	expect(sent).toEqual([]);
});

it('takes a browser that gives up late for a sync that still runs', async () => {
	anki.syncAnkiWeb(true);
	const now = vi.spyOn(performance, 'now').mockReturnValueOnce(0).mockReturnValueOnce(60_000);
	answers.sync = fail(new TypeError('Failed to fetch'));
	await expect(anki.sync()).rejects.toThrow('still syncing');
	now.mockRestore();
});

it('asks this computer only, on the chosen port', async () => {
	await anki.isConnected();
	anki.usePort(9000);
	await anki.isConnected();
	stored.forEach((_, key) => stored.set(key, 'evil.example'));
	await anki.isConnected();
	anki.usePort(anki.DEFAULT_PORT);
	expect(stored.size).toBe(0);
	const usual = `http://127.0.0.1:${anki.DEFAULT_PORT}`;
	expect(asked.map((a) => a.url)).toEqual([usual, 'http://127.0.0.1:9000', usual]);
	expect([0, 1, 65_535, 65_536, 1.5, '80', null].filter(anki.isPort)).toEqual([1, 65_535]);
});

it('tells a closed Anki from one that hangs and from another program', async () => {
	answers.version = fail(new TypeError('Failed to fetch'));
	expect(await anki.isConnected()).toBe(false);
	answers.findCards = fail(new TypeError('Failed to fetch'));
	await expect(anki.sync()).rejects.toThrow(anki.AnkiUnreachable);
	answers.version = fail(new DOMException('', 'TimeoutError'));
	await expect(anki.isConnected()).rejects.toThrow("doesn't answer. Close");
	for (const other of ['<html>', '[1]', '"x"', 'null', '{}']) {
		vi.stubGlobal('fetch', async () => new Response(other));
		await expect(anki.isConnected()).rejects.toThrow('like AnkiConnect');
	}
});

it('says what to do when the learner has refused', async () => {
	answers.requestPermission = () => ({ permission: 'denied' });
	await expect(anki.connect()).rejects.toThrow('ignoreOriginList');
});

it('sends each note once, with its cards and only the fields that are set up', async () => {
	await anki.sync();
	const values = { type: 2, queue: 2, interval: 30, reps: 5, lapses: 1 };
	const fields = { Expression: '水', Meaning: 'water' };
	expect(sent).toEqual([
		{
			path: '/api/anki/sync',
			body: {
				last_sync: 8,
				decks: [
					{
						...MAPPING,
						notes: [
							{ id: 1, fields, cards: [values, values] },
							{ id: 2, fields, cards: [values] }
						]
					}
				]
			}
		}
	]);
	expect(asked[0].params.query).toBe('deck:"My \\"N5\\"\\_\\*" note:"Vocab"');
	expect(asked[1].params).toEqual({ cards: [10, 11, 20], fields: [...anki.CARD_KEYS] });
});

it('starts with no sync before it', async () => {
	backend['/api/vocab/stats'] = { last_sync: null };
	await anki.sync();
	expect(sent[0].body).toMatchObject({ last_sync: null });
});

it('leaves a missing field to the backend, which names it, and skips deleted cards', async () => {
	backend['/api/anki/mappings'] = [{ ...MAPPING, meaning_field: 'Gone' }];
	answers.cardsInfo = () => [{}, card(2)];
	await anki.sync();
	expect(sent[0].body.decks[0].notes).toMatchObject([{ id: 2, fields: { Expression: '水' } }]);
	expect(JSON.stringify(sent[0].body)).not.toContain('Audio');
});

it('asks for the cards in batches', async () => {
	answers.findCards = () => Array.from({ length: 501 }, (_, i) => i);
	answers.cardsInfo = ({ cards }: { cards: number[] }) => cards.map((id) => card(id));
	await anki.sync();
	expect(asked.map((a) => (a.params.cards as number[])?.length)).toEqual([undefined, 250, 250, 1]);
	expect(sent[0].body.decks[0].notes).toHaveLength(501);
});

it('reads from an AnkiConnect without the fields option', async () => {
	const answer = answers.cardsInfo;
	answers.cardsInfo = (params) => ('fields' in params ? refuse('unexpected argument')() : answer(params));
	await anki.sync();
	expect(sent[0].body.decks[0].notes).toHaveLength(2);
});

it('sends nothing when Anki closes in the middle', async () => {
	backend['/api/anki/mappings'] = [MAPPING, { ...MAPPING, id: 4, deck: 'Second' }];
	answers.findCards = ({ query }: { query: string }) => {
		if (query.includes('Second')) throw new TypeError('Failed to fetch');
		return [10];
	};
	await expect(anki.sync()).rejects.toThrow(anki.AnkiUnreachable);
	expect(sent).toEqual([]);
});

it('shortens a very long field without leaving half a character', async () => {
	const start = 'a'.repeat(FIELD_MAX - 3);
	const whole = '水'.repeat(FIELD_MAX / 3);
	answers.cardsInfo = () => [card(1, {}, { Expression: whole, Meaning: `${start}😀 and more` }), card(2, {}, { Expression: `${whole}水` })];
	await anki.sync();
	const [first, second] = sent[0].body.decks[0].notes as { fields: Record<string, string> }[];
	expect(first.fields).toEqual({ Expression: whole, Meaning: start });
	expect(second.fields.Expression).toBe(whole);
});

it('keeps the text of a long field behind an image, styles and attributes', async () => {
	const long = 'x'.repeat(FIELD_MAX);
	const Expression = `<img src="data:image/png;base64,${long}"><style>.a{${long}}</style><b class="${long}">水</b><br>`;
	answers.cardsInfo = () => [card(1, {}, { Expression })];
	await anki.sync();
	expect(sent[0].body.decks[0].notes).toMatchObject([{ fields: { Expression: '<img><b>水</b><br>' } }]);
});

it('is not held up by tags that are never closed', async () => {
	answers.cardsInfo = () => [card(1, {}, { Meaning: '<a'.repeat(10_000) })];
	const start = performance.now();
	await anki.sync();
	expect(performance.now() - start).toBeLessThan(2000);
});

it('keeps a sync that is too large in the browser', async () => {
	const long = '水'.repeat(FIELD_MAX);
	answers.findCards = () => Array.from({ length: SYNC_MAX_BYTES / FIELD_MAX }, (_, i) => i);
	answers.cardsInfo = ({ cards }: { cards: number[] }) => cards.map((id) => card(id, {}, { Meaning: long }));
	await expect(anki.sync()).rejects.toThrow('too large');
	expect(sent).toEqual([]);
});
