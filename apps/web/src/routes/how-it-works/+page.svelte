<script lang="ts">
  import { branding } from '$lib/branding';
  import WorkflowTimeline from '$lib/marketing/WorkflowTimeline.svelte';
  import HeroCallDemo from '$lib/marketing/HeroCallDemo.svelte';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
  import { observeReveal } from '$lib/marketing/reveal';
</script>

<svelte:head><title>How It Works · {branding.productName}</title></svelte:head>

<section class="pb-16 pt-14 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">How it works</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">From the first ring to a clear next step for your team.</h1>
    <p class="mkt-lead mt-6">
      Customer calls → ServiceLine answers → information collected → business rules checked → appointment or transfer →
      team receives the result.
    </p>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container grid items-start gap-12 lg:grid-cols-2">
    <div class="reveal-on-scroll" use:observeReveal>
      <WorkflowTimeline />
    </div>
    <div class="reveal-on-scroll" use:observeReveal>
      <HeroCallDemo />
    </div>
  </div>
</section>

<section class="py-16 md:py-24">
  <div class="mkt-container reveal-on-scroll" use:observeReveal>
    <h2 class="mkt-h2 max-w-3xl">What your team sees after the call</h2>
    <ul class="mt-8 grid gap-4 md:grid-cols-3">
      {#each [
        ['Structured summary', 'Issue, urgency, location, and what was agreed.'],
        ['Customer details', 'Contact info captured once and ready for follow-up.'],
        ['Next action', 'Booked visit, transfer outcome, or callback request—never a black hole.']
      ] as [title, body]}
        <li class="surface p-5">
          <h3 class="font-semibold">{title}</h3>
          <p class="mt-2 text-sm text-[var(--text-muted)]">{body}</p>
        </li>
      {/each}
    </ul>
  </div>
</section>

<FinalCta />
