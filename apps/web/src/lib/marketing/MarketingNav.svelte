<script lang="ts">
  import { onMount } from 'svelte';
  import { branding } from '$lib/branding';
  import { page } from '$app/stores';
  import { afterNavigate } from '$app/navigation';

  let open = $state(false);
  let solid = $state(false);

  const links = [
    { href: '/product', label: 'Product' },
    { href: '/how-it-works', label: 'How It Works' },
    { href: '/security', label: 'Security' },
    { href: '/pricing', label: 'Pricing' }
  ];

  onMount(() => {
    const onScroll = () => {
      solid = window.scrollY > 24;
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  });

  afterNavigate(() => {
    open = false;
    if (typeof document !== 'undefined') document.body.style.overflow = '';
  });
</script>

<header class="fixed inset-x-0 top-0 z-50">
  <div
    class="border-b transition-[background,border-color,backdrop-filter] duration-300"
    style={`height: var(--nav-h); border-color: ${solid || open ? 'var(--border)' : 'transparent'}; background: ${solid || open ? 'rgba(7,16,25,0.92)' : 'rgba(7,16,25,0.35)'}; backdrop-filter: blur(14px);`}
  >
    <div class="mkt-container-wide flex h-full items-center justify-between gap-4">
      <a href="/" class="flex items-center gap-2.5 text-[0.95rem] font-semibold tracking-tight text-[var(--text)] md:text-base">
        <img src="/brand-mark.png" alt="" width="28" height="28" class="h-7 w-7 rounded-md" />
        {branding.productName}
      </a>

      <nav class="hidden items-center gap-1 lg:flex" aria-label="Primary">
        {#each links as link}
          <a
            href={link.href}
            class="rounded-full px-3 py-2 text-sm text-[var(--text-muted)] transition hover:text-[var(--text)]"
            aria-current={$page.url.pathname === link.href ? 'page' : undefined}
          >
            {link.label}
          </a>
        {/each}
      </nav>

      <div class="hidden items-center gap-2 lg:flex">
        <a href="/signin" class="rounded-full px-3 py-2 text-sm text-[var(--text-muted)] hover:text-[var(--text)]"
          >Sign In</a
        >
        {#if branding.bookingUrl}
          <a
            href={branding.bookingUrl}
            class="rounded-full px-3 py-2 text-sm text-[var(--text-muted)] hover:text-[var(--text)]"
            target="_blank"
            rel="noopener noreferrer">Book a walkthrough</a
          >
        {/if}
        <a href="/signup" class="btn btn-primary !px-4 !py-2 text-sm">Get started</a>
      </div>

      <button
        type="button"
        id="mobile-menu-toggle"
        class="inline-flex items-center justify-center rounded-full border border-[var(--border)] px-3 py-2 text-sm text-[var(--text)] lg:hidden"
        aria-expanded={open}
        aria-controls="mobile-nav"
        aria-label={open ? 'Close menu' : 'Open menu'}
        onclick={() => {
          open = !open;
          document.body.style.overflow = open ? 'hidden' : '';
        }}
      >
        {open ? 'Close' : 'Menu'}
      </button>
    </div>
  </div>

  {#if open}
    <div
      id="mobile-nav"
      class="absolute inset-x-0 top-[var(--nav-h)] z-50 border-b border-[var(--border)] bg-[rgba(7,16,25,0.98)] px-4 py-4 shadow-2xl lg:hidden"
    >
      <nav class="mx-auto flex max-w-lg flex-col gap-1" aria-label="Mobile">
        {#each links as link}
          <a
            href={link.href}
            class="rounded-lg px-3 py-3 text-[var(--text)] hover:bg-white/5"
            onclick={() => {
              open = false;
              document.body.style.overflow = '';
            }}>{link.label}</a
          >
        {/each}
        <a
          href="/signin"
          class="rounded-lg px-3 py-3 text-[var(--text-muted)]"
          onclick={() => {
            open = false;
            document.body.style.overflow = '';
          }}>Sign In</a
        >
        {#if branding.bookingUrl}
          <a
            href={branding.bookingUrl}
            class="rounded-lg px-3 py-3 text-[var(--text-muted)]"
            target="_blank"
            rel="noopener noreferrer"
            onclick={() => {
              open = false;
              document.body.style.overflow = '';
            }}>Book a walkthrough</a
          >
        {/if}
        <a
          href="/signup"
          class="btn btn-primary mt-2 w-full"
          onclick={() => {
            open = false;
            document.body.style.overflow = '';
          }}>Get started</a
        >
      </nav>
    </div>
  {/if}
</header>
