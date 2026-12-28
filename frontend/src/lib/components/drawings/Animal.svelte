<script lang="ts" module>
	/** The learner is the fox, the friend the tanuki, the staff the cat. */
	export type Animal = 'fox' | 'tanuki' | 'cat';

	const LOOKS = {
		fox: { fur: '#e8893c', line: '#a65a1c', belly: '#fff8ee', paw: '#6b4028' },
		tanuki: { fur: '#b08e6c', line: '#6e5541', belly: '#f1e0c6', paw: '#5d4736' },
		cat: { fur: '#fffaf1', line: '#8d8478', belly: '#fffaf1', paw: '#fffaf1' }
	};
	const SIDES = [-1, 1];
</script>

<script lang="ts">
	/** `asks`: the mouth is open. `arm`: where the paw on the right side reaches to. */
	let {
		kind,
		asks = false,
		arm = [31, 182]
	}: { kind: Animal; asks?: boolean; arm?: [number, number] } = $props();

	const id = $props.id();
	const look = $derived(LOOKS[kind]);
	const nose = $derived({ fox: 105, tanuki: 103, cat: 102 }[kind]);
</script>

{#snippet limb([x, y]: [number, number])}
	{@const d = `M${x < 0 ? -18 : 18} 142L${x} ${y}`}
	<path {d} stroke={look.line} stroke-width="14" stroke-linecap="round" />
	<path {d} stroke={look.paw} stroke-width="11" stroke-linecap="round" />
{/snippet}

{#snippet eyes(x: number, y: number)}
	{#each SIDES as s (s)}
		<circle cx={s * x} cy={y} r="3" fill="#2b2320" />
		<circle cx={s * x + 1} cy={y - 1} r="1" fill="#fff" />
	{/each}
{/snippet}

{#if kind === 'fox'}
	<path
		d="M-16 236Q-58 238 -56 196Q-55 176 -44 164Q-32 186 -34 200Q-32 214 -14 214Z"
		fill={look.fur}
		stroke={look.line}
		stroke-width="1.5"
	/>
	<path d="M-55.5 190Q-54 174 -44 164Q-36 178 -34.5 190Q-45 184 -55.5 190Z" fill={look.belly} />
{:else if kind === 'tanuki'}
	<clipPath id="{id}-tail"><ellipse cx="-38" cy="222" rx="24" ry="13" transform="rotate(24 -38 222)" /></clipPath>
	<ellipse cx="-38" cy="222" rx="24" ry="13" transform="rotate(24 -38 222)" fill={look.fur} />
	<g clip-path="url(#{id}-tail)">
		<rect x="-70" y="195" width="20" height="60" transform="rotate(24 -38 222)" fill={look.paw} />
	</g>
	<ellipse
		cx="-38"
		cy="222"
		rx="24"
		ry="13"
		transform="rotate(24 -38 222)"
		fill="none"
		stroke={look.line}
		stroke-width="1.5"
	/>
{/if}
{@render limb([-31, 182])}
{#each SIDES as s (s)}
	<ellipse cx={s * 12} cy="246" rx="12" ry="6" fill={look.paw} stroke={look.line} stroke-width="1.5" />
{/each}
<path
	d="M-20 122Q-34 190 -24 240Q0 248 24 240Q34 190 20 122Z"
	fill={look.fur}
	stroke={look.line}
	stroke-width="1.5"
/>
<ellipse cy="192" rx="17" ry="40" fill={look.belly} />
{#if kind === 'cat'}
	<path d="M-16 146h32l8 92q-24 8 -48 0z" fill="#2f6f5b" />
	<rect x="-10" y="188" width="20" height="14" rx="2" fill="none" stroke="#bfe0d3" stroke-width="1.5" />
{/if}
{@render limb(arm)}

{#if kind === 'cat'}
	<rect x="-21" y="118" width="42" height="7" rx="3.5" fill="#c23b22" />
	<circle cy="127" r="5" fill="#f0c04a" stroke="#9a7414" />
{:else}
	{@const scarf = kind === 'fox' ? '#4f7fb8' : '#5f9a63'}
	<rect x="-23" y="117" width="46" height="13" rx="6.5" fill={scarf} />
	<path d="M-16 126l-5 26h12l3 -24z" fill={scarf} />
{/if}

{#if kind === 'fox'}
	{#each SIDES as s (s)}
		<path
			d="M{s * 28} 84L{s * 26} 42L{s * 4} 66Z"
			fill={look.fur}
			stroke={look.line}
			stroke-width="1.5"
			stroke-linejoin="round"
		/>
		<path d="M{s * 24} 70L{s * 23} 51L{s * 12} 64Z" fill="#5a3524" />
	{/each}
	<path
		d="M-31 86Q-28 62 0 62Q28 62 31 86Q31 104 0 121Q-31 104 -31 86Z"
		fill={look.fur}
		stroke={look.line}
		stroke-width="1.5"
	/>
	<path d="M-30.5 90Q-10 88 0 103Q10 88 30.5 90Q28 106 0 120Q-28 106 -30.5 90Z" fill={look.belly} />
	{@render eyes(12, 88)}
{:else if kind === 'tanuki'}
	{#each SIDES as s (s)}
		<circle cx={s * 22} cy="70" r="10" fill={look.line} stroke="#4a382c" stroke-width="1.5" />
		<circle cx={s * 22} cy="71" r="5" fill="#d8bfa0" />
	{/each}
	<ellipse cy="93" rx="32" ry="27" fill={look.fur} stroke={look.line} stroke-width="1.5" />
	{#each SIDES as s (s)}
		<ellipse cx={s * 15} cy="95" rx="12" ry="8.5" transform="rotate({s * 22} {s * 15} 95)" fill="#4a382c" />
		<circle cx={s * 12} cy="92" r="4.2" fill="#fff" />
		<circle cx={s * 12} cy="92" r="2.6" fill="#1e1814" />
	{/each}
	<ellipse cy="107" rx="12" ry="9" fill={look.belly} />
{:else}
	{#each SIDES as s (s)}
		<path
			d="M{s * 28} 86L{s * 27} 50L{s * 5} 67Z"
			fill={s < 0 ? '#e39a4f' : '#4b4340'}
			stroke={look.line}
			stroke-width="1.5"
			stroke-linejoin="round"
		/>
		<path d="M{s * 24} 72L{s * 23} 58L{s * 13} 67Z" fill="#f3b8ad" />
	{/each}
	<ellipse cy="92" rx="31" ry="27" fill={look.fur} />
	<path d="M-30.5 88Q-27 66 -6 65.5Q-8 82 -30.5 88Z" fill="#e39a4f" />
	<path d="M30.5 88Q27 66 8 66Q12 80 30.5 88Z" fill="#4b4340" />
	<ellipse cy="92" rx="31" ry="27" fill="none" stroke={look.line} stroke-width="1.5" />
	{@render eyes(12, 95)}
	{#each SIDES as s (s)}
		<path d="M{s * 20} 101L{s * 37} 98M{s * 20} 105L{s * 36} 107" stroke={look.line} stroke-width="1.2" />
	{/each}
{/if}

<ellipse cy={nose} rx="4" ry="3" fill="#2b2320" />
{#if asks}
	<ellipse cy={nose + 7} rx="2.8" ry="3" fill="#a8483a" />
{:else}
	<path
		d="M-5 {nose + 4}q2.5 4 5 0q2.5 4 5 0"
		fill="none"
		stroke="#2b2320"
		stroke-width="1.5"
		stroke-linecap="round"
	/>
{/if}
