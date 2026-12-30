/** The parts of a grammar point: polite, plain and the mix of both. */

import { count } from './text.ts';
import type { Part, PointRow } from './types.ts';

export const PART_NAMES = { polite: 'Polite', plain: 'Plain', mix: 'Mix' };

/** Nothing left to do. An earned mark can get new exercises later. */
export const isDone = (part: Part) => part.growth === 3 && !part.moss;

export function progress(part: Part): string {
	if (!part.open) return 'Opens after both';
	if (part.moss) return count(part.total - part.done, 'new exercise');
	if (isDone(part)) return 'Done';
	return part.started ? `${part.done} of ${part.total}` : count(part.total, 'exercise');
}

/** What a reset can take back, and the lessons each choice covers. A choice that would do the same as another
 * one is left out: after the last lesson, there is nothing. */
export function resetChoices(points: PointRow[], id: string) {
	const from = points.findIndex((p) => p.id === id);
	const [here, onward] = [points.slice(from, from + 1), points.slice(from)];
	const between = onward.length > 1 && onward.length < points.length;
	return [
		{ scope: 'only', label: 'Only this lesson', points: here },
		...(between ? [{ scope: 'onward', label: 'This lesson and all after it', points: onward }] : []),
		...(points.length > 1 ? [{ scope: 'all', label: 'All lessons', points }] : [])
	];
}

export const isStarted = (point: PointRow) => point.parts.some((p) => p.started || p.growth > 0);

/** The part to go on with, if one is left. */
export const nextPart = (parts: Part[]) => parts.find((p) => p.open && !isDone(p));

/** Polite is enough to go on, so the other parts are only suggested once polite is finished everywhere. */
export function nextPoint(points: PointRow[]): PointRow | undefined {
	return points.find((p) => p.parts[0].growth < 3) ?? points.find((p) => nextPart(p.parts));
}
