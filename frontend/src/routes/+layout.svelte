<script lang="ts">
	import '../app.css';
	import BookOpen from '@lucide/svelte/icons/book-open';
	import GraduationCap from '@lucide/svelte/icons/graduation-cap';
	import House from '@lucide/svelte/icons/house';
	import Plug from '@lucide/svelte/icons/plug';
	import NotebookPen from '@lucide/svelte/icons/notebook-pen';
	import CircleUser from '@lucide/svelte/icons/circle-user';
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { finish, load, onstorage, session } from '#lib/account.svelte.ts';
	import Notice from '#lib/components/Notice.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';

	let { children } = $props();

	const links = [
		{ href: '/', label: 'Home', icon: House },
		{ href: '/grammar', label: 'Grammar', icon: GraduationCap },
		{ href: '/words', label: 'Words', icon: BookOpen },
		{ href: '/profile', label: 'Profile', icon: NotebookPen },
		{ href: '/anki', label: 'Anki', icon: Plug },
		{ href: '/account', label: 'Account', icon: CircleUser }
	];

	// For people without a login. Nothing on them belongs to an account.
	const open = $derived(['/sign-in', '/join', '/reset'].includes(page.url.pathname));
	/** The website with its navigation: only for someone who is signed in and stays. */
	const shown = $derived(!open && !!session.account && !session.signingOut);

	onMount(() => {
		if (!open) load();
	});

	$effect(() => {
		if (!session.signingOut) return;
		finish();
		// The browser notices a lost connection, but not a server that is down.
		const timer = setInterval(finish, 10_000);
		return () => clearInterval(timer);
	});
</script>

<!-- pageshow: the back button can bring a page back from memory, with the data of someone who signed out. -->
<svelte:window
	onstorage={(e) => !open && onstorage(e)}
	ononline={() => session.signingOut && finish()}
	onpageshow={(e) => e.persisted && location.reload()}
/>

<header class="mx-auto flex max-w-4xl items-center justify-between px-4 pt-5 sm:px-6">
	<svelte:element
		this={shown ? 'a' : 'div'}
		href={shown ? '/' : undefined}
		aria-label={shown ? 'Monjin, home' : undefined}
		class="flex items-center gap-2.5"
	>
		<span class="bg-seal font-ja grid size-8 place-items-center rounded-sm text-lg leading-none text-white" lang="ja">門</span>
		<span class="text-lg font-semibold tracking-tight">Monjin</span>
	</svelte:element>
	{#if shown}
		<!-- One list of links: along the top on a laptop, a thumb-reach bar at the bottom of a phone. -->
		<nav
			aria-label="Main"
			class="bg-card max-sm:fixed max-sm:inset-x-0 max-sm:bottom-0 max-sm:z-10 max-sm:border-t max-sm:pb-[env(safe-area-inset-bottom)] sm:bg-transparent"
		>
			<ul class="flex sm:gap-1">
				{#each links as { href, label, icon: Icon } (href)}
					{@const current = page.url.pathname === href || page.url.pathname.startsWith(`${href}/`)}
					<li class="max-sm:flex-1">
						<a
							{href}
							aria-current={current ? 'page' : undefined}
							class={[
								'focus-visible:ring-ring flex items-center gap-1 rounded-md text-xs outline-none focus-visible:ring-2 max-sm:flex-col max-sm:py-2 sm:px-3 sm:py-1.5 sm:text-sm',
								current ? 'text-primary sm:bg-accent font-medium' : 'text-muted-foreground hover:text-foreground'
							]}
						>
							<Icon class="size-5 sm:hidden" />
							{label}
						</a>
					</li>
				{/each}
			</ul>
		</nav>
	{/if}
</header>

<main class="mx-auto max-w-4xl px-4 pt-10 pb-28 sm:px-6">
	{#if session.signingOut && !open}
		<h1 class="text-2xl font-semibold tracking-tight">Signing out…</h1>
		{#if session.stuck}
			<p class="mt-2 max-w-xl">
				{navigator.onLine ? 'Monjin doesn’t answer.' : 'You’re offline.'} Your data is hidden here, and Monjin finishes
				signing you out as soon as there is a connection.
			</p>
			<Button class="mt-6" onclick={finish}>Try now</Button>
		{/if}
	{:else if open || session.account}
		{@render children()}
	{:else if session.error}
		<Notice>{session.error}</Notice>
		<Button class="mt-6" variant="outline" onclick={load}>Try again</Button>
	{/if}
</main>
