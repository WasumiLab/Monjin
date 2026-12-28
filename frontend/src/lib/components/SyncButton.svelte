<script lang="ts">
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import { page } from '$app/state';
	import { AnkiBusy, AnkiUnreachable, sync, type Step } from '#lib/anki.ts';
	import { message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { count } from '#lib/text.ts';
	import type { SyncRun } from '#lib/types.ts';

	let {
		onsynced,
		onunreachable,
		busy = $bindable(false)
	}: { onsynced?: (run: SyncRun) => void; onunreachable?: () => void; busy?: boolean } = $props();

	let error = $state('');
	let unreachable = $state(false);
	let run = $state<SyncRun>();
	let skipped = $state<string>();
	let step = $state<Step>('words');
	/** AnkiConnect opens its question without bringing Anki to the front. */
	let mayAsk = $state(false);

	$effect(() => {
		if (!busy || step !== 'ankiweb') return;
		const timer = setTimeout(() => (mayAsk = true), 4000);
		return () => clearTimeout(timer);
	});

	async function start() {
		busy = true;
		error = '';
		unreachable = mayAsk = false;
		run = skipped = undefined;
		try {
			({ run, skipped } = await sync((next) => (step = next)));
			mayAsk = false;
			onsynced?.(run);
		} catch (e) {
			error = message(e);
			unreachable = e instanceof AnkiUnreachable;
			// The question can still be open in Anki.
			mayAsk = e instanceof AnkiBusy;
			if (unreachable) onunreachable?.();
		} finally {
			busy = false;
		}
	}
</script>

<div class="flex flex-col items-start gap-3">
	<Button onclick={start} disabled={busy}>
		<RefreshCw class={busy ? 'animate-spin' : ''} />
		{!busy ? 'Sync with Anki' : step === 'ankiweb' ? 'Syncing Anki with AnkiWeb…' : 'Reading your words…'}
	</Button>
	{#if mayAsk}
		<Notice>
			Look at Anki: it may ask which collection to keep. Upload deletes what is on AnkiWeb, also reviews from your phone that
			aren’t on this computer yet. Download deletes what is on this computer, also reviews that aren’t on AnkiWeb yet. If you
			aren’t sure, choose Cancel and press Sync in Anki, which explains it.
		</Notice>
	{/if}
	{#if error}
		<Notice>
			{error}
			{#if unreachable && page.url.pathname !== '/anki'}
				<a class="text-primary underline underline-offset-4" href="/anki">Connect Anki</a>
			{/if}
		</Notice>
	{/if}
	{#if skipped}
		<Notice>The sync with AnkiWeb didn’t finish, so your words are as Anki has them now. {skipped}</Notice>
	{/if}
	{#if run}
		<Notice tone="good">
			Synced {count(run.total, 'word')}: {run.added} added, {run.updated} changed, {run.removed} removed.
			{#if run.skipped}{count(run.skipped, 'note')} without a word left out.{/if}
		</Notice>
	{/if}
</div>
