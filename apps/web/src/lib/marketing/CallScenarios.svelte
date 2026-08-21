<script lang="ts">
  import VoiceWaveform from './VoiceWaveform.svelte';
  import StatusBadge from './StatusBadge.svelte';

  type ScenarioId = 'no-heat' | 'maintenance' | 'estimate';

  type Field = { label: string; value: string; tone?: 'good' | 'warm' | 'default' };

  const scenarios: Record<
    ScenarioId,
    {
      label: string;
      lines: { who: 'Caller' | 'ServiceLine'; text: string }[];
      fields: Field[];
    }
  > = {
    'no-heat': {
      label: 'No heat',
      lines: [
        { who: 'Caller', text: 'The furnace ran all night and the house is still freezing.' },
        { who: 'ServiceLine', text: 'I can help. What ZIP code is the property in?' },
        { who: 'Caller', text: '01109.' },
        { who: 'ServiceLine', text: 'That ZIP is in your service area. I have tomorrow 8–10 AM open.' }
      ],
      fields: [
        { label: 'Issue', value: 'No heat' },
        { label: 'ZIP', value: '01109 ✓', tone: 'good' },
        { label: 'Priority', value: 'Urgent', tone: 'warm' },
        { label: 'Customer', value: 'Returning' },
        { label: 'Next slot', value: 'Tomorrow, 8–10 AM', tone: 'good' }
      ]
    },
    maintenance: {
      label: 'Maintenance visit',
      lines: [
        { who: 'Caller', text: 'We need our annual tune-up before summer.' },
        { who: 'ServiceLine', text: 'Happy to set that up. Preferred days this week?' },
        { who: 'Caller', text: 'Thursday morning works.' },
        { who: 'ServiceLine', text: 'Thursday 9–11 AM is available. I can book that now.' }
      ],
      fields: [
        { label: 'Issue', value: 'Maintenance' },
        { label: 'ZIP', value: '01104 ✓', tone: 'good' },
        { label: 'Priority', value: 'Routine' },
        { label: 'Customer', value: 'Existing' },
        { label: 'Next slot', value: 'Thu 9–11 AM', tone: 'good' }
      ]
    },
    estimate: {
      label: 'Replacement estimate',
      lines: [
        { who: 'Caller', text: 'Our system is 18 years old. Can someone look at replacement options?' },
        { who: 'ServiceLine', text: 'Yes — we schedule estimate visits. Is this residential?' },
        { who: 'Caller', text: 'Yes, single family.' },
        { who: 'ServiceLine', text: 'I can offer Friday afternoon for an estimate consult.' }
      ],
      fields: [
        { label: 'Issue', value: 'Estimate' },
        { label: 'ZIP', value: '01089 ✓', tone: 'good' },
        { label: 'Priority', value: 'Sales' },
        { label: 'Customer', value: 'New lead' },
        { label: 'Next slot', value: 'Fri 1–3 PM', tone: 'good' }
      ]
    }
  };

  let active = $state<ScenarioId>('no-heat');
  let visibleLines = $state(0);
  let showFields = $state(false);

  const current = $derived(scenarios[active]);

  $effect(() => {
    const id = active;
    const lines = scenarios[id].lines;
    const reduced =
      typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (reduced) {
      visibleLines = lines.length;
      showFields = true;
      return;
    }

    visibleLines = 0;
    showFields = false;
    const timers: number[] = [];
    lines.forEach((_, i) => {
      timers.push(
        window.setTimeout(() => {
          visibleLines = i + 1;
          if (i + 1 >= lines.length) {
            timers.push(window.setTimeout(() => (showFields = true), 280));
          }
        }, 650 * (i + 1))
      );
    });

    return () => {
      for (const t of timers) window.clearTimeout(t);
    };
  });
</script>

