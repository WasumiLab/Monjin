<script lang="ts">
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import StaySignedIn from '#lib/components/StaySignedIn.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Input } from '#lib/components/ui/input/index.ts';
	import { Label } from '#lib/components/ui/label/index.ts';

	let name = $state('');
	let password = $state('');
	let stay = $state(false);
	let busy = $state(false);
	let error = $state('');

	async function signIn(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		error = '';
		try {
			await api.post('/auth/sign-in', { name, password, stay });
			// A full load, so that nothing of an earlier account is left in memory.
			location.replace('/');
		} catch (e) {
			error = message(e);
			busy = false;
		}
	}
</script>

<svelte:head><title>Sign in · Monjin</title></svelte:head>

<div class="mx-auto max-w-sm">
	<h1 class="text-2xl font-semibold tracking-tight">Sign in</h1>
	{#if page.url.searchParams.has('changed')}
		<div class="mt-4"><Notice tone="good">Your new password is set. Sign in with it.</Notice></div>
	{/if}
	<form class="mt-6 space-y-5" onsubmit={signIn}>
		<div class="space-y-1.5">
			<Label for="name">Name</Label>
			<Input id="name" bind:value={name} autocomplete="username" autocapitalize="off" spellcheck={false} required class="pointer-coarse:h-11" />
		</div>
		<PasswordInput id="password" label="Password" bind:value={password} />
		<StaySignedIn bind:checked={stay} />
		{#if error}<Notice>{error}</Notice>{/if}
		<Button type="submit" class="w-full pointer-coarse:h-11" disabled={busy}>Sign in</Button>
	</form>
	<p class="text-muted-foreground mt-8 text-sm">
		No account yet, or forgot your password? Ask the person who runs this Monjin for a link.
	</p>
</div>
