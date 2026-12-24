/** The backend's answers. Keep in step with backend/app/schemas/. */

export const VOCAB_STATES = ['new', 'learning', 'young', 'mature'] as const;
export type VocabState = (typeof VOCAB_STATES)[number];

export interface AnkiStatus {
	connected: boolean;
	url: string;
	error: string | null;
}

export interface NoteType {
	name: string;
	cards: number;
	fields: string[];
	sample: Record<string, string>;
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

export interface SyncRun {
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
