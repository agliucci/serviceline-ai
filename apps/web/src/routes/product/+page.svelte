<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<svelte:head><title>Product · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Product overview</h1>
<p class="mt-4 max-w-2xl text-slate-700">
  {branding.productName} is a multi-tenant inbound phone receptionist for US HVAC companies. Staff see
  calls, leads, and appointments in a dashboard. Jobber syncs CRM objects after a booking is confirmed.
</p>
