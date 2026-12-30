<script lang="ts">
	import RotateCcw from '@lucide/svelte/icons/rotate-ccw';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { RadioGroup, RadioGroupItem } from '#lib/components/ui/radio-group/index.ts';
	import { isStarted, resetChoices } from '#lib/parts.ts';
	import { count } from '#lib/text.ts';
	import type { PointRow } from '#lib/types.ts';

	/** Takes lessons back to the beginning: the lesson `id`, or more of them, as `resetChoices` offers. Asks first. */
	let { id, points, onreset }: { id: string; points: PointRow[]; onreset: () => void } = $props();

	let dialog = $state<HTMLDialogElement>();
	let scope = $state('');
	let busy = $state(false);
	let error = $state('');

	const choices = $derived(resetChoices(points, id));
	const chosen = $derived(choices.find((c) => c.scope === scope));

	/** What would be gone. */
	function loss(points: PointRow[]): string {
		const started = points.filter(isStarted).length;
		if (!started) return 'Not started';
		const marks = points.flatMap((p) => p.parts).filter((p) => p.growth === 3).length;
		return `${points.length > 1 ? count(started, 'lesson') : 'Started'}, ${marks || 'no'} hanamaru`;
	}

	function open() {
		error = '';
		// More than this lesson only goes when the learner picks it.
		scope = choices[0].points.some(isStarted) ? choices[0].scope : '';
		dialog?.showModal();
	}

	async function reset() {
		busy = true;
		error = '';
		try {
			await api.post(`/grammar/${encodeURIComponent(id)}/reset`, { scope });
			dialog?.close();
			onreset();
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}
</script>

<Button variant="ghost" onclick={open}><RotateCcw />Start over</Button>

<dialog
	bind:this={dialog}
	aria-labelledby="reset-title"
	class="bg-card text-foreground backdrop:bg-background/80 m-auto w-[min(28rem,calc(100vw-2rem))] rounded-xl border p-5 shadow-lg"
>
	<h2 id="reset-title" class="text-lg font-medium">Start over?</h2>
	<p class="mt-1">Your progress and your hanamaru in these lessons are deleted. You can’t undo this.</p>
	<RadioGroup class="mt-4 gap-0 divide-y border-y" bind:value={scope} aria-labelledby="reset-title">
		{#each choices as choice (choice.scope)}
			{@const nothing = !choice.points.some(isStarted)}
			<label
				class={[
					'has-data-checked:bg-accent flex items-start gap-3 px-3 py-3',
					nothing ? 'opacity-55' : 'hover:bg-muted cursor-pointer'
				]}
			>
				<RadioGroupItem value={choice.scope} disabled={nothing} class="mt-1" />
				<span>
					{choice.label}
					<span class="text-muted-foreground block text-sm">{loss(choice.points)}</span>
				</span>
			</label>
		{/each}
	</RadioGroup>
	{#if error}<div class="mt-4"><Notice>{error}</Notice></div>{/if}
	<div class="mt-5 flex flex-wrap gap-3">
		<Button variant="destructive" disabled={busy || !chosen} onclick={reset}>
			{#if !chosen}Reset{:else if chosen.points.length > 1}Reset {chosen.points.length} lessons{:else}Reset this lesson{/if}
		</Button>
		<Button variant="ghost" onclick={() => dialog?.close()}>Cancel</Button>
	</div>
</dialog>
