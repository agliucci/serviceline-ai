<script lang="ts">
  import '../app.css';
  import { page } from '$app/stores';
  import MarketingNav from '$lib/marketing/MarketingNav.svelte';
  import MarketingFooter from '$lib/marketing/MarketingFooter.svelte';

  let { children } = $props();

  const isAppShell = $derived(
    $page.url.pathname.startsWith('/app') || $page.url.pathname.startsWith('/platform')
  );
</script>

<a
  class="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:text-black"
  href="#main">Skip to content</a
>

{#if isAppShell}
  {@render children()}
{:else}
  <div class="min-h-screen bg-[var(--bg-deep)] text-[var(--text)]">
    <MarketingNav />
    <main id="main" class="pt-[var(--nav-h)]">
      {@render children()}
    </main>
    <MarketingFooter />
  </div>
{/if}
