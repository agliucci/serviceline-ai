<script lang="ts">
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

  let active = $state(0);
  let paused = $state(false);

  $effect(() => {
    if (typeof window === 'undefined') return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const id = window.setInterval(() => {
      if (paused) return;
      active = (active + 1) % intents.length;
    }, 2800);
    return () => window.clearInterval(id);
  });

  function select(i: number) {
    paused = true;
    active = i;
  }
</script>

<div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-5" role="group" aria-label="HVAC call types">
  {#each intents as intent, i}
    <button
      type="button"
      class="rounded-xl border px-3 py-3 text-left text-sm transition hover:border-white/25"
      style={i === active
        ? 'border-color: rgba(76,167,255,0.45); background: rgba(76,167,255,0.1); color: var(--text);'
        : 'border-color: var(--border); color: var(--text-muted);'}
      aria-pressed={i === active}
      onclick={() => select(i)}
    >
      {intent}
    </button>
  {/each}
</div>
<p class="mt-4 text-sm text-[var(--text-muted)]" aria-live="polite">
  Currently highlighted: <span class="text-[var(--text)]">{intents[active]}</span>
</p>
