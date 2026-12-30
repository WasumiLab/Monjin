import { expect, test } from 'vitest';
import { indexAt, isNear, put, takeOut } from './arrange.ts';

test('a block goes where it is dropped, and only once', () => {
	expect(put([0, 1], 2, 1, false)).toEqual([0, 2, 1]);
	expect(put([0, 1], 2, 2, false)).toEqual([0, 1, 2]);
	expect(put([0, 1, 2], 0, 2, false)).toEqual([1, 2, 0]);
	expect(put([0, 1, 2], 2, 0, false)).toEqual([2, 0, 1]);
});

test('a gap has room for one', () => {
	expect(put([], 1, 0, true)).toEqual([1]);
	expect(put([1], 2, 0, true)).toEqual([2]);
	expect(takeOut([2], 2)).toEqual([]);
});

const box = (left: number, top: number) => ({ left, right: left + 40, top, bottom: top + 30 });
// Two lines, as on a phone.
const BOXES = [box(0, 0), box(50, 0), box(0, 40)];

test.each([
	[10, 15, 0],
	[30, 15, 1],
	[60, 15, 1],
	[200, 15, 2],
	[10, 55, 2],
	[30, 55, 3],
	// Between and outside the lines.
	[60, -10, 1],
	[10, 80, 2],
	[30, 80, 3],
	[200, 35, 2]
])('dropped at %i, %i it comes before block %i', (x, y, index) => {
	expect(indexAt(BOXES, x, y)).toBe(index);
});

test('an empty line has one place', () => expect(indexAt([], 5, 5)).toBe(0));

test('near is enough to hit', () => {
	expect(isNear(box(0, 0), 50, 40)).toBe(true);
	expect(isNear(box(0, 0), 60, 15)).toBe(false);
	expect(isNear(box(0, 0), 20, 60)).toBe(false);
});
