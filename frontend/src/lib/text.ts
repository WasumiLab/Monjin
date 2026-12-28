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
	if (date.toDateString() === now.toDateString()) return `today at ${clock(date)}`;
	return moment(time);
}

export function moment(time: string): string {
	const date = new Date(time);
	const day = date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
	return `${day} at ${clock(date)}`;
}

function clock(date: Date): string {
	return date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
}

export function count(n: number, one: string): string {
	return `${n.toLocaleString('en')} ${n === 1 ? one : `${one}s`}`;
}

/** Splits a text into Japanese and other parts, so that only the Japanese ones are marked as such. */
export function byScript(text: string): { text: string; japanese: boolean }[] {
	return text
		.split(/([\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]+)/)
		.map((part, i) => ({ text: part, japanese: i % 2 === 1 }))
		.filter((part) => part.text);
}

/** True for "desu" and for what a Japanese keyboard leaves of it, "ｄ": nothing that could be an answer. */
export function hasLatinLetters(text: string): boolean {
	return /[a-z]/i.test(text.normalize('NFKC'));
}
