<script lang="ts" module>
	function spiral(turns: number): string {
		return Array.from({ length: Math.round(turns * 40) + 1 }, (_, i) => {
			const angle = (i / 40) * 2 * Math.PI - Math.PI / 2;
			const r = 2 + (i / 40) * 6.2;
			return `${i ? 'L' : 'M'}${(r * Math.cos(angle)).toFixed(2)} ${(r * Math.sin(angle)).toFixed(2)}`;
		}).join('');
	}

	function petals(count: number, radius: number, r: number): string {
		return Array.from({ length: count + 1 }, (_, i) => {
			const angle = (i / count) * 2 * Math.PI - Math.PI / 2;
			const at = `${(radius * Math.cos(angle)).toFixed(2)} ${(radius * Math.sin(angle)).toFixed(2)}`;
			return i ? `A${r} ${r} 0 0 1 ${at}` : `M${at}`;
		}).join('');
	}

	const SPIRALS = [spiral(1.2), spiral(2.4)];
	const PETALS = petals(8, 19, 8);
	const FERN = Array.from({ length: 8 }, (_, i) => {
		const y = -(i + 1) * 2.1;
		const l = 5.5 - (i + 1) * 0.55;
		const leaf = (s: number) =>
			`M.6 ${y}q${s * l * 0.6} -2.5 ${s * l} -1.5q${-s * l * 0.5} 2 ${-s * l} 1.5`;
		return { d: leaf(1) + leaf(-1), fill: i % 2 ? '#51694f' : '#45604b' };
	});
</script>

<script lang="ts">
	import { moss as growing } from '#lib/components/drawings/moss.ts';
	import type { Part } from '#lib/types.ts';

	/** The mark for a part. `small`: in a list, with fewer shapes. `draws`: it is drawn while one looks. */
	let {
		part,
		small = false,
		draws = false,
		class: className
	}: { part: Pick<Part, 'growth' | 'moss'>; small?: boolean; draws?: boolean; class?: string } = $props();

	const over = $derived(part.moss ? growing(part.moss === 1 ? 1 : 2, small) : undefined);
</script>

<svg viewBox="-34 -32 68 68" aria-hidden="true" class={className}>
	<g fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
		{#if part.growth < 3}
			<!-- What it will become. -->
			<path d={PETALS} class="stroke-border" />
			{#if part.growth < 2}<path d={SPIRALS[1]} class="stroke-border" />{/if}
		{/if}
		<g class="stroke-seal" opacity={part.moss === 2 ? 0.42 : part.moss === 1 ? 0.7 : 1}>
			{#if part.growth}<path d={SPIRALS[part.growth === 1 ? 0 : 1]} pathLength="1" class={{ draws }} />{/if}
			{#if part.growth === 3}<path d={PETALS} pathLength="1" class={['petals', { draws }]} />{/if}
		</g>
	</g>
	{#if over}
		{#each over.ferns as [x, y, angle, size] (x)}
			<g transform="translate({x} {y}) rotate({angle}) scale({size})">
				<path d="M0 0Q2 -9 0 -19" fill="none" stroke="#36493a" stroke-width=".9" />
				{#each FERN as { d, fill } (d)}<path {d} {fill} />{/each}
			</g>
		{/each}
		{#each over.ground as [x, y, width, height] (x)}<ellipse cx={x} cy={y} rx={width} ry={height} fill="#36493a" />{/each}
		{#each over.tufts as { x, y, r, fill }, i (i)}<circle cx={x} cy={y} {r} {fill} />{/each}
		{#each over.blades as [x, y, sideways, height] (x)}
			<path
				d="M{x} {y}q{sideways * 0.2} {-height * 0.6} {sideways} {-height}"
				fill="none"
				stroke="#768c66"
				stroke-width=".8"
				stroke-linecap="round"
			/>
		{/each}
		{#each over.mushrooms as [x, y, size, angle] (x)}
			<g transform="translate({x} {y}) rotate({angle}) scale({size})">
				<path d="M-1 0Q-.5 -4 -.8 -7h1.6Q.5 -4 1 0Z" fill="#cfc4ae" />
				<path
					d="M-5 -6.5Q-4.5 -12.5 0 -12.5Q4.5 -12.5 5 -6.5Q0 -8 -5 -6.5Z"
					fill="#8a6a50"
					stroke="#5e4636"
					stroke-width=".4"
				/>
			</g>
		{/each}
	{/if}
</svg>

<style>
	.draws {
		stroke-dasharray: 1;
		animation: draw 0.9s ease-in-out backwards;
	}
	.petals.draws {
		animation-delay: 0.8s;
	}
	@keyframes draw {
		from {
			stroke-dashoffset: 1;
		}
	}
</style>
