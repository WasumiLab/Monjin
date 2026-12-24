import type { VocabState } from './types.ts';

/** `fill` is spelled out in full so Tailwind finds the class. */
export const stateInfo: Record<VocabState, { label: string; detail: string; fill: string }> = {
	new: { label: 'New', detail: 'not studied yet', fill: 'bg-state-new' },
	learning: { label: 'Learning', detail: 'in short steps, new or forgotten', fill: 'bg-state-learning' },
	young: { label: 'Young', detail: 'interval under 21 days', fill: 'bg-state-young' },
	mature: { label: 'Mature', detail: 'interval of 21 days or more', fill: 'bg-state-mature' }
};
