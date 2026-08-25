<script lang="ts">
  import { page } from '$app/stores';
  import { branding } from '$lib/branding';
  let { children, data } = $props();

  const links = [
    ['Overview', '/app'],
    ['Calls', '/app/calls'],
    ['Leads', '/app/leads'],
    ['Appointments', '/app/appointments'],
    ['Agent', '/app/agent'],
    ['Integrations', '/app/integrations'],
    ['Team', '/app/team'],
    ['Billing', '/app/billing'],
    ['Settings', '/app/settings']
  ];

  function isActive(href: string, pathname: string): boolean {
    if (href === '/app') return pathname === '/app' || pathname === '/app/';
    return pathname === href || pathname.startsWith(href + '/');
  }

  const firstRun = $derived(!data.onboardingCompleted);
</script>

{#if firstRun}
  <div class="min-h-screen bg-[var(--bg-deep)] text-[var(--text)]">
    <header class="border-b border-[var(--border)] bg-[var(--bg-elevated)]/80 px-4 py-4 backdrop-blur md:px-6">
      <div class="mx-auto flex max-w-3xl items-center justify-between gap-4">
        <div class="flex items-center gap-2.5">
          <img src="/brand-mark.png" alt="" width="28" height="28" class="h-7 w-7 rounded-md" />
          <div>
            <p class="text-lg font-semibold tracking-tight">{branding.productName}</p>
            <p class="text-xs text-[var(--text-muted)]">First-run setup</p>
          </div>
        </div>
        <div class="flex items-center gap-3 text-sm text-[var(--text-muted)]">
          {#if data.userEmail}
            <span class="hidden sm:inline">{data.userEmail}</span>
          {/if}
          <a class="btn btn-secondary !px-3 !py-1.5 !text-sm" href="/signout">Log out</a>
        </div>
      </div>
    </header>
    <main class="mx-auto max-w-3xl px-4 py-8 md:px-6">
      {#if data.apiError}
        <p
          class="mb-4 rounded-xl border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-3 text-sm text-[var(--critical)]"
        >
          {data.apiError}
        </p>
      {/if}
      {@render children()}
    </main>
  </div>
{:else}
  <div class="app-shell">
    <div class="mx-auto grid max-w-7xl gap-6 px-4 py-6 md:grid-cols-[15rem_1fr] md:px-6">
      <nav class="app-shell__nav h-fit rounded-2xl p-4" aria-label="Dashboard">
        <div class="flex items-center gap-2.5">
          <img src="/brand-mark.png" alt="" width="28" height="28" class="h-7 w-7 rounded-md" />
          <p class="text-base font-semibold tracking-tight text-[var(--text)]">{branding.productName}</p>
        </div>
        {#if data.organization}
          <p class="mt-1 text-xs font-medium text-[var(--text-muted)]">{data.organization.name}</p>
          <p class="mt-1 text-xs text-[var(--text-muted)]">
            Status: <span class="font-semibold text-[var(--green)]">{data.organization.status}</span>
          </p>
        {:else if data.userEmail}
          <p class="mt-1 text-xs text-[var(--text-muted)]">{data.userEmail}</p>
        {/if}
        {#if data.apiError}
          <p
            class="mt-3 rounded-lg border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-2 text-xs text-[var(--critical)]"
          >
            {data.apiError}
          </p>
        {/if}
        <ul class="mt-5 space-y-1 text-sm">
          {#each links as [label, href]}
            <li>
              <a
                class="block rounded-lg px-2 py-1.5 {isActive(href, $page.url.pathname) ? 'is-active' : ''}"
                {href}>{label}</a
              >
            </li>
          {/each}
        </ul>
        <div class="mt-6 border-t border-[var(--border)] pt-4">
          {#if data.userEmail}
            <p class="mb-2 truncate px-2 text-xs text-[var(--text-muted)]">{data.userEmail}</p>
          {/if}
          <a class="block rounded-lg px-2 py-1.5 text-sm text-[var(--text-muted)] hover:text-[var(--text)]" href="/signout"
            >Log out</a
          >
        </div>
      </nav>
      <section class="min-w-0">{@render children()}</section>
    </div>
  </div>
{/if}
