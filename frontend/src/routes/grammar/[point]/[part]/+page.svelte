<script lang="ts">
	import ChevronLeft from '@lucide/svelte/icons/chevron-left';
	import ChevronRight from '@lucide/svelte/icons/chevron-right';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Exercise, { type Answered } from '#lib/components/Exercise.svelte';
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
	/** What was answered since the page was opened, to look at again. */
	let answered = $state.raw<Answered[]>([]);
	/** The last answer, while its exercise is still the current one. */
	let latest: Answered | undefined;
	/** The place in `answered` that is shown. After the last one comes the current exercise. */
	let at = $state(0);
	const past = $derived(answered.at(at));

	async function next() {
		error = '';
		try {
			const found = await api.get<Lesson>(`/grammar/${id}/${part}/lesson`, { since });
			if (!found.exercise) points = await api.get<PointRow[]>('/grammar');
			if (!lesson) before = found.part.growth;
			lesson = found;
			if (latest) answered = [...answered, latest];
			latest = undefined;
			at = answered.length;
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

{#snippet steps()}
	{#if answered.length}
		<div class="mt-4 flex items-center justify-between gap-3">
			<Button variant="outline" size="sm" disabled={!at} onclick={() => (at -= 1)}><ChevronLeft />Previous</Button>
			{#if past}<span class="text-muted-foreground text-sm">Already answered</span>{/if}
			<Button variant="outline" size="sm" disabled={!past} onclick={() => (at += 1)}>Forward<ChevronRight /></Button>
		</div>
	{/if}
	{#if past}
		<div class="mt-8">
			{#key at}<Exercise point={id} mix={lesson?.part.part === 'mix'} exercise={past.exercise} answered={past} />{/key}
		</div>
	{/if}
{/snippet}

<div class="max-w-xl">
	{#if lesson?.exercise}
		<div class="flex items-center gap-3">
			{#key lesson.part.growth}
				<Hanamaru part={lesson.part} draws={lesson.part.growth > before} class="size-11 shrink-0" />
			{/key}
			<Progress value={lesson.done} max={lesson.total} aria-label="Right answers" />
			<span class="text-muted-foreground shrink-0 text-sm">{lesson.done} of {lesson.total}</span>
		</div>
		{@render steps()}
		<div class="mt-8" hidden={!!past}>
			<!-- The number of answers too: after a reset in another tab, the same exercise comes with the same turn. -->
			{#key `${answered.length} ${lesson.exercise.id} ${lesson.exercise.turn}`}
				<Exercise point={id} mix={lesson.part.part === 'mix'} exercise={lesson.exercise} onanswer={(a) => (latest = a)} onnext={next} />
			{/key}
		</div>
		{#if point}
			<details class="mt-12 border-t pt-4">
				<summary class="text-primary cursor-pointer text-sm underline-offset-4 hover:underline pointer-coarse:py-2">
					Show the lesson
				</summary>
				<div class="mt-4">
					{#if point.scenes}<Scenes scenes={point.scenes} style={(past ?? lesson).exercise!.style} />{:else}<Rule {point} />{/if}
				</div>
			</details>
		{/if}
	{:else if lesson}
		{@render steps()}
		<div hidden={!!past}>
			<Hanamaru part={lesson.part} draws class="mt-6 -ml-4 size-36" />
			<h1 class="mt-4 text-2xl font-semibold tracking-tight">
				{point && point.parts.length > 1 ? `${PART_NAMES[lesson.part.part]} is done` : 'Lesson done'}
			</h1>
			<p class="mt-1">{point?.title}</p>
			<div class="mt-8 flex flex-wrap gap-3">
				{#if otherPart}<Button href="/grammar/{id}?part={otherPart.part}">Next: {PART_NAMES[otherPart.part]}</Button>{/if}
				{#if following}
					<Button href="/grammar/{following.id}" variant={otherPart ? 'outline' : 'default'}>Next lesson: {following.title}</Button>
				{/if}
				<Button href="/grammar/{id}?part={lesson.part.part}" variant="outline">Back to lesson</Button>
				<Button href="/grammar" variant="outline">All grammar</Button>
			</div>
		</div>
	{/if}
	{#if error}
		<div class="mt-6"><Notice>{error}</Notice></div>
		<Button class="mt-4" variant="outline" onclick={load}>Try again</Button>
	{/if}
</div>
