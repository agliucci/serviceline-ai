<script lang="ts">
  import { branding } from '$lib/branding';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
</script>

<svelte:head><title>Sign in · {branding.productName}</title></svelte:head>

<section class="mkt-container max-w-lg py-16 md:py-24">
  <p class="mkt-eyebrow">Welcome back</p>
  <h1 class="mt-4 text-4xl font-semibold tracking-tight">Sign in</h1>

  {#if !data.authReady}
    <p class="mt-4 rounded-xl border border-[rgba(255,191,105,0.35)] bg-[rgba(255,191,105,0.08)] p-3 text-sm text-[var(--warm)]">
      Auth is not connected yet. Add Supabase keys to <code>.env</code>, then restart <code>make dev</code>.
    </p>
  {/if}
  {#if form?.message}
    <p class="mt-4 rounded-xl border border-[rgba(255,114,114,0.35)] bg-[rgba(255,114,114,0.08)] p-3 text-sm text-[var(--critical)]">
      {form.message}
    </p>
  {/if}

  <form class="mt-8 space-y-4" method="post" action="?/login">
    <input type="hidden" name="next" value={form && 'next' in form ? String(form.next ?? data.next) : data.next} />
    <label class="block text-sm font-medium">
      Email
      <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" type="email" name="email" required autocomplete="username" value={form && 'email' in form ? String(form.email ?? '') : ''} />
    </label>
    <label class="block text-sm font-medium">
      Password
      <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" type="password" name="password" required autocomplete="current-password" />
    </label>
    <button class="btn btn-primary w-full" type="submit">Sign in</button>
    <p class="text-sm text-[var(--text-muted)]">
      <a class="underline underline-offset-2" href="/forgot-password">Forgot password</a>
      ·
      <a class="underline underline-offset-2" href={`/signup?next=${encodeURIComponent(data.next)}`}>Create an account</a>
    </p>
  </form>
</section>
