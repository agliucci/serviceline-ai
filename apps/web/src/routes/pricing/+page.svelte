<script lang="ts">
  import { branding } from '$lib/branding';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
</script>

<svelte:head>
  <title>Pricing · {branding.productName}</title>
  <meta
    name="description"
    content="First month free, then $149.99/mo. AI receptionist for HVAC with booking, Jobber sync, and human handoff."
  />
</svelte:head>

<section class="pb-16 pt-14 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">Pricing</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">First month free. Then one simple plan.</h1>
    <p class="mkt-lead mt-6">
      Start with a full month on us. After that, {branding.productName} is
      <span class="font-semibold text-[var(--text)]">$149.99/month</span>
      plus usage for billable voice seconds.
    </p>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container max-w-2xl">
    <p class="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--blue)]">Base plan</p>
    <p class="mt-4 font-serif text-5xl font-semibold tracking-tight text-[var(--text)] md:text-6xl">
      $149.99<span class="text-2xl font-sans font-medium text-[var(--text-muted)]">/mo</span>
    </p>
    <p class="mt-3 text-lg text-[var(--green)]">First month free · card on file · cancel anytime</p>
    <ul class="mt-10 space-y-3 text-[var(--text-muted)]">
      <li>24/7 AI receptionist for your HVAC line</li>
      <li>Real appointment booking against your calendar</li>
      <li>Jobber sync for clients and service requests</li>
      <li>Dashboard for calls, transcripts, and team access</li>
      <li>Human transfer when a caller needs a person</li>
      <li>Voice usage billed from finalized call seconds</li>
    </ul>
    <div class="mt-10 flex flex-wrap gap-3">
      <a href="/signup" class="btn btn-primary">Get started</a>
      <a href="/product" class="btn btn-secondary">See how it works</a>
    </div>
    <p class="mt-6 text-sm text-[var(--text-muted)]">
      Checkout is handled by Stripe. After the free trial, billing continues at $149.99/month unless you cancel.
    </p>
  </div>
</section>

<FinalCta />
