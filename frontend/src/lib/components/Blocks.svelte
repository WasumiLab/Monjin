<script lang="ts" module>
	import type { Block } from '#lib/types.ts';

	export const LOOKS: Record<Block['role'], string> = {
		topic: 'bg-block-topic border-transparent',
		particle: 'border-input border-dashed',
		noun: 'bg-block-noun border-transparent',
		verb: 'bg-block-verb border-transparent',
		voice: 'bg-muted border-transparent',
		dropped: 'border-input border-dashed opacity-60'
	};
</script>

<script lang="ts">
	import Japanese from '#lib/components/Japanese.svelte';
	import type { Sentence } from '#lib/types.ts';

	/** One sentence, taken apart. Below it stands what the blocks do that are new. */
	let { groups }: { groups: Sentence['groups'] } = $props();

	const notes = $derived(groups.flatMap((g) => g.blocks).filter((b) => b.note));
</script>

<div class="flex flex-wrap gap-x-1 gap-y-3 sm:gap-x-1.5">
	{#each groups as group, i (i)}
		<div class="flex flex-col">
			{#if group.label}
				<p class="text-muted-foreground border-input mb-1 border-b-2 pb-0.5 text-center text-xs">{group.label}</p>
			{/if}
			<ul class={['flex grow flex-wrap gap-1 sm:gap-1.5', group.label && 'justify-center']}>
				{#each group.blocks as block, j (j)}
					<li
						class={[
							'flex flex-col justify-end rounded-lg border px-2 pt-1 pb-1.5 text-center sm:px-3',
							LOOKS[block.role]
						]}
					>
						<span class={['block text-xl leading-10 sm:text-2xl sm:leading-11', block.role === 'dropped' && 'line-through']}>
							<Japanese text={block.text} />
						</span>
						<span class="block text-xs">{block.gloss}</span>
					</li>
				{/each}
			</ul>
		</div>
	{/each}
</div>
{#if notes.length}
	<ul class="mt-4 space-y-2.5">
		{#each notes as block, i (i)}
			<li class="flex items-start gap-3">
				<span class={['min-w-12 shrink-0 rounded-md border px-2 text-center text-lg leading-9', LOOKS[block.role]]}>
					<Japanese text={block.text} />
				</span>
				<span class="pt-1 leading-7"><Japanese text={block.note!} mixed /></span>
			</li>
		{/each}
	</ul>
{/if}
