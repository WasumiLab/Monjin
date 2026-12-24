<script lang="ts">
	import { VOCAB_STATES, type VocabStats } from '#lib/types.ts';
	import { stateInfo } from '#lib/states.ts';

	let { stats }: { stats: VocabStats } = $props();
</script>

<div>
	<div class="flex h-3 gap-0.5 overflow-hidden rounded-sm" aria-hidden="true">
		{#each [...VOCAB_STATES].reverse() as state (state)}
			{#if stats.counts[state]}
				<div class={['min-w-1', stateInfo[state].fill]} style:flex-grow={stats.counts[state]}></div>
			{/if}
		{/each}
	</div>
	<dl class="mt-4 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
		{#each [...VOCAB_STATES].reverse() as state (state)}
			<div>
				<dt class="flex items-center gap-2 text-sm">
					<span class={['size-2.5 rounded-[2px]', stateInfo[state].fill]}></span>
					<a class="underline-offset-4 hover:underline" href="/words?state={state}">{stateInfo[state].label}</a>
				</dt>
				<dd class="mt-0.5 text-2xl tabular-nums">{stats.counts[state].toLocaleString('en')}</dd>
				<dd class="text-muted-foreground text-xs">{stateInfo[state].detail}</dd>
			</div>
		{/each}
	</dl>
</div>
