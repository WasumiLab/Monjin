<script lang="ts">
	import Animal from '#lib/components/drawings/Animal.svelte';
	import type { Style } from '#lib/types.ts';

	/** Who the learner talks to. */
	let { style }: { style: Style } = $props();
</script>

<div class="flex items-center gap-3">
	<svg viewBox="0 34 174 116" aria-hidden="true" class="bg-scene-wall h-20 w-30 shrink-0 rounded-lg">
		<g transform="translate(46 0)"><Animal kind="fox" asks /></g>
		<g transform="translate(128 0) scale(-1 1)"><Animal kind={style === 'polite' ? 'cat' : 'tanuki'} /></g>
	</svg>
	<p class="font-medium">You’re talking to {style === 'polite' ? 'the staff' : 'your friend'}.</p>
</div>
