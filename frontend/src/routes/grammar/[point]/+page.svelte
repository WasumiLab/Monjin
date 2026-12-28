<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import Rule from '#lib/components/Rule.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import type { Point } from '#lib/types.ts';

	let point = $state<Point>();
	let error = $state('');

	$effect(() => {
		const id = page.params.point;
		point = undefined;
		error = '';
		api
			.get<Point>(`/grammar/${encodeURIComponent(id ?? '')}`)
			.then((found) => {
				if (id === page.params.point) point = found;
			})
			.catch((e) => (error = message(e)));
	});

	/** In the address, so that loading the page again goes on where it was. */
	function practise() {
		const again = point?.state === 'done' ? `?since=${encodeURIComponent(point.now)}` : '';
		goto(`/grammar/${point?.id}/practise${again}`);
	}
</script>

<svelte:head><title>{point?.title ?? 'Grammar'} · Monjin</title></svelte:head>

<div class="max-w-xl">
	<a class="text-muted-foreground hover:text-foreground text-sm underline-offset-4 hover:underline" href="/grammar">All grammar</a>
	{#if error}
		<div class="mt-6"><Notice>{error}</Notice></div>
	{:else if point}
		<h1 class="mt-3 text-2xl font-semibold tracking-tight">{point.title}</h1>
		<p class="font-ja text-primary mt-1 text-xl" lang="ja">{point.pattern}</p>
		<div class="mt-6"><Rule {point} /></div>
		<Button class="mt-8" onclick={practise}>
			{point.state === 'done' ? 'Practise again' : point.state === 'started' ? 'Continue practising' : 'Practise'}
		</Button>
	{/if}
</div>
