<script lang="ts">
	import Animal from '#lib/components/drawings/Animal.svelte';
	import Bubble from '#lib/components/drawings/Bubble.svelte';
	import type { Scene, Style } from '#lib/types.ts';

	let {
		picture,
		style,
		says
	}: {
		picture: NonNullable<Scene['picture']>;
		style: Style;
		says: Scene['says'];
	} = $props();

	const id = $props.id();
	const other = $derived(style === 'polite' ? 'cat' : 'tanuki');

	const FLOOR = 250;
	const COUNTER = 170;
	/** Where the one stands whom the learner talks to. */
	const OTHER = 428;
	const TEA = '#a9cf86';
	const WATER = '#b9d9f2';

	// The picture keeps its height and shows more or less at its sides. In the middle are the two who talk.
	const WIDTH = 900;
	const LEFT = 328 - WIDTH / 2;

	/** A counter to stand behind, or a small table. */
	const counter = $derived(style === 'polite' ? 165 : 52);
	const tells = $derived(picture === 'tell');
</script>

{#snippet bottle(x: number, y: number, colour: string)}
	<g transform="translate({x} {y})" stroke="#5c6470">
		<rect x="-4" y="-36" width="8" height="6" rx="1.5" fill="#fff" />
		<path d="M-4 -30h8q5 3 5 9v18q0 3 -3 3h-12q-3 0 -3 -3v-18q0 -6 5 -9z" fill={colour} />
		<rect x="-9" y="-18" width="18" height="9" fill="#fff" stroke-width=".7" />
	</g>
{/snippet}

{#snippet riceBall(x: number, y: number)}
	<path d="M{x} {y - 24}l13 24h-26z" fill="#fff" stroke="#5c6470" stroke-width="1.5" stroke-linejoin="round" />
	<rect x={x - 5} y={y - 9} width="10" height="9" fill="#2f3a34" />
{/snippet}

{#snippet shelf(x: number)}
	<g transform="translate({x} 0)">
		<rect y="84" width="118" height="166" rx="4" fill="#d9c3a0" stroke="#8a6f45" />
		{#each [[92, 46], [146, 46], [200, 42]] as [y, height] (y)}
			<rect x="8" {y} width="102" {height} fill="#f7f1e4" />
		{/each}
		{#each [TEA, WATER, TEA, '#c99a6b'] as colour, i (i)}{@render bottle(25 + i * 22, 138, colour)}{/each}
		{#each [WATER, '#f2c46b', '#c99a6b', TEA] as colour, i (i)}{@render bottle(25 + i * 22, 192, colour)}{/each}
		{#each [31, 59, 87] as at (at)}{@render riceBall(at, 236)}{/each}
	</g>
{/snippet}

{#snippet window(x: number, width: number, plane: number)}
	<rect {x} y="62" {width} height="118" rx="4" fill="#cfe6f5" stroke="#7d8b99" stroke-width="3" />
	<path d="M{x + 2} 158H{x + width - 2}V178H{x + 2}z" fill="#b7c3a5" />
	<g transform="translate({plane} 128) scale(.8)" stroke="#5c6b7a" stroke-width="1.5" stroke-linejoin="round">
		<path d="M30 -5L43 -25H51L45 -3z" fill="#c9545a" />
		<path d="M-40 6Q-44 -7 -26 -8H40Q48 -8 47 -2Q45 6 30 8H-30Q-38 8 -40 6z" fill="#fff" />
		<path d="M-4 1L16 19H25L14 1z" fill="#dfe6ec" />
		<path d="M-33 -3h8" stroke="#4f7fb8" stroke-width="3" />
		<path d="M-17 -3h44" stroke="#4f7fb8" stroke-width="2.5" stroke-dasharray="3 4" />
	</g>
{/snippet}

{#snippet box(x: number, y: number)}
	<g transform="translate({x} {y})" stroke="#8a4a5b" stroke-width="1.2" stroke-linejoin="round">
		<rect x="-17" y="-22" width="34" height="22" rx="1.5" fill="#e9a3b1" />
		<path d="M-4 -22h8v22h-8z" fill="#fff6e8" />
		<path d="M0 -22q-13 -11 -12 -2q1 4 12 2q13 -11 12 -2q-1 4 -12 2z" fill="#fff6e8" />
	</g>
{/snippet}

{#snippet partner()}
	<g transform="translate({OTHER} 0) scale(-1 1)">
		<Animal kind={other} asks={tells} arm={tells ? [46, 148] : undefined} />
	</g>
{/snippet}

<div class="@container">
	<!-- The words are below the picture as text. -->
	<svg
		viewBox="{LEFT} -24 {WIDTH} 310"
		preserveAspectRatio="xMidYMid slice"
		aria-hidden="true"
		class="block h-[min(19rem,88cqw)] w-full"
	>
		<rect x={LEFT} y="-24" width={WIDTH} height="310" class="fill-scene-wall" />
		<rect x={LEFT} y={FLOOR} width={WIDTH} height="40" class="fill-scene-floor" />

		{@render shelf(535)}
		{#if style === 'polite'}
			<g transform="translate(110 0)"><Animal kind="tanuki" /></g>
			<!-- Whoever stands behind the counter ends at its top edge. -->
			<clipPath id="{id}-counter"><rect x="300" y="-24" width="250" height={COUNTER + 24} /></clipPath>
			<g clip-path="url(#{id}-counter)">{@render partner()}</g>
		{:else}
			{@render window(0, 150, 92)}
			{@render partner()}
		{/if}
		<rect x="330" y="172" width={counter} height="78" fill="#c9a877" stroke="#8a6f45" />
		<rect x="322" y="164" width={counter + 16} height="12" rx="3" fill="#e3cba3" stroke="#8a6f45" />
		{#if picture === 'ask-water'}{@render bottle(348, 164, WATER)}{/if}
		{#if picture === 'ask-box'}{@render box(350, 164)}{/if}
		<g transform="translate(238 0)">
			<Animal kind="fox" asks={says?.who === 'you'} arm={tells ? undefined : [74, 154]} />
		</g>
		{#if tells}{@render bottle(378, 156, TEA)}{/if}
		{#if says}<Bubble x={says.who === 'you' ? 238 : OTHER} shift={tells ? -12 : 0} text={says.text} />{/if}
	</svg>
</div>
