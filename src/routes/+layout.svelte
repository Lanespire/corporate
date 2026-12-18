<script lang="ts">
	import { afterNavigate } from '$app/navigation';

	const { children } = $props();

	afterNavigate(({ from, to }) => {
		if (from && to && from.url.pathname !== to.url.pathname) {
			window.dispatchEvent(new Event('lanespire:pageview'));
		}
	});
</script>

{@render children()}
