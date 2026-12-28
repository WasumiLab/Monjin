<script lang="ts">
	import { byScript } from '#lib/text.ts';
	import type { Piece } from '#lib/types.ts';

	/** `mixed`: an explanation in English with Japanese words in it. */
	let { text, mixed = false }: { text: Piece[]; mixed?: boolean } = $props();
</script>

{#snippet piece({ text, reading }: Piece)}
	{#if reading}<ruby>{text}<rt class="text-muted-foreground font-sans">{reading}</rt></ruby>{:else}{text}{/if}
{/snippet}

{#if mixed}
	{#each text as part, i (i)}
		{#if part.reading}<span lang="ja" class="text-primary">{@render piece(part)}</span>
		{:else}{#each byScript(part.text) as run, j (j)}{#if run.japanese}<span lang="ja" class="text-primary whitespace-nowrap">{run.text}</span
					>{:else}{run.text}{/if}{/each}{/if}{/each}
{:else}
	<span lang="ja" class="font-ja">{#each text as part, i (i)}{@render piece(part)}{/each}</span>
{/if}
