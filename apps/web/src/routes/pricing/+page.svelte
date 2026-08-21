<script lang="ts">
  import { branding } from '$lib/branding';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
</script>

<svelte:head><title>Pricing · {branding.productName}</title></svelte:head>

<section class="pb-16 pt-14 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">Pricing</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">Plans built around your call volume and workflow.</h1>
    <p class="mkt-lead mt-6">
      Published dollar amounts come from Stripe configuration—not invented copy on this page. We’ll map a plan to how
      your shop actually runs.
    </p>
    <div class="mt-8 flex flex-wrap gap-3">
      <a href="/signup" class="btn btn-primary">Book a live demo</a>
      <a href="/product" class="btn btn-secondary">Explore the product</a>
    </div>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container max-w-3xl">
    <h2 class="mkt-h2">What you can expect</h2>
    <ul class="mt-8 space-y-4 text-[var(--text-muted)]">
      <li>A monthly base that covers the receptionist and dashboard.</li>
      <li>Voice usage measured in billable seconds from finalized call records.</li>
      <li>Checkout and billing portal handled by Stripe when your account is configured.</li>
    </ul>
  </div>
</section>

<FinalCta />
