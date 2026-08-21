<script lang="ts">
  import { enhance } from '$app/forms';
  import { displayPhone, titleCase } from '$lib/format';
  let { data, form } = $props();
  const settings = $derived(form?.settings ?? data.settings);
</script>

<svelte:head><title>Settings · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Settings</h1>
<p class="mt-2 text-sm text-slate-600">
  Company profile used on the phone line and in confirmations. Keep it accurate so callers trust you.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if form?.message}
  <p
    class="mt-4 rounded border p-3 text-sm {form.ok
      ? 'border-teal-300 bg-teal-50 text-teal-900'
      : 'border-red-300 bg-red-50 text-red-900'}"
  >
    {form.message}
  </p>
{/if}

{#if settings}
  <form
    method="POST"
    action="?/save"
    class="mt-6 max-w-xl space-y-4 rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm"
    use:enhance
  >
    <input type="hidden" name="organization_id" value={data.organizationId || settings.id} />
    <div>
      <label class="block text-sm font-medium text-slate-700" for="name">Company name</label>
      <input
        id="name"
        name="name"
        required
        value={settings.name}
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
    </div>
    <div>
      <label class="block text-sm font-medium text-slate-700" for="time_zone">Time zone</label>
      <input
        id="time_zone"
        name="time_zone"
        required
        value={settings.time_zone || 'America/New_York'}
        placeholder="America/Chicago"
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
      <p class="mt-1 text-xs text-slate-500">IANA name, e.g. America/New_York or America/Chicago.</p>
    </div>
    <div>
      <label class="block text-sm font-medium text-slate-700" for="public_phone">Public phone</label>
      <input
        id="public_phone"
        name="public_phone"
        value={settings.public_phone || ''}
        placeholder="+14135551234"
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
    </div>
    <div>
      <label class="block text-sm font-medium text-slate-700" for="email">Email</label>
      <input
        id="email"
        name="email"
        type="email"
        value={settings.email || ''}
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
    </div>
    <div>
      <label class="block text-sm font-medium text-slate-700" for="website">Website</label>
      <input
        id="website"
        name="website"
        value={settings.website || ''}
        placeholder="https://"
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
    </div>
    <div class="flex items-center justify-between gap-3 border-t border-[var(--line)] pt-4">
      <p class="text-xs text-slate-500">Status: {titleCase(settings.status)}</p>
      <button
        type="submit"
        class="rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900"
      >
        Save changes
      </button>
    </div>
  </form>

  <section class="mt-6 max-w-xl rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
    <h2 class="font-semibold">Privacy & retention</h2>
    <p class="mt-2 text-sm text-slate-600">{settings.retention_note}</p>
    {#if settings.public_phone}
      <p class="mt-3 text-sm text-slate-600">Listed phone: {displayPhone(settings.public_phone)}</p>
    {/if}
  </section>
{/if}
