<script lang="ts">
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { mayUseAnki } from '#lib/account.svelte.ts';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Input } from '#lib/components/ui/input/index.ts';
	import { stateInfo } from '#lib/states.ts';
	import { count } from '#lib/text.ts';
	import { VOCAB_STATES, type Vocab, type VocabPage, type VocabState } from '#lib/types.ts';

	const PAGE = 50;
	const wanted = $derived(page.url.searchParams.get('state'));
	const only = $derived(VOCAB_STATES.find((s) => s === wanted));

	let q = $state('');
	let items = $state<Vocab[]>([]);
	let total = $state<number>();
	let error = $state('');
	let seen = $state(0);
	let latest = 0;

	async function load(filter: { state?: VocabState; q: string }, offset = 0) {
		// Answers can arrive out of order while typing: only the newest request counts.
		const mine = ++latest;
		try {
			const res = await api.get<VocabPage>('/vocab', { ...filter, offset, limit: PAGE });
			if (mine !== latest) return;
			// A sync in another tab can move a word to a later page: show it once.
			const shown = new Set(offset ? items.map((v) => v.id) : []);
			items = [...(offset ? items : []), ...res.items.filter((v) => !shown.has(v.id))];
			seen = offset + res.items.length;
			total = res.total;
			error = '';
		} catch (e) {
			if (mine === latest) error = message(e);
		}
	}

	$effect(() => {
		const filter = { state: only, q };
		const timer = setTimeout(() => load(filter), q ? 200 : 0);
		return () => clearTimeout(timer);
	});
</script>

<svelte:head><title>Words · Monjin</title></svelte:head>

<h1 class="text-2xl font-semibold tracking-tight">Words</h1>

<div class="mt-5 flex flex-wrap items-center gap-3">
	<Input class="sm:w-64" type="search" bind:value={q} placeholder="Japanese or English" aria-label="Search words" />
	<div class="flex flex-wrap gap-1" role="group" aria-label="Filter by state">
		{#each [undefined, ...VOCAB_STATES] as option (option)}
			<Button
				size="sm"
				variant={only === option ? 'default' : 'ghost'}
				aria-pressed={only === option}
				onclick={() => goto(option ? `/words?state=${option}` : '/words', { reset: false })}
			>
				{option ? stateInfo[option].label : 'All'}
			</Button>
		{/each}
	</div>
</div>

<div class="mt-6">
	{#if error}
		<Notice>{error}</Notice>
	{:else if total === 0}
		<p class="text-muted-foreground">
			{#if q || only}
				No word matches. Try another search or filter.
			{:else if !mayUseAnki()}
				No words yet. For now only an admin can load words from Anki.
			{:else}
				No words yet. <a class="text-primary underline underline-offset-4" href="/anki">Connect Anki</a> to load them.
			{/if}
		</p>
	{:else if total !== undefined}
		<p class="text-muted-foreground mb-2 text-sm">{count(total, 'word')}</p>
		<ul class="divide-y border-y">
			{#each items as word (word.id)}
				<li class="grid grid-cols-[1fr_auto] items-baseline gap-x-4 py-3 sm:grid-cols-[14rem_1fr_auto]">
					<div class="min-w-0" lang="ja">
						<span class="font-ja text-xl">{word.word}</span>
						{#if word.reading && word.reading !== word.word}
							<span class="text-muted-foreground ml-1 text-sm">{word.reading}</span>
						{/if}
					</div>
					<p class="min-w-0 text-sm max-sm:col-span-2 max-sm:row-start-2 max-sm:mt-0.5">{word.meaning}</p>
					<span class="text-muted-foreground flex items-center gap-2 text-xs">
						<span class={['size-2.5 rounded-[2px]', stateInfo[word.state].fill]}></span>
						{stateInfo[word.state].label}{word.suspended ? ', suspended' : ''}
					</span>
				</li>
			{/each}
		</ul>
		{#if seen < total}
			<Button class="mt-5" variant="outline" onclick={() => load({ state: only, q }, seen)}>Show more</Button>
		{/if}
	{/if}
</div>
