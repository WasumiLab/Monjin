<script lang="ts">
	import RefreshCw from '@lucide/svelte/icons/refresh-cw';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { count } from '#lib/text.ts';
	import type { SyncRun } from '#lib/types.ts';

	let { onsynced, busy = $bindable(false) }: { onsynced?: (run: SyncRun) => void; busy?: boolean } = $props();

	let error = $state('');
	let run = $state<SyncRun>();

	async function sync() {
		busy = true;
		error = '';
		run = undefined;
		try {
			run = await api.post<SyncRun>('/anki/sync');
			onsynced?.(run);
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}
</script>

<div class="flex flex-col items-start gap-3">
	<Button onclick={sync} disabled={busy}>
		<RefreshCw class={busy ? 'animate-spin' : ''} />
		{busy ? 'Syncing…' : 'Sync with Anki'}
	</Button>
	{#if error}<Notice>{error}</Notice>{/if}
	{#if run}
		<Notice tone="good">
			Synced {count(run.total, 'word')}: {run.added} added, {run.updated} changed, {run.removed} removed.
			{#if run.skipped}{count(run.skipped, 'note')} without a word left out.{/if}
		</Notice>
	{/if}
</div>
