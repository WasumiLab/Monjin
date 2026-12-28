import { expect, test } from 'vitest';
import { nextPart, nextPoint, progress } from './parts.ts';
import type { Part, PointRow } from './types.ts';

const part = (name: Part['part'], changes: Partial<Part> = {}): Part => ({
	part: name,
	open: true,
	started: false,
	done: 0,
	total: 8,
	growth: 0,
	moss: 0,
	...changes
});
const DONE = { started: true, done: 8, growth: 3 };
const point = (id: string, ...parts: Part[]): PointRow => ({ id, title: id, pattern: [], parts });

test('what a part says about itself', () => {
	expect(progress(part('mix', { open: false }))).toBe('Opens after both');
	expect(progress(part('plain'))).toBe('8 exercises');
	expect(progress(part('plain', { started: true, done: 3 }))).toBe('3 of 8');
	expect(progress(part('plain', DONE))).toBe('Done');
	expect(progress(part('plain', { ...DONE, done: 7, moss: 2 }))).toBe('1 new exercise');
});

test('a closed part is never next, one with new exercises is', () => {
	const closed = part('mix', { open: false });
	expect(nextPart([part('polite', DONE), part('plain', DONE), closed])).toBeUndefined();
	expect(nextPart([part('polite', { ...DONE, done: 7, moss: 2 }), closed])?.part).toBe('polite');
});

test('polite comes first in every point, then the rest', () => {
	const first = point('a', part('polite', DONE), part('plain'));
	expect(nextPoint([first, point('b', part('polite'))])?.id).toBe('b');
	expect(nextPoint([point('0', part('polite', DONE)), first])?.id).toBe('a');
	expect(nextPoint([point('0', part('polite', DONE))])).toBeUndefined();
});
