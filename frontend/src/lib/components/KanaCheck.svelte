<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { isSubmitEnter } from '#lib/text.ts';
	import type { KanaCheck, Script } from '#lib/types.ts';

	let { scripts, ondone }: { scripts: Script[]; ondone: () => void } = $props();

	let chars = $state<string[]>([]);
	let answers = $state<string[]>([]);
	let inputs = $state<HTMLInputElement[]>([]);
	let result = $state<KanaCheck>();
	let error = $state('');
	let busy = $state(false);

	const right = $derived(result?.results.filter((r) => r.correct).length ?? 0);

	onMount(async () => {
		try {
			chars = await api.get<string[]>('/profile/kana-check', { script: scripts });
			answers = chars.map(() => '');
		} catch (e) {
			error = message(e);
		}
	});

	async function submit() {
		if (busy || result) return;
		busy = true;
		error = '';
		try {
			result = await api.post<KanaCheck>('/profile/kana-check', {
				answers: chars.map((char, i) => ({ char, answer: answers[i] }))
			});
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}

	function onkeydown(e: KeyboardEvent, i: number) {
		if (!isSubmitEnter(e)) return;
		e.preventDefault();
		if (i + 1 < chars.length) inputs[i + 1]?.focus();
		else submit();
	}
</script>

<h1 class="text-2xl font-semibold tracking-tight">Read these characters</h1>
<p class="text-muted-foreground mt-1">
	{#if result}
		{right} of {chars.length} right. This is saved next to your own rating.
	{:else}
		Type each sound in romaji, like “ka”. Leave the ones you don’t know empty.
	{/if}
</p>

<div class="mt-6 grid grid-cols-3 gap-x-3 gap-y-5 sm:grid-cols-5 sm:gap-x-5">
	{#each chars as char, i (char)}
		{@const graded = result?.results[i]}
		<div>
			<div class="genko font-ja grid aspect-square place-items-center text-5xl sm:text-6xl" lang="ja">{char}</div>
			{#if graded}
				<p class={['mt-2 text-center', graded.correct ? 'text-good' : 'text-seal font-medium']}>
					{graded.correct ? `✓ ${graded.expected}` : graded.expected}
				</p>
				{#if !graded.correct && answers[i]}
					<p class="text-muted-foreground text-center text-sm">you: {answers[i]}</p>
				{/if}
			{:else}
				<input
					bind:this={inputs[i]}
					bind:value={answers[i]}
					onkeydown={(e) => onkeydown(e, i)}
					aria-label="Sound of {char}"
					maxlength="10"
					autocomplete="off"
					autocapitalize="off"
					spellcheck="false"
					class="border-input focus-visible:border-ring mt-1 w-full border-b-2 bg-transparent py-1.5 text-center text-lg outline-none"
				/>
			{/if}
		</div>
	{/each}
</div>

{#if error}<div class="mt-5"><Notice>{error}</Notice></div>{/if}

<div class="mt-8 flex gap-3">
	{#if result}
		<Button onclick={ondone}>Continue</Button>
	{:else}
		<Button onclick={submit} disabled={busy || !chars.length}>Check answers</Button>
		<Button variant="ghost" onclick={ondone}>Skip</Button>
	{/if}
</div>
