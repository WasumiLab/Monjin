/**
 * The Anki on the learner's computer, through the AnkiConnect add-on, which answers while Anki is open.
 * The page asks it and sends the cards to Monjin, because a server can't reach the learner's computer.
 */

import { api } from './api.ts';
import { FIELD_MAX, SYNC_MAX_BYTES } from './types.ts';
import type { CardIn, Mapping, NoteIn, NoteType, NoteTypeIn, SyncIn, SyncRun, VocabStats } from './types.ts';

/** None of them changes anything in Anki. */
export const READ_ACTIONS = ['version', 'deckNames', 'modelNames', 'modelFieldNames', 'findCards', 'cardsInfo'] as const;
/** The one exception: it adds this website to AnkiConnect's settings, after asking the learner in Anki. */
const ASK = 'requestPermission';
const ALLOWED = new Set<string>([...READ_ACTIONS, ASK]);

/** What we use of a card. Without this list, Anki also renders the question and answer of every card. */
export const CARD_KEYS = ['note', 'fields', 'type', 'interval', 'queue', 'reps', 'lapses'] as const;
/** Anki stands still for the learner while it answers one request. */
const BATCH = 250;
const READ_TIMEOUT = 60_000;
/** Asked while a page is loading, so it gives up early. */
const VERSION_TIMEOUT = 3_000;
/** Somebody has to find the question in Anki and answer it. */
const ASK_TIMEOUT = 120_000;

/** The port belongs to this computer and not to the account, so it stays in this browser. */
const PORT = `${import.meta.env.MONJIN_DB_NAME}-anki-port`;
export const DEFAULT_PORT = Number(import.meta.env.MONJIN_ANKI_PORT);

export const isPort = (value: unknown): value is number =>
	Number.isInteger(value) && Number(value) >= 1 && Number(value) <= 65_535;

export function port(): number {
	const stored = Number(localStorage.getItem(PORT));
	return isPort(stored) ? stored : DEFAULT_PORT;
}

export function usePort(value: number) {
	// The usual one isn't kept: it would win if the usual one changes.
	if (value === DEFAULT_PORT) localStorage.removeItem(PORT);
	else localStorage.setItem(PORT, String(value));
}

export class AnkiError extends Error {}

/** Anki is closed, listens on another port or doesn't know this website. A browser doesn't say which. */
export class AnkiUnreachable extends AnkiError {}

/** AnkiConnect understood the request and refused it. */
class AnkiRefused extends AnkiError {}

/** Only exported for the test: everything else goes through the functions below. */
export async function call<T>(action: string, params: object = {}, timeout = READ_TIMEOUT): Promise<T> {
	if (!ALLOWED.has(action)) throw new Error(`'${action}' is not an allowed AnkiConnect action`);
	const at = port();
	let text: string;
	try {
		const res = await fetch(`http://127.0.0.1:${at}`, {
			method: 'POST',
			// Without a content type for JSON, which would make the browser send another request before this one.
			body: JSON.stringify({ action, version: 6, params }),
			credentials: 'omit',
			signal: AbortSignal.timeout(timeout)
		});
		text = await res.text();
	} catch (e) {
		if (e instanceof Error && e.name === 'TimeoutError')
			throw new AnkiError("Anki is open but doesn't answer. Close any open window in Anki and try again.");
		throw new AnkiUnreachable(`Can't reach Anki on port ${at}. Is it open, with AnkiConnect set to this port?`);
	}
	let answer: { result?: T; error?: unknown } | null;
	try {
		answer = JSON.parse(text);
	} catch {
		answer = null;
	}
	if (typeof answer !== 'object' || answer?.result === undefined)
		throw new AnkiError(`The program on port ${at} doesn't answer like AnkiConnect.`);
	if (answer.error) throw new AnkiRefused(`Anki reported: ${answer.error}`);
	return answer.result;
}

/** Whether Anki answers to this website already. Never opens a question in Anki. */
export async function isConnected(): Promise<boolean> {
	try {
		await call('version', {}, VERSION_TIMEOUT);
		return true;
	} catch (e) {
		if (e instanceof AnkiUnreachable) return false;
		throw e;
	}
}

/** Lets Anki ask the learner about this website, unless it already knows it. */
export async function connect(): Promise<void> {
	const { permission } = await call<{ permission: string }>(ASK, {}, ASK_TIMEOUT);
	if (permission !== 'granted')
		throw new AnkiError(
			'Anki was told to refuse this website. Press Connect and choose Yes in Anki. If Anki no longer asks, remove this website from "ignoreOriginList" in AnkiConnect\'s settings.'
		);
}

