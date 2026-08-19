<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<svelte:head>
  <title>{branding.productName}</title>
</svelte:head>

<section class="grid gap-6 md:grid-cols-2">
  <div>
    <h1 class="text-4xl font-bold tracking-tight">{branding.productName}</h1>
    <p class="mt-4 text-lg text-slate-700">{branding.tagline}</p>
    <p class="mt-4 text-slate-700">
      Answers every HVAC call, books only real availability, and never invents prices or coverage.
    </p>
    <div class="mt-6 flex gap-3">
      <a class="rounded bg-teal-800 px-4 py-2 text-white" href="/signup">Create an account</a>
      <a class="rounded border border-slate-300 px-4 py-2" href="/product">See how it works</a>
    </div>
  </div>
  <aside class="rounded-lg border border-slate-200 bg-white p-6" aria-label="What callers experience">
    <h2 class="font-semibold">On every inbound call</h2>
    <ul class="mt-3 list-disc pl-5 text-slate-700">
      <li>Automated-assistant disclosure</li>
      <li>Service-area check before claiming coverage</li>
      <li>Holds and books through Cal.com</li>
      <li>Emergency callers directed to 911</li>
    </ul>
  </aside>
</section>
