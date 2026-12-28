<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Exercise from '#lib/components/Exercise.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Rule from '#lib/components/Rule.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Progress } from '#lib/components/ui/progress/index.ts';
	import type { Lesson, Point, PointRow } from '#lib/types.ts';

	const id = encodeURIComponent(page.params.point ?? '');
	const since = page.url.searchParams.get('since');

	let point = $state<Point>();
	let lesson = $state<Lesson>();
	let following = $state<PointRow>();
	let error = $state('');

	async function next() {
		error = '';
		try {
			const found = await api.get<Lesson>(`/grammar/${id}/lesson`, { since });
			if (!found.exercise) following = (await api.get<PointRow[]>('/grammar')).find((p) => p.state !== 'done');
			lesson = found;
		} catch (e) {
			error = message(e);
		}
	}

	async function load() {
		await next();
		if (error || point) return;
		try {
			point = await api.get<Point>(`/grammar/${id}`);
		} catch (e) {
			error = message(e);
		}
	}
	onMount(load);
</script>

<svelte:head><title>{point?.title ?? 'Grammar'} · Monjin</title></svelte:head>

<div class="max-w-xl">
	{#if lesson?.exercise}
		<div class="flex items-center gap-3">
			<Progress value={lesson.done} max={lesson.total} aria-label="Right answers" />
			<span class="text-muted-foreground shrink-0 text-sm">{lesson.done} of {lesson.total}</span>
		</div>
		<div class="mt-8">
			{#key `${lesson.exercise.id} ${lesson.exercise.turn}`}
				<Exercise point={id} exercise={lesson.exercise} onnext={next} />
			{/key}
		</div>
		{#if point}
			<details class="mt-12 border-t pt-4">
				<summary class="text-primary cursor-pointer text-sm underline-offset-4 hover:underline pointer-coarse:py-2">
					Show the rule
				</summary>
				<div class="mt-4"><Rule {point} /></div>
			</details>
		{/if}
	{:else if lesson}
		<span class="genko font-ja text-good grid size-20 place-items-center text-5xl" lang="ja" aria-hidden="true">済</span>
		<h1 class="mt-6 text-2xl font-semibold tracking-tight">Lesson done</h1>
		<p class="mt-1">{point?.title}</p>
		<div class="mt-8 flex flex-wrap gap-3">
			{#if following}<Button href="/grammar/{following.id}">Next: {following.title}</Button>{/if}
			<Button href="/grammar" variant="outline">All grammar</Button>
		</div>
	{/if}
	{#if error}
		<div class="mt-6"><Notice>{error}</Notice></div>
		<Button class="mt-4" variant="outline" onclick={load}>Try again</Button>
	{/if}
</div>
