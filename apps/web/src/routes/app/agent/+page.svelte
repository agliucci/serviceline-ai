<script lang="ts">
  import { displayPhone, titleCase } from '$lib/format';
  let { data } = $props();
  const agent = $derived(data.agent);
</script>

<svelte:head><title>Agent · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Agent</h1>
<p class="mt-2 text-sm text-slate-600">
  Your AI receptionist’s phone number and published voice agent.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if agent}
  <div class="mt-6 grid gap-4 md:grid-cols-2">
    <section class="rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <h2 class="font-semibold">Voice agent</h2>
      {#if agent.agent}
        <dl class="mt-3 space-y-2 text-sm">
          <div class="flex justify-between gap-4">
            <dt class="text-slate-500">Name</dt>
            <dd class="font-medium">{agent.agent.name}</dd>
          </div>
          <div class="flex justify-between gap-4">
            <dt class="text-slate-500">Status</dt>
            <dd class="font-medium">{titleCase(agent.agent.status)}</dd>
          </div>
          <div class="flex justify-between gap-4">
            <dt class="text-slate-500">Provider id</dt>
            <dd class="font-mono text-xs">{agent.agent.provider_agent_id || '—'}</dd>
          </div>
        </dl>
      {:else}
        <p class="mt-3 text-sm text-slate-600">No voice agent linked yet. Finish onboarding (Activate) to create one from the platform template.</p>
      {/if}
    </section>

    <section class="rounded-xl border border-[var(--line)] bg-white p-5 shadow-sm">
      <h2 class="font-semibold">Phone numbers</h2>
      {#if agent.phone_numbers?.length}
        <ul class="mt-3 space-y-2 text-sm">
          {#each agent.phone_numbers as number}
            <li class="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2">
              <span class="font-medium">{displayPhone(number.e164)}</span>
              <span class="text-xs text-slate-500">{titleCase(number.status)}</span>
            </li>
          {/each}
        </ul>
      {:else}
        <p class="mt-3 text-sm text-slate-600">No phone number assigned yet. Add one in onboarding or ask us to provision a Retell number.</p>
      {/if}
      {#if agent.time_zone}
        <p class="mt-4 text-xs text-slate-500">Business time zone: {agent.time_zone}</p>
      {/if}
    </section>
  </div>

  <p class="mt-6 text-sm text-slate-600">
    Greeting, hours, emergency scripts, and transfers are configured during onboarding and in your
    voice provider. Ask support if you need a change before in-app editing is available.
  </p>
{/if}
