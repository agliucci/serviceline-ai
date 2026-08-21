<script lang="ts">
  import { branding } from '$lib/branding';
  import { observeReveal } from './reveal';
  import StatusBadge from './StatusBadge.svelte';
</script>

<section
  class="relative overflow-hidden border-y border-[var(--border)] bg-[linear-gradient(160deg,#122231_0%,#0d1823_45%,#1a140c_100%)] py-20 md:py-28"
>
  <div
    class="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_70%_30%,rgba(255,191,105,0.16),transparent_45%)]"
    aria-hidden="true"
  ></div>
  <div class="mkt-container-wide relative reveal-on-scroll" use:observeReveal>
    <div class="grid items-end gap-12 lg:grid-cols-[1.2fr_0.8fr]">
      <div>
        <h2 class="mkt-h2 max-w-xl">Your next customer is about to call.</h2>
        <p class="mkt-lead mt-5">Give them an answer—even when the whole team is already on the job.</p>
        <div class="mt-8 flex flex-wrap gap-3">
          <a href="/signup" class="btn btn-warm">Get started</a>
          {#if branding.bookingUrl}
            <a
              href={branding.bookingUrl}
              class="btn btn-secondary"
              target="_blank"
              rel="noopener noreferrer">Book a walkthrough</a
            >
          {:else}
            <a href="/product" class="btn btn-secondary">Explore the product</a>
          {/if}
        </div>
      </div>
      <div class="relative border-l border-white/10 pl-6">
        <div class="flex items-center justify-between gap-3">
          <StatusBadge label="Incoming" tone="live" />
          <span class="font-mono text-[0.7rem] text-[var(--text-muted)]">ring · ring</span>
        </div>
        <p class="mt-4 text-xl font-semibold tracking-tight">Answered by ServiceLine</p>
        <p class="mt-2 text-sm text-[var(--text-muted)]">
          Caller qualified · details captured · next action ready for your team
        </p>
        <div class="mt-5 h-px overflow-hidden bg-white/10">
          <div class="h-full w-4/5 bg-[linear-gradient(90deg,var(--blue),var(--green))]"></div>
        </div>
      </div>
    </div>
  </div>
</section>
