<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<svelte:head><title>Pricing · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Pricing</h1>
<p class="mt-4 text-slate-700">
  Plans are configured in Stripe (environment price IDs). This page does not invent dollar amounts.
</p>
<div class="mt-6 rounded border border-slate-200 bg-white p-6">
  <h2 class="font-semibold">Monthly base + voice usage</h2>
  <p class="mt-2 text-slate-700">
    Included billable seconds, then overage via Stripe Billing Meters. Checkout and the Customer Portal
    are the source of payment state.
  </p>
</div>