export const decks = async () => (await call<string[]>('deckNames')).sort();

/** An Anki search term taken literally: *, _, \ and quotes have a meaning in a search. */
const quote = (value: string) => `"${value.replace(/[\\"*_]/g, '\\$&')}"`;

/** Cards in this deck and its subdecks. */
const findCards = (deck: string, noteType: string) =>
	call<number[]>('findCards', { query: `deck:${quote(deck)} note:${quote(noteType)}` });

interface Card extends CardIn {
	note: number;
	fields: Record<string, { value: string }>;
}

async function* cardsInfo(ids: number[]): AsyncGenerator<Card> {
	for (let i = 0; i < ids.length; i += BATCH) {
		const cards = ids.slice(i, i + BATCH);
		const found = await call<(Card | Record<string, never>)[]>('cardsInfo', { cards, fields: CARD_KEYS }).catch((e) => {
			// An AnkiConnect from before the `fields` option refuses it.
			if (e instanceof AnkiRefused) return call<Card[]>('cardsInfo', { cards });
			throw e;
		});
		// A card deleted since findCards comes back as {}.
		for (const card of found) if ('note' in card) yield card as Card;
	}
}

const encoder = new TextEncoder();
const decoder = new TextDecoder();
const buffer = new Uint8Array(FIELD_MAX);

/**
 * Some cards hold whole dictionary entries. The start is enough. It is measured in bytes, as the limit for a
 * whole sync is, or a deck with long Japanese texts would be three times as large as one with English texts.
 * What is never text goes first: an embedded image in front of the word would otherwise be all that is left.
 */
function shorten(value: string): string {
	if (value.length * 3 <= FIELD_MAX) return value;
	const text = value
		.replace(/<(style|script)\b[^]*?<\/\1>/gi, '')
		.replace(/<(\/?[a-z][^\s>]*)(?:\s[^>]*)?>/gi, '<$1>');
	// Never writes half a character.
	const { written } = encoder.encodeInto(text, buffer);
	return decoder.decode(buffer.subarray(0, written));
}

const contents = (fields: Card['fields'], wanted = Object.keys(fields)) =>
	Object.fromEntries(wanted.filter((name) => Object.hasOwn(fields, name)).map((name) => [name, shorten(fields[name].value)]));

/** The note types used in a deck, each with one sample card. */
export async function noteTypes(deck: string): Promise<NoteType[]> {
	const found: NoteTypeIn[] = [];
	for (const name of await call<string[]>('modelNames')) {
		const ids = await findCards(deck, name);
		if (!ids.length) continue;
		let sample = {};
		for await (const card of cardsInfo(ids.slice(0, 1))) sample = contents(card.fields);
		const fields = await call<string[]>('modelFieldNames', { modelName: name });
		found.push({ name, cards: ids.length, fields, sample });
	}
	return found.length ? api.post<NoteType[]>('/anki/note-types', found) : [];
}

/** The notes of a deck, each with its cards and only the fields that are set up. */
async function notes(deck: Mapping): Promise<NoteIn[]> {
	const wanted = [deck.word_field, deck.reading_field, deck.meaning_field].filter((f) => f !== null);
	const found = new Map<number, NoteIn>();
	for await (const { note, fields, type, queue, interval, reps, lapses } of cardsInfo(
		await findCards(deck.deck, deck.note_type)
	)) {
		if (!found.has(note)) found.set(note, { id: note, fields: contents(fields, wanted), cards: [] });
		found.get(note)!.cards.push({ type, queue, interval, reps, lapses });
	}
	return [...found.values()];
}

/**
 * Reads everything before it sends anything, so a sync that breaks off changes nothing. The backend compares
 * the decks and the last sync with its own: they may have changed while Anki was read.
 */
export async function sync(): Promise<SyncRun> {
	const [mappings, { last_sync }] = await Promise.all([
		api.get<Mapping[]>('/anki/mappings'),
		api.get<VocabStats>('/vocab/stats')
	]);
	const read: SyncIn = { last_sync: last_sync?.id ?? null, decks: [] };
	for (const deck of mappings) read.decks.push({ ...deck, notes: await notes(deck) });
	// The backend refuses it too. But it hangs up during the upload, which looks like a lost connection.
	if (new Blob([JSON.stringify(read)]).size > SYNC_MAX_BYTES)
		throw new AnkiError('Your decks are too large for one sync. Choose a shorter field for the meaning, or remove a deck. Nothing was changed.');
	return api.post<SyncRun>('/anki/sync', read);
}
