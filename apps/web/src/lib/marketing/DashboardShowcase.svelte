<script lang="ts">
  import { onMount } from 'svelte';
  import StatusBadge from './StatusBadge.svelte';
  import { observeReveal } from './reveal';

  type CallRow = {
    id: string;
    caller: string;
    intent: string;
    time: string;
    outcome: 'Booked' | 'Transferred' | 'Follow-up';
    appointment: string;
    sync: string;
  };

  const calls: CallRow[] = [
    {
      id: '1',
      caller: 'M. Alvarez',
      intent: 'No heat',
      time: 'Today · 7:42 AM',
      outcome: 'Booked',
      appointment: 'Tomorrow 8–10 AM',
      sync: 'Jobber OK'
    },
    {
      id: '2',
      caller: 'J. Patel',
      intent: 'Maintenance',
      time: 'Today · 6:18 AM',
      outcome: 'Booked',
      appointment: 'Thu 9–11 AM',
      sync: 'Cal.com OK'
    },
    {
      id: '3',
      caller: 'R. Nguyen',
      intent: 'Estimate',
      time: 'Yesterday · 9:05 PM',
      outcome: 'Transferred',
      appointment: '—',
      sync: 'Callback'
    },
    {
      id: '4',
      caller: 'K. Brooks',
      intent: 'No cooling',
      time: 'Yesterday · 4:22 PM',
      outcome: 'Booked',
      appointment: 'Today 1–3 PM',
      sync: 'Jobber OK'
    }
  ];

  let selected = $state('1');
  let cursorOn = $state(false);
  let reduced = $state(false);

  const active = $derived(calls.find((c) => c.id === selected) ?? calls[0]);

  onMount(() => {
    reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {
      cursorOn = true;
      return;
    }
    const t1 = window.setTimeout(() => (cursorOn = true), 900);
    const t2 = window.setTimeout(() => (selected = '1'), 1200);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    };
  });

  function outcomeTone(o: CallRow['outcome']) {
    if (o === 'Booked') return 'good' as const;
    if (o === 'Transferred') return 'warn' as const;
    return 'live' as const;
  }
</script>

