<script lang="ts">
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import { page } from '$app/state';
	import { AnkiUnreachable, sync } from '#lib/anki.ts';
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

	async function start() {
		busy = true;
		error = '';
		unreachable = false;
		run = undefined;
		try {
			run = await sync();
			onsynced?.(run);
		} catch (e) {
			error = message(e);
			unreachable = e instanceof AnkiUnreachable;
			if (unreachable) onunreachable?.();
		} finally {
			busy = false;
		}
	}
</script>

<div class="flex flex-col items-start gap-3">
	<Button onclick={start} disabled={busy}>
		<RefreshCw class={busy ? 'animate-spin' : ''} />
		{busy ? 'Syncing…' : 'Sync with Anki'}
	</Button>
	{#if error}
		<Notice>
			{error}
			{#if unreachable && page.url.pathname !== '/anki'}
				<a class="text-primary underline underline-offset-4" href="/anki">Connect Anki</a>
			{/if}
		</Notice>
	{/if}
	{#if run}
		<Notice tone="good">
			Synced {count(run.total, 'word')}: {run.added} added, {run.updated} changed, {run.removed} removed.
			{#if run.skipped}{count(run.skipped, 'note')} without a word left out.{/if}
		</Notice>
	{/if}
</div>
