<script lang="ts">
  import { displayPhone, formatDuration, formatWhen, titleCase } from '$lib/format';
  let { data } = $props();
  const call = $derived(data.call);
</script>

<svelte:head><title>Call detail · ServiceLine AI</title></svelte:head>

<p class="text-sm">
  <a class="text-teal-800 hover:underline" href="/app/calls">← Calls</a>
</p>
<h1 class="mt-2 text-2xl font-bold tracking-tight">Call detail</h1>

<dl class="mt-6 grid gap-3 sm:grid-cols-2">
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Caller</dt>
    <dd class="mt-1 font-medium">{displayPhone(call.from)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">When</dt>
    <dd class="mt-1 font-medium">{formatWhen(call.started_at)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Status</dt>
    <dd class="mt-1 font-medium">{titleCase(call.status)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Duration</dt>
    <dd class="mt-1 font-medium">{formatDuration(call.duration_seconds)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Intent</dt>
    <dd class="mt-1 font-medium">{titleCase(call.intent)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Urgency</dt>
    <dd class="mt-1 font-medium">{titleCase(call.urgency)}</dd>
  </div>
</dl>

{#if call.contact}
  <section class="mt-6 rounded-xl border border-[var(--line)] bg-white p-4">
    <h2 class="font-semibold">Contact</h2>
    <p class="mt-2 text-sm text-slate-700">
      {call.contact.name || '—'}
      {#if call.contact.email}
        · {call.contact.email}
      {/if}
      {#if call.contact.phone}
        · {displayPhone(call.contact.phone)}
      {/if}
    </p>
  </section>
{/if}

<section class="mt-6 rounded-xl border border-[var(--line)] bg-white p-4">
  <h2 class="font-semibold">Transcript & recording</h2>
  <p class="mt-2 text-sm text-slate-600">
    {call.recording_note ||
      'Transcripts and recordings appear here when enabled for your account and retention policy.'}
  </p>
</section>
