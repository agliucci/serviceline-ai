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
<p class="mt-1 text-sm text-slate-600">What the caller needed — for dispatch, not just a log.</p>

<dl class="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Caller</dt>
    <dd class="mt-1 font-medium">{displayPhone(call.from)}</dd>
  </div>
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">When</dt>
    <dd class="mt-1 font-medium">{formatWhen(call.started_at)}</dd>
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
  <div class="rounded-xl border border-[var(--line)] bg-white p-4">
    <dt class="text-xs uppercase tracking-wide text-slate-500">Outcome</dt>
    <dd class="mt-1 font-medium">{titleCase(call.outcome || call.status)}</dd>
  </div>
</dl>

{#if call.summary}
  <section class="mt-6 rounded-xl border border-[var(--line)] bg-white p-4">
    <h2 class="font-semibold">Summary</h2>
    <p class="mt-2 text-sm leading-relaxed text-slate-800">{call.summary}</p>
    {#if call.sentiment}
      <p class="mt-3 text-xs text-slate-500">Caller sentiment: {titleCase(call.sentiment)}</p>
    {/if}
  </section>
{/if}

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
  <h2 class="font-semibold">Transcript</h2>
  {#if call.transcript}
    <pre
      class="mt-3 max-h-[28rem] overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-sm leading-relaxed text-slate-800"
    >{call.transcript}</pre>
  {:else}
    <p class="mt-2 text-sm text-slate-600">
      Transcript appears after the call is analyzed. Older calls may need a refresh once analysis is
      backfilled.
    </p>
  {/if}
</section>

<section class="mt-6 rounded-xl border border-[var(--line)] bg-white p-4">
  <h2 class="font-semibold">Recording</h2>
  <p class="mt-2 text-sm text-slate-600">{call.recording_note}</p>
  {#if call.recording_url}
    <p class="mt-3">
      <a
        class="inline-flex rounded-lg bg-teal-800 px-3 py-2 text-sm font-medium text-white hover:bg-teal-900"
        href={call.recording_url}
        target="_blank"
        rel="noopener noreferrer"
      >
        Play recording
      </a>
    </p>
  {/if}
</section>
