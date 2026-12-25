<script lang="ts">
	import Eye from '@lucide/svelte/icons/eye';
	import EyeOff from '@lucide/svelte/icons/eye-off';
	import { onMount } from 'svelte';
	import type { FullAutoFill } from 'svelte/elements';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Input } from '#lib/components/ui/input/index.ts';
	import { Label } from '#lib/components/ui/label/index.ts';
	import { PASSWORD_MAX, PASSWORD_MIN } from '#lib/types.ts';

	let {
		id,
		label,
		value = $bindable(),
		isNew = false,
		focused = false
	}: { id: string; label: string; value: string; isNew?: boolean; focused?: boolean } = $props();

	let input = $state<HTMLInputElement | null>(null);
	let shown = $state(false);
	const autocomplete: FullAutoFill = $derived(isNew ? 'new-password' : 'current-password');
	onMount(() => {
		if (focused) input?.focus();
	});
</script>

<div class="space-y-1.5">
	<Label for={id}>{label}</Label>
	<div class="relative">
		<Input
			{id}
			bind:ref={input}
			type={shown ? 'text' : 'password'}
			bind:value
			{autocomplete}
			required
			minlength={isNew ? PASSWORD_MIN : undefined}
			maxlength={PASSWORD_MAX}
			autocapitalize="off"
			spellcheck={false}
			aria-describedby={isNew ? `${id}-rule` : undefined}
			class="pr-10 pointer-coarse:h-11 pointer-coarse:pr-12"
		/>
		<Button
			variant="ghost"
			size="icon-sm"
			class="absolute top-1/2 right-0.5 -translate-y-1/2 pointer-coarse:size-10"
			aria-label={shown ? 'Hide the password' : 'Show the password'}
			onclick={() => (shown = !shown)}
		>
			{#if shown}<EyeOff />{:else}<Eye />{/if}
		</Button>
	</div>
	{#if isNew}<p id="{id}-rule" class="text-muted-foreground text-sm">At least {PASSWORD_MIN} characters. A few random words work well.</p>{/if}
</div>
