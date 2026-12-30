/** Placing the blocks of an answer. A block is known by its place in the `options` of the exercise. */

/**
 * `at` counts without the block that moves. With `single`, there is room for one block, and a new one takes the
 * place of the old one.
 */
export function put(placed: number[], block: number, at: number, single: boolean): number[] {
	const rest = single ? [] : takeOut(placed, block);
	return [...rest.slice(0, at), block, ...rest.slice(at)];
}

export const takeOut = (placed: number[], block: number) => placed.filter((b) => b !== block);

type Box = Pick<DOMRect, 'left' | 'right' | 'top' | 'bottom'>;

/** Before which of the boxes a point is, read like text in one or more lines. */
export function indexAt(boxes: Box[], x: number, y: number): number {
	if (!boxes.length) return 0;
	// Slightly above the first line or below the last one still means that line.
	const line = Math.min(Math.max(y, boxes[0].top), boxes[boxes.length - 1].bottom);
	const after = boxes.findIndex((b) => line < b.top || (line <= b.bottom && x < (b.left + b.right) / 2));
	return after < 0 ? boxes.length : after;
}

/** A finger rarely hits the line exactly. */
const SLACK = 16;

export const isNear = (box: Box, x: number, y: number) =>
	x >= box.left - SLACK && x <= box.right + SLACK && y >= box.top - SLACK && y <= box.bottom + SLACK;
