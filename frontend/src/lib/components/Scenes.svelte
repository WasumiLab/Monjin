<script lang="ts">
	import Blocks, { LOOKS } from '#lib/components/Blocks.svelte';
	import Japanese from '#lib/components/Japanese.svelte';
	import Drawing from '#lib/components/drawings/Scene.svelte';
	import type { Scenes, Style } from '#lib/types.ts';

	/** The explanation of a lesson for one style, step by step. */
	let { scenes, style }: { scenes: Scenes; style: Style } = $props();

	const COLOURS = [
		{ role: 'topic', name: 'Topic', meaning: 'what you’re talking about' },
		{ role: 'particle', name: 'Particle', meaning: 'shows the job of the word or sentence before it' },
		{ role: 'noun', name: 'Noun', meaning: 'a person, place or thing' },
		{ role: 'verb', name: 'Verb', meaning: 'what something is or does' }
	] as const;
</script>

<h2 class="mb-2 text-sm font-medium">What the colours mean</h2>
<ul class="mb-5 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
	{#each COLOURS as { role, name, meaning } (role)}
		<li class="flex items-start gap-2.5">
			<span class={['mt-0.5 h-4 w-6 shrink-0 rounded border', LOOKS[role]]} aria-hidden="true"></span>
			<span><span class="font-medium">{name}:</span> <span class="text-muted-foreground">{meaning}</span></span>
		</li>
	{/each}
</ul>
<ol class="space-y-5">
	{#each scenes[style] as scene, i (i)}
		<li class="bg-card overflow-hidden rounded-xl border">
			<h2 class="px-4 py-3 text-lg font-medium"><span class="text-muted-foreground mr-1.5">{i + 1}</span>{scene.title}</h2>
			{#if scene.picture}<Drawing picture={scene.picture} says={scene.says} {style} />{/if}
			<div class="space-y-5 p-4">
				{#if scene.says}
					<p class="text-muted-foreground">
						<span class="sr-only"><Japanese text={scene.says.text} /></span>“{scene.says.english}”
					</p>
				{/if}
				{#each scene.sentences as sentence, j (j)}
					<div>
						{#if sentence.caption}<p class="mb-1.5 leading-7"><Japanese text={sentence.caption} mixed /></p>{/if}
						<Blocks groups={sentence.groups} />
					</div>
				{/each}
			</div>
		</li>
	{/each}
</ol>
{#if scenes.tip}
	<p class="border-input mt-5 border-l-2 py-1 pl-3 leading-7">
		<span class="font-medium">Good to know:</span> <Japanese text={scenes.tip} mixed />
	</p>
{/if}
