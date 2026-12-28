<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Exercise from '#lib/components/Exercise.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Rule from '#lib/components/Rule.svelte';
	import Scenes from '#lib/components/Scenes.svelte';
	import Hanamaru from '#lib/components/drawings/Hanamaru.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Progress } from '#lib/components/ui/progress/index.ts';
	import { nextPart, nextPoint, PART_NAMES } from '#lib/parts.ts';
	import type { Lesson, Point, PointRow } from '#lib/types.ts';

	const id = encodeURIComponent(page.params.point ?? '');
	const part = encodeURIComponent(page.params.part ?? '');
	const since = page.url.searchParams.get('since');

	let point = $state<Point>();
	let lesson = $state<Lesson>();
	let points = $state<PointRow[]>([]);
	/** How much of the mark was there before. What is added now gets drawn. */
	let before = $state(0);
	let error = $state('');

	async function next() {
		error = '';
		try {
			const found = await api.get<Lesson>(`/grammar/${id}/${part}/lesson`, { since });
			if (!found.exercise) points = await api.get<PointRow[]>('/grammar');
			if (!lesson) before = found.part.growth;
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

	const following = $derived.by(() => {
		const next = nextPoint(points);
		return next?.id === page.params.point ? undefined : next;
	});
	const otherPart = $derived(nextPart(points.find((p) => p.id === page.params.point)?.parts ?? []));
</script>

<svelte:head><title>{point?.title ?? 'Grammar'} · Monjin</title></svelte:head>

<div class="max-w-xl">
	{#if lesson?.exercise}
		<div class="flex items-center gap-3">
			{#key lesson.part.growth}
				<Hanamaru part={lesson.part} draws={lesson.part.growth > before} class="size-11 shrink-0" />
			{/key}
			<Progress value={lesson.done} max={lesson.total} aria-label="Right answers" />
			<span class="text-muted-foreground shrink-0 text-sm">{lesson.done} of {lesson.total}</span>
		</div>
		<div class="mt-8">
			{#key `${lesson.exercise.id} ${lesson.exercise.turn}`}
				<Exercise point={id} mix={lesson.part.part === 'mix'} exercise={lesson.exercise} onnext={next} />
			{/key}
		</div>
		{#if point}
			<details class="mt-12 border-t pt-4">
				<summary class="text-primary cursor-pointer text-sm underline-offset-4 hover:underline pointer-coarse:py-2">
					Show the lesson
				</summary>
				<div class="mt-4">
					{#if point.scenes}<Scenes scenes={point.scenes} style={lesson.exercise.style} />{:else}<Rule {point} />{/if}
				</div>
			</details>
		{/if}
	{:else if lesson}
		<Hanamaru part={lesson.part} draws class="-ml-4 size-36" />
		<h1 class="mt-4 text-2xl font-semibold tracking-tight">
			{point && point.parts.length > 1 ? `${PART_NAMES[lesson.part.part]} is done` : 'Lesson done'}
		</h1>
		<p class="mt-1">{point?.title}</p>
		<div class="mt-8 flex flex-wrap gap-3">
			{#if otherPart}<Button href="/grammar/{id}?part={otherPart.part}">Next: {PART_NAMES[otherPart.part]}</Button>{/if}
			{#if following}
				<Button href="/grammar/{following.id}" variant={otherPart ? 'outline' : 'default'}>Next lesson: {following.title}</Button>
			{/if}
			<Button href="/grammar" variant="outline">All grammar</Button>
		</div>
	{/if}
	{#if error}
		<div class="mt-6"><Notice>{error}</Notice></div>
		<Button class="mt-4" variant="outline" onclick={load}>Try again</Button>
	{/if}
</div>
