<script lang="ts">
  import { displayPhone, titleCase } from '$lib/format';
  let { data } = $props();
  const settings = $derived(data.settings);
</script>

<svelte:head><title>Settings · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Settings</h1>
<p class="mt-2 text-sm text-slate-600">Organization profile and data policies for your account.</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if settings}
  <dl class="mt-6 max-w-xl space-y-3 rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm text-sm">
    <div class="flex justify-between gap-4 border-b border-[var(--line)] pb-3">
      <dt class="text-slate-500">Company</dt>
      <dd class="font-medium text-right">{settings.name}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-[var(--line)] pb-3">
      <dt class="text-slate-500">Status</dt>
      <dd class="font-medium">{titleCase(settings.status)}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-[var(--line)] pb-3">
      <dt class="text-slate-500">Time zone</dt>
      <dd class="font-medium">{settings.time_zone || '—'}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-[var(--line)] pb-3">
      <dt class="text-slate-500">Public phone</dt>
      <dd class="font-medium">{displayPhone(settings.public_phone)}</dd>
    </div>
    <div class="flex justify-between gap-4 border-b border-[var(--line)] pb-3">
      <dt class="text-slate-500">Email</dt>
      <dd class="font-medium">{settings.email || '—'}</dd>
    </div>
    <div class="flex justify-between gap-4">
      <dt class="text-slate-500">Website</dt>
      <dd class="font-medium">{settings.website || '—'}</dd>
    </div>
  </dl>

  <section class="mt-6 max-w-xl rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
    <h2 class="font-semibold">Privacy & retention</h2>
    <p class="mt-2 text-sm text-slate-600">{settings.retention_note}</p>
    <p class="mt-3 text-sm text-slate-600">
      Data export and account deletion requests are scheduled — never instant — and will be available
      in this panel next.
    </p>
  </section>
{/if}
