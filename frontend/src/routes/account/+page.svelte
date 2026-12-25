<script lang="ts">
	import { session, signOut } from '#lib/account.svelte.ts';
	import { api, message } from '#lib/api.ts';
	import Accounts from '#lib/components/Accounts.svelte';
	import Invitations from '#lib/components/Invitations.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';

	let changing = $state(false);
	let current = $state('');
	let next = $state('');
	let changed = $state(false);
	let busy = $state(false);
	let error = $state('');

	function close() {
		changing = false;
		current = next = error = '';
	}

	async function change(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		error = '';
		try {
			await api.put('/auth/password', { current, new: next });
			close();
			changed = true;
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head><title>Account · Monjin</title></svelte:head>

<h1 class="text-2xl font-semibold tracking-tight">Account</h1>
<p class="text-muted-foreground mt-1">
	Signed in as <span class="text-foreground font-medium">{session.account?.name}</span>{session.account?.is_admin ? ', admin' : ''}.
</p>

{#if changing}
	<form class="mt-6 max-w-sm space-y-5" onsubmit={change}>
		<!-- So that a password manager knows whose password it saves. -->
		<input type="text" value={session.account?.name} autocomplete="username" readonly hidden />
		<PasswordInput id="current" label="Current password" bind:value={current} focused />
		<PasswordInput id="new" label="New password" bind:value={next} isNew />
		<p class="text-muted-foreground text-sm">You stay signed in here and are signed out everywhere else.</p>
		{#if error}<Notice>{error}</Notice>{/if}
		<div class="flex gap-3">
			<Button type="submit" disabled={busy}>Change password</Button>
			<Button variant="ghost" onclick={close}>Cancel</Button>
		</div>
	</form>
{:else}
	{#if changed}<div class="mt-4"><Notice tone="good">Your password is changed.</Notice></div>{/if}
	<div class="mt-6 flex flex-wrap gap-3">
		<Button onclick={signOut}>Sign out</Button>
		<Button variant="outline" onclick={() => ((changing = true), (changed = false))}>Change password</Button>
	</div>
{/if}

{#if session.account?.is_admin}
	<Invitations />
	<Accounts />
{/if}
