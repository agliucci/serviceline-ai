<script lang="ts">
  import { onMount } from 'svelte';
  import VoiceWaveform from './VoiceWaveform.svelte';
  import StatusBadge from './StatusBadge.svelte';

  type Step =
    | 'ringing'
    | 'talk'
    | 'zip'
    | 'verified'
    | 'issue'
    | 'priority'
    | 'slot'
    | 'confirmed'
    | 'trail';

  let step = $state<Step>('ringing');

  const order: Step[] = [
    'ringing',
    'talk',
    'zip',
    'verified',
    'issue',
    'priority',
    'slot',
    'confirmed',
    'trail'
  ];

  onMount(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {
      step = 'trail';
      return;
    }
    step = 'talk';
    let i = 1;
    const id = window.setInterval(() => {
      i = Math.min(i + 1, order.length - 1);
      step = order[i];
      if (i >= order.length - 1) window.clearInterval(id);
    }, 850);
    return () => window.clearInterval(id);
  });

  function shown(s: Step) {
    return order.indexOf(step) >= order.indexOf(s);
  }

  const timer = $derived(
    shown('trail') ? '00:48' : shown('confirmed') ? '00:36' : shown('zip') ? '00:24' : '00:12'
  );

  const extractRows: { key: Step; label: string; value: string; tone: 'good' | 'warm' | '' }[] = [
    { key: 'verified', label: 'Service area', value: 'Verified', tone: 'good' },
    { key: 'issue', label: 'Issue', value: 'No heat', tone: '' },
    { key: 'priority', label: 'Priority', value: 'Urgent', tone: 'warm' },
    { key: 'slot', label: 'Availability', value: 'Tomorrow · 8–10 AM', tone: '' },
    { key: 'confirmed', label: 'Booking', value: 'Held & confirmed', tone: 'good' }
  ];
</script>

