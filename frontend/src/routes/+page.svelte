<script lang="ts">
	import { onMount } from 'svelte';
	import { mayUseAnki } from '#lib/account.svelte.ts';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import StateBar from '#lib/components/StateBar.svelte';
	import SyncButton from '#lib/components/SyncButton.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { count, when } from '#lib/text.ts';
	import type { Mapping, Profile, VocabStats } from '#lib/types.ts';

	let profile = $state<Profile>();
	let mappings = $state<Mapping[]>();
	let stats = $state<VocabStats>();
	let error = $state('');

	async function load() {
		try {
			[profile, mappings, stats] = await Promise.all([
				api.get<Profile>('/profile'),
				api.get<Mapping[]>('/anki/mappings'),
				api.get<VocabStats>('/vocab/stats')
			]);
		} catch (e) {
			error = message(e);
		}
	}
	onMount(load);

	const steps = $derived([
		{
			done: !!profile?.stated,
			title: 'Tell Monjin where you stand',
			numeral: '一',
			text: 'A few short questions and a kana check.',
			href: '/profile',
			action: 'Start'
		},
		{
			done: !!mappings?.length,
			title: 'Connect your Anki deck',
			numeral: '二',
			text: mayUseAnki()
				? 'Monjin reads your words and how well you know them. It never changes anything in Anki.'
				: 'Not possible yet with your own Anki. For now only an admin can connect one.',
			href: '/anki',
			action: 'Connect'
		}
	]);
	const next = $derived(steps.findIndex((s) => !s.done));
</script>

<svelte:head><title>Monjin</title></svelte:head>

{#if error}
	<Notice>{error}</Notice>
{:else if stats && profile && mappings}
	{#if next !== -1}
		<h1 class="text-2xl font-semibold tracking-tight">Set up Monjin</h1>
		<ol class="mt-6 divide-y border-y">
			{#each steps as step, i (step.href)}
				<li class="flex items-center gap-4 py-5">
					<span class="genko font-ja grid size-12 shrink-0 place-items-center text-2xl" lang="ja" aria-hidden="true">
						{#if step.done}<span class="text-good">済</span>{:else}{step.numeral}{/if}
					</span>
					<div class="min-w-0 flex-1">
						<h2 class="font-medium">{step.title}</h2>
						<p class="text-muted-foreground text-sm">{step.done ? 'Done' : step.text}</p>
					</div>
					{#if !step.done && (mayUseAnki() || step.href !== '/anki')}
						<Button href={step.href} variant={i === next ? 'default' : 'outline'}>{step.action}</Button>
					{/if}
				</li>
			{/each}
		</ol>
	{/if}

	{#if mappings.length}
		<section class={next === -1 ? '' : 'mt-12'}>
			<h1 class="text-2xl font-semibold tracking-tight">
				{stats.total ? `${count(stats.total, 'word')} from Anki` : 'No words yet'}
			</h1>
			<p class="text-muted-foreground mt-1 text-sm">
				{stats.total && stats.last_sync ? `Last synced ${when(stats.last_sync.finished_at)}` : 'Your deck is set up. Sync it to load your words.'}
			</p>
			{#if stats.total}<div class="mt-6"><StateBar {stats} /></div>{/if}
			{#if mayUseAnki()}<div class="mt-8"><SyncButton onsynced={load} /></div>{/if}
		</section>
	{/if}
{/if}
