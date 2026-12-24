<script lang="ts">
	import { untrack } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Progress } from '#lib/components/ui/progress/index.ts';
	import { RadioGroup, RadioGroupItem } from '#lib/components/ui/radio-group/index.ts';
	import { QUESTIONS } from '#lib/profile.ts';
	import type { Profile, ProfileIn } from '#lib/types.ts';

	let {
		initial,
		onsaved,
		oncancel
	}: { initial: ProfileIn | null; onsaved: (p: Profile) => void; oncancel: () => void } = $props();

	let answers = $state<Record<string, string>>(
		untrack(() => Object.fromEntries(QUESTIONS.map((q) => [q.key, String(initial?.[q.key] ?? '')])))
	);
	let step = $state(0);
	let busy = $state(false);
	let error = $state('');

	const question = $derived(QUESTIONS[step]);
	const last = $derived(step === QUESTIONS.length - 1);

	async function next() {
		if (!last) {
			step += 1;
			return;
		}
		busy = true;
		error = '';
		try {
			onsaved(await api.put<Profile>('/profile', { ...answers, minutes_per_day: Number(answers.minutes_per_day) }));
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}
</script>

<div class="max-w-xl">
	<p class="text-muted-foreground text-sm">Question {step + 1} of {QUESTIONS.length}</p>
	<Progress class="mt-2" value={step + 1} max={QUESTIONS.length} aria-label="Progress" />

	<h1 id="question" class="mt-8 text-2xl font-semibold tracking-tight">{question.title}</h1>
	{#if question.hint}<p class="text-muted-foreground mt-1">{question.hint}</p>{/if}

	{#key question.key}
		<RadioGroup class="mt-6 gap-0 divide-y border-y" bind:value={answers[question.key]} aria-labelledby="question">
			{#each question.options as option (option.value)}
				<label class="has-data-checked:bg-accent hover:bg-muted flex cursor-pointer items-start gap-3 px-3 py-3.5">
					<RadioGroupItem value={option.value} class="mt-1" />
					<span>
						{option.label}
						{#if option.detail}<span class="text-muted-foreground block text-sm">{option.detail}</span>{/if}
					</span>
				</label>
			{/each}
		</RadioGroup>
	{/key}

	{#if error}<div class="mt-5"><Notice>{error}</Notice></div>{/if}

	<div class="mt-8 flex gap-3">
		<Button onclick={next} disabled={busy || !answers[question.key]}>{last ? 'Save profile' : 'Next'}</Button>
		{#if step}<Button variant="ghost" onclick={() => (step -= 1)}>Back</Button>{/if}
		{#if initial}<Button variant="ghost" onclick={oncancel}>Cancel</Button>{/if}
	</div>
</div>
