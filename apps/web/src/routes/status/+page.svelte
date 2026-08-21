<script lang="ts">
  import { branding } from '$lib/branding';
</script>
<svelte:head><title>Status · {branding.productName}</title></svelte:head>
<section class="mkt-container max-w-3xl py-16 md:py-24">
  <h1 class="mkt-h2">Status</h1>
  <p class="mt-4 text-[var(--text-muted)]">
    Operational status for {branding.productName}.
    {#if branding.supportEmail}
      For support, email
      <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="mailto:{branding.supportEmail}"
        >{branding.supportEmail}</a
      >.
    {:else}
      Questions about availability? <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/signup"
        >Get started</a
      >.
    {/if}
  </p>
</section>
