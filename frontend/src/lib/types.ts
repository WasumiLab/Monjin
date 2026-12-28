/** The backend's answers. Keep in step with backend/app/schemas/. */

export const NAME_MIN = 2;
export const NAME_MAX = 32;
export const PASSWORD_MIN = 10;
export const PASSWORD_MAX = 200;
export const STAYS_FOR_DAYS = 30;
export const SYNC_MAX_BYTES = 40_000_000;
export const FIELD_MAX = 3_000;

export interface Account {
	id: number;
	name: string;
	is_admin: boolean;
	/** This browser's login, to sign out exactly that one. */
	login: number;
}

export interface ListedAccount {
	id: number;
	name: string;
	created_at: string;
}

export interface Invitation {
	id: number;
	makes_admin: boolean;
	created_at: string;
	expires_at: string;
}

export interface Link {
	id: number;
	url: string;
	expires_at: string;
}

export const VOCAB_STATES = ['new', 'learning', 'young', 'mature'] as const;
export type VocabState = (typeof VOCAB_STATES)[number];

export interface NoteTypeIn {
	name: string;
	cards: number;
	fields: string[];
	sample: Record<string, string>;
}

export interface NoteType extends NoteTypeIn {
	guess_word: string | null;
	guess_reading: string | null;
	guess_meaning: string | null;
}

export interface MappingIn {
	deck: string;
	note_type: string;
	word_field: string;
	reading_field: string | null;
	meaning_field: string;
}

export interface Mapping extends MappingIn {
	id: number;
}

export interface CardIn {
	type: number;
	queue: number;
	interval: number;
	reps: number;
	lapses: number;
}

export interface NoteIn {
	id: number;
	fields: Record<string, string>;
	cards: CardIn[];
}

export interface DeckIn extends Mapping {
	notes: NoteIn[];
}

export interface SyncIn {
	last_sync: number | null;
	decks: DeckIn[];
}

export interface SyncRun {
	id: number;
	finished_at: string;
	added: number;
	updated: number;
	removed: number;
	skipped: number;
	total: number;
}

export interface Vocab {
	id: number;
	word: string;
	reading: string | null;
	meaning: string;
	state: VocabState;
	interval_days: number;
	lapses: number;
	suspended: boolean;
}

export interface VocabPage {
	items: Vocab[];
	total: number;
}

export interface VocabStats {
	counts: Record<VocabState, number>;
	total: number;
	last_sync: SyncRun | null;
}

export type Script = 'hiragana' | 'katakana';

export interface ProfileIn {
	hiragana: 'none' | 'some' | 'most' | 'all';
	katakana: 'none' | 'some' | 'most' | 'all';
	kanji: 'none' | 'some' | 'hundreds' | 'many';
	grammar: 'none' | 'basics' | 'n5' | 'n4';
	goal: 'talk' | 'travel' | 'read' | 'media' | 'exam';
	minutes_per_day: number;
	furigana: 'all' | 'unknown' | 'off';
}

export interface Assessment {
	skill: string;
	correct: number;
	total: number;
	taken_at: string;
}

export interface Profile {
	stated: (ProfileIn & { updated_at: string }) | null;
	measured: Assessment[];
}

export interface KanaResult {
	char: string;
	correct: boolean;
	expected: string;
}

export interface KanaCheck {
	results: KanaResult[];
}

export interface Piece {
	text: string;
	reading: string | null;
}

export interface PointRow {
	id: string;
	title: string;
	pattern: string;
	state: 'new' | 'started' | 'done';
}

export interface Point extends PointRow {
	rule: Piece[][];
	examples: { polite: Piece[]; plain: Piece[] | null; english: string }[];
	now: string;
}

export interface Exercise {
	id: string;
	kind: 'choose' | 'order' | 'type';
	style: 'polite' | 'plain';
	english: string;
	sentence: Piece[];
	options: Piece[][];
	using: string | null;
	note: string | null;
	word: { id: string; reading: string; meaning: string; known: boolean } | null;
	turn: number;
}

export interface Lesson {
	exercise: Exercise | null;
	/** In right answers: a new exercise needs more than one. */
	done: number;
	total: number;
}

export interface Graded {
	result: 'right' | 'other_style' | 'wrong';
	solution: Piece[];
	why: Piece[];
}
