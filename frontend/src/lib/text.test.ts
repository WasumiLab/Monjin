import { describe, expect, it } from 'vitest';
import { query } from './api.ts';
import { count, isSubmitEnter, when } from './text.ts';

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
	it('reads a time without a zone as UTC', () => {
		expect(when('2026-12-24T11:45:00', now)).toBe('15 min ago');
		expect(when('2026-12-24T12:00:00', now)).toBe('just now');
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
