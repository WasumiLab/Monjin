<script lang="ts">
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';

	const secret = $derived(page.url.hash.slice(1));

	let password = $state('');
	let busy = $state(false);
	let error = $state('');

	async function reset(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		error = '';
		try {
			await api.post('/auth/reset', { secret, password });
			location.replace('/sign-in?changed');
		} catch (e) {
			error = message(e);
			busy = false;
		}
	}
</script>

<svelte:head><title>New password · Monjin</title></svelte:head>

<div class="mx-auto max-w-sm">
	<h1 class="text-2xl font-semibold tracking-tight">Choose a new password</h1>
	{#if !secret}
		<div class="mt-4"><Notice>This link is incomplete. Copy all of it, also the part after the #.</Notice></div>
	{:else}
		<p class="text-muted-foreground mt-1">You are then signed out everywhere and sign in with the new one.</p>
		<form class="mt-6 space-y-5" onsubmit={reset}>
			<PasswordInput id="password" label="New password" bind:value={password} isNew />
			{#if error}<Notice>{error}</Notice>{/if}
			<Button type="submit" class="w-full pointer-coarse:h-11" disabled={busy}>Set password</Button>
		</form>
	{/if}
</div>
