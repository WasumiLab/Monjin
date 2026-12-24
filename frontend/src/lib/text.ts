/** Small helpers for input and display. */

/**
 * True when Enter should submit. With the Japanese keyboard, the first Enter only confirms
 * the kanji being typed: `isComposing` covers that, and Safari reports it as key code 229.
 */
export function isSubmitEnter(e: Pick<KeyboardEvent, 'key' | 'isComposing' | 'keyCode'>): boolean {
	return e.key === 'Enter' && !e.isComposing && e.keyCode !== 229;
}

export function when(time: string, now = new Date()): string {
	const date = new Date(time);
	const minutes = Math.round((now.getTime() - date.getTime()) / 60_000);
	if (minutes < 1) return 'just now';
	if (minutes < 60) return `${minutes} min ago`;
	const clock = date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
	if (date.toDateString() === now.toDateString()) return `today at ${clock}`;
	return `${date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })} at ${clock}`;
}

export function count(n: number, one: string): string {
	return `${n.toLocaleString('en')} ${n === 1 ? one : `${one}s`}`;
}