<div class="relative">
  <div
    class="pointer-events-none absolute -inset-x-4 -top-8 h-48 bg-[radial-gradient(ellipse_at_center,rgba(76,167,255,0.14),transparent_65%)]"
    aria-hidden="true"
  ></div>

  <div
    class="relative overflow-hidden rounded-[1.15rem] border border-white/[0.1] bg-[var(--bg-elevated)]/80 shadow-[0_40px_100px_rgba(0,0,0,0.4)] backdrop-blur-sm"
  >
    <div
      class="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] px-4 py-3 sm:px-5"
      role="tablist"
      aria-label="Call scenarios"
    >
      <div class="flex flex-wrap gap-1.5">
        {#each Object.entries(scenarios) as [id, s]}
          <button
            type="button"
            role="tab"
            aria-selected={active === id}
            class="rounded-full px-3.5 py-1.5 text-sm transition"
            style={active === id
              ? 'background: rgba(76,167,255,0.16); color: var(--blue);'
              : 'color: var(--text-muted);'}
            onclick={() => (active = id as ScenarioId)}
          >
            {s.label}
          </button>
        {/each}
      </div>
      <StatusBadge label="Product walkthrough" tone="neutral" />
    </div>

    <div class="grid lg:grid-cols-[1.35fr_0.9fr]" role="tabpanel">
      <div class="border-b border-white/[0.07] p-5 sm:p-7 lg:border-b-0 lg:border-r">
        <div class="flex items-center justify-between gap-4">
          <div class="flex items-center gap-3">
            <span
              class="flex h-11 w-11 items-center justify-center rounded-full bg-[rgba(76,167,255,0.15)] text-sm font-semibold text-[var(--blue)]"
              aria-hidden="true">SL</span
            >
            <div>
              <p class="text-sm font-medium">ServiceLine answering</p>
              <p class="text-xs text-[var(--text-muted)]">Natural turn-taking · one question at a time</p>
            </div>
          </div>
          <VoiceWaveform active={visibleLines < current.lines.length || !showFields} size="lg" />
        </div>

        <div class="mt-8 space-y-5" aria-live="polite">
          {#each current.lines.slice(0, visibleLines) as line, idx}
            <div class="anim-line flex gap-3">
              <span
                class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-[0.65rem] font-semibold {line.who ===
                'Caller'
                  ? 'bg-white/10 text-[var(--text-muted)]'
                  : 'bg-[rgba(76,167,255,0.18)] text-[var(--blue)]'}"
              >
                {line.who === 'Caller' ? 'C' : 'SL'}
              </span>
              <div class="min-w-0">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">{line.who}</p>
                <p class="mt-1 leading-relaxed {idx === 0 ? 'text-lg sm:text-xl' : 'text-[0.95rem] sm:text-base'}">
                  “{line.text}”
                </p>
              </div>
            </div>
          {/each}
        </div>

        <ul class="mt-10 flex flex-wrap gap-x-5 gap-y-2 border-t border-white/[0.07] pt-5 text-sm text-[var(--text-muted)]">
          <li>Lets the caller interrupt</li>
          <li>Confirms addresses and times</li>
          <li>Transfers when needed</li>
          <li>Never books an unavailable slot</li>
        </ul>
      </div>

      <aside class="bg-black/20 p-5 sm:p-7" aria-live="polite">
        <p class="font-mono text-[0.65rem] uppercase tracking-[0.14em] text-[var(--text-muted)]">Call intelligence</p>
        {#if showFields}
          <dl class="mt-5 space-y-0">
            {#each current.fields as field}
              <div
                class="anim-line flex items-baseline justify-between gap-3 border-b border-white/[0.06] py-3.5 last:border-0"
              >
                <dt class="text-sm text-[var(--text-muted)]">{field.label}</dt>
                <dd
                  class="text-right text-sm font-medium {field.tone === 'good'
                    ? 'text-[var(--green)]'
                    : field.tone === 'warm'
                      ? 'text-[var(--warm)]'
                      : ''}"
                >
                  {field.value}
                </dd>
              </div>
            {/each}
          </dl>
        {:else}
          <p class="mt-8 text-sm text-[var(--text-muted)]">
            Listening… structured fields appear as details are confirmed.
          </p>
        {/if}
      </aside>
    </div>
  </div>
</div>

<style>
  @media (prefers-reduced-motion: no-preference) {
    .anim-line {
      animation: rise-in 0.4s var(--ease) both;
    }
  }
</style>
