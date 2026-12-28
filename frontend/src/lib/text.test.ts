import { describe, expect, it } from 'vitest';
import { query } from './api.ts';
import { byScript, count, hasLatinLetters, isSubmitEnter, when } from './text.ts';

describe('isSubmitEnter', () => {
	it('submits on a plain Enter only', () => {
		expect(isSubmitEnter({ key: 'Enter', isComposing: false, keyCode: 13 })).toBe(true);
		expect(isSubmitEnter({ key: 'a', isComposing: false, keyCode: 65 })).toBe(false);
	});
	it('lets the Japanese keyboard confirm a kanji first', () => {
		expect(isSubmitEnter({ key: 'Enter', isComposing: true, keyCode: 229 })).toBe(false);
		expect(isSubmitEnter({ key: 'Enter', isComposing: false, keyCode: 229 })).toBe(false);
	});
});

describe('when', () => {
	const now = new Date('2026-12-24T12:00:00Z');
	it('shows the time of the place where the reader is', () => {
		expect(when('2026-12-24T11:45:00Z', now)).toBe('15 min ago');
		expect(when('2026-12-24T12:00:00Z', now)).toBe('just now');
		expect(when('2026-12-24T16:30:00Z', new Date('2026-12-24T18:00:00Z'))).toBe('today at 01:30');
		expect(when('2026-12-20T16:30:00Z', now)).toBe('21 Dec 2026 at 01:30');
	});
});

it('leaves empty values out of a query and repeats lists', () => {
	expect(query({ q: '', state: undefined, script: ['a', 'b'], limit: 0 })).toBe('?script=a&script=b&limit=0');
	expect(query()).toBe('');
});

it('counts', () => {
	expect(count(1, 'word')).toBe('1 word');
	expect(count(1200, 'word')).toBe('1,200 words');
});

it('finds the Japanese in an explanation', () => {
	expect(byScript('Put か at the end.')).toEqual([
		{ text: 'Put ', japanese: false },
		{ text: 'か', japanese: true },
		{ text: ' at the end.', japanese: false }
	]);
	expect(byScript('〜は〜です')).toEqual([{ text: '〜は〜です', japanese: true }]);
});

it('notices when the Japanese keyboard is off', () => {
	expect(['desu', 'でｓ', 'DESU'].map(hasLatinLetters)).toEqual([true, true, true]);
	expect(['です', '本。', 'テレビ'].map(hasLatinLetters)).toEqual([false, false, false]);
});
