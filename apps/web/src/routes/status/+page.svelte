<script lang="ts">
  import { branding } from '$lib/branding';
</script>
<svelte:head><title>Status · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Status and contact</h1>
<p class="mt-4">Support: <a class="underline" href="mailto:{branding.supportEmail}">{branding.supportEmail}</a></p>
<p class="mt-2 text-slate-700">Operational status is reported by the API <code>/health/ready</code> endpoint.</p>
