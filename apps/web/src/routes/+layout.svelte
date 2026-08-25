<script lang="ts">
  import '../app.css';
  import { page } from '$app/stores';
  import { env } from '$env/dynamic/public';
  import MarketingNav from '$lib/marketing/MarketingNav.svelte';
  import MarketingFooter from '$lib/marketing/MarketingFooter.svelte';

  let { children } = $props();

  const isAppShell = $derived(
    $page.url.pathname.startsWith('/app') || $page.url.pathname.startsWith('/platform')
  );

  /** Google Analytics measurement ID (G-…). Empty in local/dev unless set. */
  const gaId = (() => {
    const raw = (env.PUBLIC_GA_MEASUREMENT_ID || '').trim();
    return /^G-[A-Z0-9]+$/i.test(raw) ? raw : '';
  })();
</script>

{#if gaId}
  <svelte:head>
    <script async src="https://www.googletagmanager.com/gtag/js?id={gaId}"></script>
    {@html `<script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', '${gaId}');
    </script>`}
  </svelte:head>
{/if}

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
