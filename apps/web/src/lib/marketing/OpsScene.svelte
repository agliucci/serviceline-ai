<script lang="ts">
  import { onMount } from 'svelte';
  import { observeReveal } from './reveal';

  const intents = [
    'No heat',
    'No cooling',
    'Preventive maintenance',
    'Repair',
    'Replacement estimate',
    'Installation inquiry',
    'Commercial service',
    'Warranty question',
    'After-hours request',
    'Emergency escalation'
  ];

  const pipeline = [
    { label: 'HVAC call', value: 'No heat' },
    { label: 'Workflow', value: 'Qualify · verify · book' },
    { label: 'Cal.com', value: 'Slot confirmed' },
    { label: 'Jobber', value: 'Job updated' }
  ];

  let active = $state(0);
  let stage = $state(pipeline.length);
  let userLocked = $state(false);

  function selectIntent(index: number) {
    userLocked = true;
    active = index;
    stage = pipeline.length;
  }

  onMount(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const id = window.setInterval(() => {
      if (userLocked) return;
      active = (active + 1) % intents.length;
    }, 3200);
    return () => window.clearInterval(id);
  });
</script>

<div class="reveal-on-scroll" use:observeReveal>
  <div class="grid items-start gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:gap-14">
    <div>
      <p class="mb-3 text-sm text-[var(--text-muted)]">Select a call type</p>
      <div class="flex flex-wrap gap-2" role="group" aria-label="HVAC call types">
        {#each intents as intent, index}
          <button
            type="button"
            class="rounded-full border px-3 py-1.5 text-sm transition hover:border-white/25 hover:text-[var(--text)]"
            style={index === active
              ? 'border-color: rgba(76,167,255,0.55); background: rgba(76,167,255,0.14); color: var(--text);'
              : 'border-color: var(--border); color: var(--text-muted);'}
            aria-pressed={index === active}
            onclick={() => selectIntent(index)}
          >
            {intent}
          </button>
        {/each}
      </div>
      <p class="mt-5 text-sm text-[var(--text-muted)]" aria-live="polite">
        Showing workflow for <span class="text-[var(--text)]">{intents[active]}</span>
      </p>
    </div>

    <div class="relative">
      <div
        class="pointer-events-none absolute -inset-4 bg-[radial-gradient(ellipse_at_30%_40%,rgba(87,217,154,0.12),transparent_55%)]"
        aria-hidden="true"
      ></div>
      <ol class="relative space-y-0 border-l border-white/[0.08] pl-6">
        {#each pipeline as step, index}
          <li class="relative py-4 first:pt-0 last:pb-0">
            <span
              class="absolute -left-[1.55rem] top-5 h-2.5 w-2.5 rounded-full border transition"
              style={stage > index
                ? 'border-color: var(--green); background: var(--green); box-shadow: 0 0 0 4px rgba(87,217,154,0.15);'
                : 'border-color: var(--border); background: var(--bg-deep);'}
            ></span>
            <p class="font-mono text-[0.65rem] uppercase tracking-wider text-[var(--text-muted)]">{step.label}</p>
            <p class="mt-1 text-lg font-medium tracking-tight text-[var(--text)]">
              {index === 0 ? intents[active] : step.value}
            </p>
          </li>
        {/each}
      </ol>
      <p class="mt-6 text-sm text-[var(--text-muted)]">
        Real availability before confirmation. Customer records and call outcomes stay connected — including Stripe
        metering, email, and SMS where you enable them.
      </p>
    </div>
  </div>
</div>
