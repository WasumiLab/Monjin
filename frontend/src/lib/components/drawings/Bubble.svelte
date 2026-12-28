<script lang="ts">
	import type { Piece } from '#lib/types.ts';

	/** A speech bubble whose tail points at `x`. `shift` moves the rest of it, away from the picture's edge.
	SVG has no furigana, so the readings are placed by hand. */
	let { x, text, shift = 0 }: { x: number; text: Piece[]; shift?: number } = $props();

	// Kana, kanji and Japanese punctuation are all exactly one square wide.
	const SIZE = 18;
	const BOTTOM = 23;

	const all = $derived(text.map((p) => p.text).join(''));
	const readings = $derived(
		text.flatMap((p, i) => {
			const before = text.slice(0, i).reduce((n, q) => n + q.text.length, 0);
			return p.reading ? [{ reading: p.reading, middle: before + p.text.length / 2 }] : [];
		})
	);
	const width = $derived(all.length * SIZE + 24);
	const height = $derived(readings.length ? 44 : 34);
	const left = $derived(x + shift - width / 2);
</script>

<rect x={left} y={BOTTOM - height} {width} {height} rx="12" fill="#fff" stroke="#8a8f99" />
<path d="M{x - 7} {BOTTOM - 0.6}L{x} {BOTTOM + 11}L{x + 7} {BOTTOM - 0.6}" fill="#fff" stroke="#8a8f99" />
<g lang="ja" fill="#1d2433" text-anchor="middle" font-family="'Hiragino Sans','Yu Gothic','Noto Sans JP',sans-serif">
	{#each all as sign, i (i)}
		<text x={left + 12 + (i + 0.5) * SIZE} y={BOTTOM - 10} font-size={SIZE} font-weight="500">{sign}</text>
	{/each}
	{#each readings as { reading, middle } (middle)}
		<text x={left + 12 + middle * SIZE} y={BOTTOM - 29} font-size="10">{reading}</text>
	{/each}
</g>
