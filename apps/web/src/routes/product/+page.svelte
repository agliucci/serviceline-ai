<script lang="ts">
  import { branding } from '$lib/branding';
  import { observeReveal } from '$lib/marketing/reveal';
  import CallScenarios from '$lib/marketing/CallScenarios.svelte';
  import IntegrationMarks from '$lib/marketing/IntegrationMarks.svelte';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
</script>

<svelte:head><title>Product · {branding.productName}</title></svelte:head>

<section class="pb-16 pt-14 md:pb-24 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">Product</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">Everything your front office does on the phone—answered, structured, and ready for the team.</h1>
    <p class="mkt-lead mt-6">
      Call answering, qualification, scheduling, transfers, summaries, and follow-up in one operating loop built for HVAC.
    </p>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container grid gap-10 md:grid-cols-2 reveal-on-scroll" use:observeReveal>
    {#each [
      ['Call answering', 'Every inbound ring gets a clear, professional response—day, night, and weekends.'],
      ['Qualification', 'Name, phone, address, ZIP, issue, and urgency collected without making the caller repeat themselves later.'],
      ['Scheduling', 'Real availability is checked before anything is promised as booked.'],
      ['Transfers', 'Customers can reach a person. Failed transfers become visible callback work.'],
      ['Call summaries', 'Your team sees what was said, what was decided, and what happens next.'],
      ['Configuration', 'Services, hours, areas, fees language, and routing rules stay under your control.']
    ] as [title, body]}
      <div>
        <h2 class="text-xl font-semibold tracking-tight">{title}</h2>
        <p class="mt-3 text-[var(--text-muted)]">{body}</p>
      </div>
    {/each}
  </div>
</section>

<section class="py-16 md:py-24">
  <div class="mkt-container">
    <h2 class="mkt-h2">See the conversation patterns</h2>
    <div class="mt-8"><CallScenarios /></div>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container reveal-on-scroll" use:observeReveal>
    <h2 class="mkt-h2">Integrations that follow the work</h2>
    <p class="mkt-lead mt-5">Connect scheduling and CRM tools without making vendor names the product story.</p>
    <div class="mt-8"><IntegrationMarks /></div>
  </div>
</section>

<FinalCta />
