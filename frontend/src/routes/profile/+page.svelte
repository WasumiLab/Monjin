<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import KanaCheck from '#lib/components/KanaCheck.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Questionnaire from '#lib/components/Questionnaire.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { answerLabel, QUESTIONS } from '#lib/profile.ts';
	import { when } from '#lib/text.ts';
	import type { Profile, Script } from '#lib/types.ts';

	let profile = $state<Profile>();
	let view = $state<'summary' | 'questions' | 'kana'>('summary');
	let error = $state('');

	const scripts = $derived(
		(['hiragana', 'katakana'] as Script[]).filter((s) => profile?.stated && profile.stated[s] !== 'none')
	);
	const measured = $derived(new Map(profile?.measured.map((m) => [m.skill, m])));

	async function load() {
		try {
			profile = await api.get<Profile>('/profile');
			view = profile.stated ? 'summary' : 'questions';
		} catch (e) {
			error = message(e);
		}
	}
	onMount(load);

	function saved(p: Profile) {
		const first = !profile?.stated;
		profile = p;
		// The first time, the check follows right away. Later it has its own button.
		view = first && scripts.length ? 'kana' : 'summary';
	}
</script>

<svelte:head><title>Profile · Monjin</title></svelte:head>

{#if error}
	<Notice>{error}</Notice>
{:else if profile && view === 'questions'}
	<Questionnaire initial={profile.stated} onsaved={saved} oncancel={() => (view = 'summary')} />
{:else if view === 'kana'}
	<KanaCheck {scripts} ondone={load} />
{:else if profile?.stated}
	{@const stated = profile.stated}
	<h1 class="text-2xl font-semibold tracking-tight">Your profile</h1>
	<p class="text-muted-foreground mt-1 text-sm">Stored on this computer only. Updated {when(stated.updated_at)}.</p>
	<dl class="mt-6 divide-y border-y">
		{#each QUESTIONS as q (q.key)}
			{@const result = measured.get(q.key)}
			<div class="grid gap-x-4 py-3 sm:grid-cols-[10rem_1fr_auto]">
				<dt class="text-muted-foreground">{q.label}</dt>
				<dd>{answerLabel(q, stated[q.key])}</dd>
				{#if result}
					<dd class="text-muted-foreground text-sm">Check: {result.correct} of {result.total} right, {when(result.taken_at)}</dd>
				{/if}
			</div>
		{/each}
	</dl>
	<div class="mt-6 flex flex-wrap gap-3">
		<Button onclick={() => (view = 'questions')}>Change answers</Button>
		{#if scripts.length}<Button variant="outline" onclick={() => (view = 'kana')}>Check kana again</Button>{/if}
	</div>
{/if}
