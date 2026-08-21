<script lang="ts">
  import { branding } from '$lib/branding';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
</script>

<svelte:head>
  <title>Pricing · {branding.productName}</title>
  <meta
    name="description"
    content="First month free. Base $149.99/mo or Pro $299.99/mo for busier HVAC teams."
  />
</svelte:head>

<section class="pb-16 pt-14 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">Pricing</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">First month free. Then pick the plan that fits your shop.</h1>
    <p class="mkt-lead mt-6">
      Both plans include a full free month, then continue monthly plus usage for billable voice seconds.
      Cancel anytime.
    </p>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container grid gap-12 lg:grid-cols-2 lg:gap-16 lg:items-stretch">
    <div class="flex h-full flex-col">
      <p class="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--blue)]">Base</p>
      <p class="mt-4 font-serif text-5xl font-semibold tracking-tight text-[var(--text)] md:text-6xl">
        $149.99<span class="text-2xl font-sans font-medium text-[var(--text-muted)]">/mo</span>
      </p>
      <p class="mt-3 text-lg text-[var(--green)]">First month free · card on file</p>
      <p class="mt-4 text-[var(--text-muted)]">For shops that need a reliable AI receptionist on one busy line.</p>
      <ul class="mt-8 space-y-3 text-[var(--text-muted)]">
        <li>24/7 AI receptionist</li>
        <li>Real appointment booking</li>
        <li>Jobber sync</li>
        <li>Dashboard, transcripts, and team access</li>
        <li>Human transfer when callers need a person</li>
        <li>Voice usage billed from finalized call seconds</li>
      </ul>
      <div class="mt-auto pt-10">
        <a href="/signup" class="btn btn-primary">Get started on Base</a>
      </div>
    </div>

    <div class="flex h-full flex-col">
      <p class="text-sm font-semibold uppercase tracking-[0.14em] text-[var(--blue)]">Pro</p>
      <p class="mt-4 font-serif text-5xl font-semibold tracking-tight text-[var(--text)] md:text-6xl">
        $299.99<span class="text-2xl font-sans font-medium text-[var(--text-muted)]">/mo</span>
      </p>
      <p class="mt-3 text-lg text-[var(--green)]">First month free · card on file</p>
      <p class="mt-4 text-[var(--text-muted)]">For busier teams that need more volume and routing power.</p>
      <ul class="mt-8 space-y-3 text-[var(--text-muted)]">
        <li>Everything in Base</li>
        <li>More included call volume</li>
        <li>Multiple simultaneous calls</li>
        <li>Advanced booking and routing</li>
        <li>Priority support</li>
      </ul>
      <div class="mt-auto pt-10">
        <a href="/signup" class="btn btn-primary">Get started on Pro</a>
      </div>
    </div>
  </div>
  <p class="mkt-container mt-12 text-sm text-[var(--text-muted)]">
    Checkout is handled by Stripe. After the free trial, billing continues at your plan’s monthly rate unless you cancel.
  </p>
</section>

<FinalCta />