<div class="reveal-on-scroll" use:observeReveal>
  <div class="relative">
    <div
      class="pointer-events-none absolute -inset-6 rounded-[1.5rem] bg-[radial-gradient(ellipse_at_50%_0%,rgba(76,167,255,0.18),transparent_55%)]"
      aria-hidden="true"
    ></div>

    <div
      class="relative overflow-hidden rounded-[1.1rem] border border-white/[0.1] bg-[linear-gradient(180deg,#0d1823,#071019)] shadow-[0_50px_140px_rgba(0,0,0,0.55)]"
    >
      <!-- Title bar -->
      <div class="flex items-center gap-2 border-b border-white/[0.07] px-4 py-3">
        <span class="h-2.5 w-2.5 rounded-full bg-white/15"></span>
        <span class="h-2.5 w-2.5 rounded-full bg-white/15"></span>
        <span class="h-2.5 w-2.5 rounded-full bg-white/15"></span>
        <span class="ml-3 font-mono text-[0.7rem] text-[var(--text-muted)]">app.serviceline.ai / overview</span>
      </div>

      <div class="grid lg:grid-cols-[12rem_1fr_22rem]">
        <!-- Sidebar -->
        <nav class="hidden border-r border-white/[0.07] bg-black/25 p-4 lg:block" aria-label="App navigation preview">
          <p class="px-2 text-[0.7rem] font-semibold tracking-wide text-[var(--text-muted)]">Pioneer HVAC</p>
          <ul class="mt-4 space-y-1 text-sm">
            {#each [
              ['Overview', true],
              ['Calls', false],
              ['Leads', false],
              ['Appointments', false],
              ['Agent', false],
              ['Integrations', false]
            ] as [item, on]}
              <li>
                <span
                  class="block rounded-md px-2 py-1.5"
                  style={on
                    ? 'background: rgba(76,167,255,0.12); color: var(--blue);'
                    : 'color: var(--text-muted);'}
                >
                  {item}
                </span>
              </li>
            {/each}
          </ul>
        </nav>

        <!-- Main -->
        <div class="min-w-0 p-4 sm:p-5">
          <div class="grid grid-cols-2 gap-3 xl:grid-cols-4">
            {#each [
              ['Calls today', '18'],
              ['New leads', '7'],
              ['Appointments booked', '5'],
              ['Needs follow-up', '2']
            ] as [label, value]}
              <div class="border-b border-white/[0.06] pb-3">
                <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">{label}</p>
                <p class="mt-1.5 text-2xl font-semibold tracking-tight sm:text-3xl">{value}</p>
              </div>
            {/each}
          </div>

          <div class="mt-6 overflow-x-auto">
            <table class="w-full min-w-[36rem] border-collapse text-left text-sm">
              <thead>
                <tr class="border-b border-white/[0.08] font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">
                  <th class="pb-3 pr-3 font-medium">Caller</th>
                  <th class="pb-3 pr-3 font-medium">Intent</th>
                  <th class="pb-3 pr-3 font-medium">Time</th>
                  <th class="pb-3 pr-3 font-medium">Outcome</th>
                  <th class="pb-3 font-medium">Appointment</th>
                </tr>
              </thead>
              <tbody>
                {#each calls as call}
                  <tr
                    class="border-b border-white/[0.05] transition"
                    style={selected === call.id ? 'background: rgba(76,167,255,0.08);' : ''}
                  >
                    <td class="py-3.5 pr-3">
                      <button
                        type="button"
                        class="relative text-left font-medium hover:text-[var(--blue)]"
                        onclick={() => (selected = call.id)}
                      >
                        {call.caller}
                        {#if cursorOn && selected === call.id}
                          <span
                            class="pointer-events-none absolute -right-5 top-1/2 hidden h-3.5 w-3.5 -translate-y-1/2 rounded-full border border-white/40 bg-white/80 shadow lg:block"
                            aria-hidden="true"
                          ></span>
                        {/if}
                      </button>
                    </td>
                    <td class="py-3.5 pr-3 text-[var(--text-muted)]">{call.intent}</td>
                    <td class="py-3.5 pr-3 text-[var(--text-muted)]">{call.time}</td>
                    <td class="py-3.5 pr-3"><StatusBadge label={call.outcome} tone={outcomeTone(call.outcome)} /></td>
                    <td class="py-3.5 text-[var(--text-muted)]">{call.appointment}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        </div>

        <!-- Detail -->
        <aside class="border-t border-white/[0.07] bg-black/30 p-5 lg:border-l lg:border-t-0" aria-live="polite">
          <p class="font-mono text-[0.65rem] uppercase tracking-[0.14em] text-[var(--blue)]">Call detail</p>
          <h3 class="mt-2 text-lg font-semibold tracking-tight">{active.intent} — {active.caller}</h3>
          <p class="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">
            {#if active.outcome === 'Booked'}
              Residential call. Service area verified. Appointment confirmed. Dispatcher notified with full summary.
            {:else if active.outcome === 'Transferred'}
              Caller requested a person. Warm transfer attempted; callback request captured when the line was busy.
            {:else}
              Follow-up required before booking can complete.
            {/if}
          </p>

          <div class="mt-5 space-y-3 text-sm">
            <div class="flex justify-between gap-3 border-b border-white/[0.06] pb-2.5">
              <span class="text-[var(--text-muted)]">Time</span>
              <span>{active.time}</span>
            </div>
            <div class="flex justify-between gap-3 border-b border-white/[0.06] pb-2.5">
              <span class="text-[var(--text-muted)]">Appointment</span>
              <span>{active.appointment}</span>
            </div>
            <div class="flex justify-between gap-3 border-b border-white/[0.06] pb-2.5">
              <span class="text-[var(--text-muted)]">Sync</span>
              <span>{active.sync}</span>
            </div>
            <div class="flex justify-between gap-3">
              <span class="text-[var(--text-muted)]">Outcome</span>
              <StatusBadge label={active.outcome} tone={outcomeTone(active.outcome)} />
            </div>
          </div>

          {#if active.id === '1'}
            <div class="mt-6 border-t border-white/[0.06] pt-5">
              <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">Transcript</p>
              <p class="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">
                “Our heat stopped working sometime last night.” → ZIP 01109 verified → tomorrow 8–10 AM held and
                confirmed.
              </p>
            </div>
          {/if}
        </aside>
      </div>
    </div>
  </div>
</div>
