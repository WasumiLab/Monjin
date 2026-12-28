<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Japanese from '#lib/components/Japanese.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Hanamaru from '#lib/components/drawings/Hanamaru.svelte';
	import { nextPart, nextPoint, PART_NAMES, progress } from '#lib/parts.ts';
	import type { PointRow } from '#lib/types.ts';

	let points = $state<PointRow[]>();
	let error = $state('');

	onMount(async () => {
		try {
			points = await api.get<PointRow[]>('/grammar');
		} catch (e) {
			error = message(e);
		}
	});

	const next = $derived(points && nextPoint(points));
</script>

<svelte:head><title>Grammar · Monjin</title></svelte:head>

<h1 class="text-2xl font-semibold tracking-tight">Grammar</h1>
<p class="text-muted-foreground mt-1">
	Each lesson shows you one thing to say. Then you practise it with words you know from Anki.
</p>

{#if error}
	<div class="mt-6"><Notice>{error}</Notice></div>
{:else if points}
	<ol class="mt-6 divide-y border-y">
		{#each points as point (point.id)}
			<li>
				<a
					href="/grammar/{point.id}"
					class="hover:bg-muted focus-visible:ring-ring -mx-2 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-md px-2 py-4 outline-none focus-visible:ring-2"
				>
					<span class="min-w-0 flex-1 basis-52">
						<span class="block font-medium">{point.title}</span>
						<span class="text-muted-foreground block leading-8"><Japanese text={point.pattern} /></span>
					</span>
					<span class="flex items-center gap-1.5">
						{#each point.parts as part (part.part)}
							<span class={{ 'opacity-40': !part.open }}>
								<Hanamaru {part} small class="size-9" />
								<span class="sr-only">{PART_NAMES[part.part]}: {progress(part)}</span>
							</span>
						{/each}
					</span>
					<span class={['ml-auto w-16 text-right text-sm', point === next ? 'text-primary font-medium' : 'text-muted-foreground']}>
						{#if !nextPart(point.parts)}Done{:else if point.parts.some((p) => p.started)}Continue{:else if point === next}Start{/if}
					</span>
				</a>
			</li>
		{/each}
	</ol>
{/if}
