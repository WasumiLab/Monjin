<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { api, message } from '#lib/api.ts';
	import Japanese from '#lib/components/Japanese.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Reset from '#lib/components/Reset.svelte';
	import Rule from '#lib/components/Rule.svelte';
	import Scenes from '#lib/components/Scenes.svelte';
	import Hanamaru from '#lib/components/drawings/Hanamaru.svelte';
	import Partner from '#lib/components/drawings/Partner.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { isDone, isStarted, nextPart, PART_NAMES, progress } from '#lib/parts.ts';
	import type { Part, Point, PointRow } from '#lib/types.ts';

	let point = $state<Point>();
	let points = $state<PointRow[]>([]);
	let error = $state('');

	// Choosing a part changes the address too, but only another point is loaded anew.
	const id = $derived(page.params.point);
	$effect(() => {
		point = undefined;
		load(id);
	});

	async function load(wanted: string | undefined) {
		error = '';
		try {
			const found = await Promise.all([
				api.get<Point>(`/grammar/${encodeURIComponent(wanted ?? '')}`),
				api.get<PointRow[]>('/grammar')
			]);
			if (wanted === id) [point, points] = found;
		} catch (e) {
			if (wanted === id) error = message(e);
		}
	}

	const chosen = $derived.by(() => {
		const wanted = page.url.searchParams.get('part');
		const parts = point?.parts ?? [];
		return parts.find((p) => p.open && p.part === wanted) ?? nextPart(parts) ?? parts[0];
	});

	/** In the address, so that loading the page again shows the same part. */
	function choose(part: Part) {
		goto(`?part=${part.part}`, { replace: true, reset: false });
	}

	/** In the address, so that loading the page again goes on where it was. */
	const practise = $derived(
		point && `/grammar/${point.id}/${chosen.part}${isDone(chosen) ? `?since=${encodeURIComponent(point.now)}` : ''}`
	);
</script>

<svelte:head><title>{point?.title ?? 'Grammar'} · Monjin</title></svelte:head>

{#snippet start()}
	<div class="flex flex-wrap gap-3">
		<Button href={practise}>
			{#if isDone(chosen)}Practise again{:else if chosen.moss}Do the new exercises{:else if chosen.started}Continue
				practising{:else}Practise{/if}
		</Button>
		{#if point && points.some(isStarted)}<Reset id={point.id} {points} onreset={() => load(id)} />{/if}
	</div>
{/snippet}

<div class="max-w-xl">
	<a class="text-muted-foreground hover:text-foreground text-sm underline-offset-4 hover:underline" href="/grammar">All grammar</a>
	{#if error}
		<div class="mt-6"><Notice>{error}</Notice></div>
	{:else if point}
		<h1 class="mt-3 text-2xl font-semibold tracking-tight">{point.title}</h1>
		<p class="text-primary mt-1 text-xl leading-10"><Japanese text={point.pattern} /></p>
		{#if point.parts.length > 1}
			<div class="mt-4 grid grid-cols-3 gap-2" role="group" aria-label="Parts of this lesson">
				{#each point.parts as part (part.part)}
					<button
						type="button"
						aria-pressed={part === chosen}
						disabled={!part.open}
						onclick={() => choose(part)}
						class={[
							'bg-card focus-visible:ring-ring rounded-xl border-2 px-1 pt-2 pb-2.5 text-center outline-none focus-visible:ring-2 disabled:opacity-55',
							part === chosen ? 'border-primary' : 'enabled:hover:bg-muted'
						]}
					>
						<Hanamaru {part} class="mx-auto size-16" />
						<span class="mt-1 block font-medium">{PART_NAMES[part.part]}</span>
						<span class="text-muted-foreground block text-xs">{progress(part)}</span>
					</button>
				{/each}
			</div>
		{/if}
		{#if chosen.started}<div class="mt-5">{@render start()}</div>{/if}
		<div class="mt-6">
			{#if chosen.part === 'mix'}
				<div class="bg-card space-y-3 rounded-xl border p-4">
					<p>Now nobody tells you which style to use. Look who you’re talking to.</p>
					<Partner style="polite" />
					<Partner style="plain" />
				</div>
			{:else if point.scenes}
				<Scenes scenes={point.scenes} style={chosen.part} />
			{:else}
				<Rule {point} />
			{/if}
		</div>
		{#if !chosen.started}<div class="mt-6">{@render start()}</div>{/if}
	{/if}
</div>
