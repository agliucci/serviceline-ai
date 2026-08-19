<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<svelte:head><title>Security · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Security and privacy overview</h1>
<p class="mt-4 max-w-2xl text-slate-700">
  Tenant isolation uses verified sessions, role checks, and PostgreSQL row-level security. Provider
  tokens are encrypted. Recording URLs are not stored. This page describes technical controls — it is
  not a SOC 2, PCI, TCPA, or HIPAA certification.
</p>
