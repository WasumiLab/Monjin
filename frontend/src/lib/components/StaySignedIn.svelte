<script lang="ts">
	import { STAYS_FOR_DAYS } from '#lib/types.ts';

	let { checked = $bindable() }: { checked: boolean } = $props();
</script>

<label class="flex cursor-pointer items-start gap-3 pointer-coarse:py-2">
	<input type="checkbox" bind:checked class="accent-primary mt-1 size-4 shrink-0" />
	<span>
		Stay signed in
		<span class="text-muted-foreground block text-sm">
			Monjin then keeps a cookie in this browser until {STAYS_FOR_DAYS} days pass without a visit. Leave it off on a computer
			you share.
		</span>
	</span>
</label>
