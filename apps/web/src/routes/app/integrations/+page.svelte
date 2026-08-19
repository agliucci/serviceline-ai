<h1 class="text-2xl font-bold">Integrations</h1>
<div class="mt-6 grid gap-4 md:grid-cols-2">
  {#each ['Cal.com (booking authority)', 'Jobber (CRM sync)', 'Twilio SMS', 'Resend email'] as name}
    <article class="rounded border bg-white p-4">
      <h2 class="font-semibold">{name}</h2>
      <p class="text-sm text-slate-600">Disconnected</p>
      <button class="mt-3 rounded border px-3 py-1" type="button">Connect</button>
    </article>
  {/each}
</div>
