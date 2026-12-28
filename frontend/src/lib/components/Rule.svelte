<script lang="ts">
	import Japanese from '#lib/components/Japanese.svelte';
	import type { Point } from '#lib/types.ts';

	let { point }: { point: Point } = $props();
</script>

<div class="space-y-3 leading-8">
	{#each point.rule as paragraph, i (i)}
		<p><Japanese text={paragraph} mixed /></p>
	{/each}
</div>

<ul class="mt-6 divide-y border-y">
	{#each point.examples as example (example.english)}
		<li class="py-4">
			<p class="text-xl leading-10"><Japanese text={example.polite} /></p>
			{#if example.plain}
				<p class="text-muted-foreground leading-8">
					<span class="mr-1 text-xs">Plain:</span>
					<Japanese text={example.plain} />
				</p>
			{/if}
			<p class="mt-1 text-sm">{example.english}</p>
		</li>
	{/each}
</ul>
