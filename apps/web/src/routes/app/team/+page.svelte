<script lang="ts">
  import { titleCase } from '$lib/format';
  let { data } = $props();
</script>

<svelte:head><title>Team · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Team</h1>
<p class="mt-2 text-sm text-slate-600">
  People who can view calls and manage your ServiceLine account. The last owner cannot be removed.
</p>

{#if data.loadError}
  <p class="mt-4 rounded border border-red-300 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <p class="font-medium text-slate-800">No team members found</p>
  </div>
{:else if data.items.length > 0}
  <div class="mt-6 overflow-x-auto rounded-xl border border-[var(--line)] bg-white shadow-sm">
    <table class="min-w-full text-left text-sm">
      <thead class="border-b border-[var(--line)] bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
        <tr>
          <th class="px-4 py-3 font-medium">Member</th>
          <th class="px-4 py-3 font-medium">Role</th>
          <th class="px-4 py-3 font-medium">Status</th>
        </tr>
      </thead>
      <tbody>
        {#each data.items as member}
          <tr class="border-b border-[var(--line)] last:border-0">
            <td class="px-4 py-3 font-mono text-xs text-slate-700">
              {member.user_id}
              {#if member.is_you}
                <span class="ml-2 rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-sans font-semibold uppercase text-teal-800"
                  >You</span
                >
              {/if}
            </td>
            <td class="px-4 py-3">{titleCase(member.role)}</td>
            <td class="px-4 py-3">{titleCase(member.status)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}

<p class="mt-4 text-sm text-slate-600">
  Need to add a dispatcher or viewer? Contact support or finish team invites from onboarding — we
  will add an invite form here shortly.
</p>
