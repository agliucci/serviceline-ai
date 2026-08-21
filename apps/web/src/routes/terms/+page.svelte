<script lang="ts">
  import { branding } from '$lib/branding';
</script>
<svelte:head><title>Terms · {branding.productName}</title></svelte:head>
<section class="mkt-container max-w-3xl py-16 md:py-24">
  <h1 class="mkt-h2">Terms of service</h1>
  <p class="mt-6 text-[var(--text-muted)] leading-relaxed">
    These terms will be published before public launch. Until then, use of {branding.productName} is governed by the
    agreement provided during your demo or pilot.
  </p>
  <p class="mt-4 text-[var(--text-muted)]">
    <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/signup">Book a demo</a> to discuss commercial
    terms with our team.
  </p>
</section>
