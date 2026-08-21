<script lang="ts">
  import { branding } from '$lib/branding';
  import type { ActionData, PageData } from './$types';

  let { data, form }: { data: PageData; form: ActionData } = $props();
</script>

<svelte:head><title>Reset password · {branding.productName}</title></svelte:head>

<section class="mkt-container max-w-lg py-16 md:py-24">
  <h1 class="text-4xl font-semibold tracking-tight">Reset password</h1>
  {#if !data.authReady}
    <p class="mt-4 text-sm text-[var(--warm)]">Auth is not connected yet.</p>
  {/if}
  {#if form?.message}
    <p class="mt-4 text-sm text-[var(--text-muted)]">{form.message}</p>
  {/if}
  <form class="mt-8 space-y-4" method="post">
    <label class="block text-sm font-medium">
      Email
      <input class="mt-2 w-full rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2.5" type="email" name="email" required value={form && 'email' in form ? String(form.email ?? '') : ''} />
    </label>
    <button class="btn btn-primary" type="submit">Send reset link</button>
  </form>
</section>