<div class="relative min-h-[32rem] sm:min-h-[36rem]" aria-live="polite">
  <div
    class="pointer-events-none absolute -inset-3 rounded-[1.35rem] border border-white/[0.04] bg-[var(--bg-secondary)]/40 md:-inset-5"
    aria-hidden="true"
  ></div>
  <div
    class="pointer-events-none absolute -right-8 top-16 hidden h-48 w-48 rounded-full bg-[radial-gradient(circle,rgba(76,167,255,0.32),transparent_70%)] lg:block"
    aria-hidden="true"
  ></div>
  <div
    class="pointer-events-none absolute -bottom-10 -left-6 hidden h-40 w-40 rounded-full bg-[radial-gradient(circle,rgba(87,217,154,0.16),transparent_70%)] lg:block"
    aria-hidden="true"
  ></div>

  <div
    class="relative flex min-h-[32rem] flex-col overflow-hidden rounded-[1.15rem] border border-white/[0.1] bg-[linear-gradient(165deg,rgba(18,34,49,0.94),rgba(7,16,25,0.97))] shadow-[0_40px_120px_rgba(0,0,0,0.55),0_0_0_1px_rgba(76,167,255,0.08)] backdrop-blur-xl sm:min-h-[36rem]"
  >
    <div
      class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_80%_0%,rgba(76,167,255,0.16),transparent_45%)]"
      aria-hidden="true"
    ></div>

    <div class="relative grid flex-1 lg:grid-cols-[1.15fr_0.85fr]">
      <div class="flex flex-col border-b border-white/[0.07] p-5 sm:p-6 lg:border-b-0 lg:border-r lg:p-7">
        <div class="flex items-start justify-between gap-4">
          <div>
            <div class="flex flex-wrap items-center gap-2.5">
              <StatusBadge label={shown('talk') ? 'Live call' : 'Incoming call'} tone="live" />
              <span class="font-mono text-[0.7rem] text-[var(--text-muted)]">{timer}</span>
            </div>
            <p class="mt-4 text-2xl font-semibold tracking-tight sm:text-3xl">Springfield, MA</p>
            <p class="mt-1 text-sm text-[var(--text-muted)]">No heat · Residential</p>
          </div>
          <VoiceWaveform active={shown('talk') && !shown('trail')} size="lg" />
        </div>

        <div class="mt-8 flex-1 space-y-4">
          {#if shown('talk')}
            <div class="anim-line flex gap-3">
              <span
                class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white/10 text-[0.65rem] font-semibold text-[var(--text-muted)]"
                >C</span
              >
              <div class="min-w-0">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">Caller</p>
                <p class="mt-1 text-[0.95rem] leading-relaxed sm:text-base">
                  “Our heat stopped working sometime last night.”
                </p>
              </div>
            </div>
          {:else}
            <p class="text-sm text-[var(--text-muted)]">Connecting…</p>
          {/if}
          {#if shown('zip')}
            <div class="anim-line flex gap-3">
              <span
                class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[rgba(76,167,255,0.18)] text-[0.65rem] font-semibold text-[var(--blue)]"
                >SL</span
              >
              <div class="min-w-0">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--blue)]">ServiceLine</p>
                <p class="mt-1 text-[0.95rem] leading-relaxed sm:text-base">
                  “I can help with that. First, what ZIP code is the property in?”
                </p>
              </div>
            </div>
          {/if}
          {#if shown('verified')}
            <div class="anim-line flex gap-3">
              <span
                class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white/10 text-[0.65rem] font-semibold text-[var(--text-muted)]"
                >C</span
              >
              <div class="min-w-0">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">Caller</p>
                <p class="mt-1 text-[0.95rem] leading-relaxed sm:text-base">“01109.”</p>
              </div>
            </div>
          {/if}
          {#if shown('slot')}
            <div class="anim-line flex gap-3">
              <span
                class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[rgba(76,167,255,0.18)] text-[0.65rem] font-semibold text-[var(--blue)]"
                >SL</span
              >
              <div class="min-w-0">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--blue)]">ServiceLine</p>
                <p class="mt-1 text-[0.95rem] leading-relaxed sm:text-base">
                  “That ZIP is covered. I can hold tomorrow 8:00–10:00 AM.”
                </p>
              </div>
            </div>
          {/if}
        </div>

        {#if shown('confirmed')}
          <div
            class="anim-line mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] pt-5"
          >
            <div>
              <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--green)]">Appointment</p>
              <p class="text-lg font-semibold">Confirmed · Tomorrow 8–10 AM</p>
            </div>
            <button
              type="button"
              class="rounded-full border border-white/15 px-3.5 py-1.5 text-xs text-[var(--text-muted)] transition hover:border-white/30 hover:text-[var(--text)]"
            >
              Transfer to human
            </button>
          </div>
        {/if}
      </div>

      <div class="flex flex-col bg-black/25 p-5 sm:p-6 lg:p-7">
        <p class="font-mono text-[0.65rem] uppercase tracking-[0.14em] text-[var(--text-muted)]">Extracted</p>
        <dl class="mt-2 flex-1">
          {#each extractRows as row}
            {@const ready = shown(row.key)}
            <div class="flex items-baseline justify-between gap-3 border-b border-white/[0.06] py-3.5 last:border-0">
              <dt class="text-sm text-[var(--text-muted)]">{row.label}</dt>
              <dd
                class="min-h-[1.25rem] text-right text-sm font-medium"
                style={ready
                  ? row.tone === 'good'
                    ? 'color: var(--green)'
                    : row.tone === 'warm'
                      ? 'color: var(--warm)'
                      : ''
                  : 'color: rgba(255,255,255,0.2)'}
              >
                {ready ? row.value : '—'}
              </dd>
            </div>
          {/each}
        </dl>

        {#if shown('trail')}
          <ul class="anim-line mt-4 space-y-2.5 border-t border-white/[0.06] pt-5" aria-label="Call outcomes">
            {#each ['Customer confirmed', 'Appointment created', 'Team notified', 'Jobber synchronized'] as item}
              <li class="flex items-center gap-2.5 text-sm text-[var(--text-muted)]">
                <span class="status-dot"></span>
                {item}
              </li>
            {/each}
          </ul>
        {/if}
      </div>
    </div>
  </div>
</div>

<style>
  @media (prefers-reduced-motion: no-preference) {
    .anim-line {
      animation: rise-in 0.45s var(--ease) both;
    }
  }
</style>
