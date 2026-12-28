<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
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

	const next = $derived(points?.find((p) => p.state !== 'done'));
</script>

<svelte:head><title>Grammar · Monjin</title></svelte:head>

<h1 class="text-2xl font-semibold tracking-tight">Grammar</h1>
<p class="text-muted-foreground mt-1">Each lesson is a short rule and a few exercises with words you know from Anki.</p>

{#if error}
	<div class="mt-6"><Notice>{error}</Notice></div>
{:else if points}
	<ol class="mt-6 divide-y border-y">
		{#each points as point, i (point.id)}
			<li>
				<a
					href="/grammar/{point.id}"
					class="hover:bg-muted focus-visible:ring-ring -mx-2 flex items-center gap-4 rounded-md px-2 py-4 outline-none focus-visible:ring-2"
				>
					<span class="genko grid size-12 shrink-0 place-items-center text-xl" aria-hidden="true">
						{#if point.state === 'done'}<span class="text-good font-ja text-2xl" lang="ja">済</span>{:else}{i + 1}{/if}
					</span>
					<span class="min-w-0 flex-1">
						<span class="block font-medium">{point.title}</span>
						<span class="text-muted-foreground font-ja block" lang="ja">{point.pattern}</span>
					</span>
					<span class={['shrink-0 text-sm', point === next ? 'text-primary font-medium' : 'text-muted-foreground']}>
						{#if point.state === 'done'}Done{:else if point.state === 'started'}Continue{:else if point === next}Start{/if}
					</span>
				</a>
			</li>
		{/each}
	</ol>
{/if}
