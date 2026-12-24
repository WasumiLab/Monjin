<script lang="ts">
	import '../app.css';
	import BookOpen from '@lucide/svelte/icons/book-open';
	import House from '@lucide/svelte/icons/house';
	import Plug from '@lucide/svelte/icons/plug';
	import User from '@lucide/svelte/icons/user';
	import { page } from '$app/state';

	let { children } = $props();

	const links = [
		{ href: '/', label: 'Home', icon: House },
		{ href: '/words', label: 'Words', icon: BookOpen },
		{ href: '/profile', label: 'Profile', icon: User },
		{ href: '/anki', label: 'Anki', icon: Plug }
	];
</script>

<header class="mx-auto flex max-w-4xl items-center justify-between px-4 pt-5 sm:px-6">
	<a href="/" class="flex items-center gap-2.5" aria-label="Monjin, home">
		<span class="bg-seal font-ja grid size-8 place-items-center rounded-sm text-lg leading-none text-white" lang="ja">門</span>
		<span class="text-lg font-semibold tracking-tight">Monjin</span>
	</a>
	<!-- One list of links: along the top on a laptop, a thumb-reach bar at the bottom of a phone. -->
	<nav
		aria-label="Main"
		class="bg-card max-sm:fixed max-sm:inset-x-0 max-sm:bottom-0 max-sm:z-10 max-sm:border-t max-sm:pb-[env(safe-area-inset-bottom)] sm:bg-transparent"
	>
		<ul class="flex sm:gap-1">
			{#each links as { href, label, icon: Icon } (href)}
				{@const current = page.url.pathname === href}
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
</header>

<main class="mx-auto max-w-4xl px-4 pt-10 pb-28 sm:px-6">
	{@render children()}
</main>
