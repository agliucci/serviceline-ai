<script lang="ts">
  import { enhance } from '$app/forms';
  import { titleCase } from '$lib/format';
  let { data, form } = $props();
</script>

<svelte:head><title>Team · ServiceLine AI</title></svelte:head>

<h1 class="text-2xl font-bold tracking-tight">Team</h1>
<p class="mt-1 text-sm text-slate-600">
  People who can view calls and manage your account. The last owner cannot be removed.
</p>

{#if data.loadError}
  <p class="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-900">{data.loadError}</p>
{/if}

{#if form?.message}
  <p
    class="mt-4 rounded-xl border p-3 text-sm {form.ok
      ? 'border-teal-200 bg-teal-50 text-teal-900'
      : 'border-red-200 bg-red-50 text-red-900'}"
  >
    {form.message}
  </p>
  {#if form.ok && form.invite_url}
    <p class="mt-2 break-all rounded-lg bg-slate-50 p-3 font-mono text-xs text-slate-800">
      {form.invite_url}
    </p>
  {/if}
{/if}

{#if data.organizationId}
  <form
    method="POST"
    action="?/invite"
    class="mt-6 max-w-xl space-y-3 rounded-2xl border border-[var(--line)] bg-white p-5 shadow-sm"
    use:enhance
  >
    <h2 class="font-semibold text-slate-900">Invite teammate</h2>
    <p class="text-sm text-slate-600">
      They open the invite link, create an account with the invited email, then accept. They will
      join this company — not create a new one.
    </p>
    <input type="hidden" name="organization_id" value={data.organizationId} />
    <div>
      <label class="block text-sm font-medium text-slate-700" for="email">Email</label>
      <input
        id="email"
        name="email"
        type="email"
        required
        placeholder="dispatcher@yourhvac.com"
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      />
    </div>
    <div>
      <label class="block text-sm font-medium text-slate-700" for="role">Role</label>
      <select
        id="role"
        name="role"
        class="mt-1 w-full rounded-lg border border-[var(--line)] px-3 py-2 text-sm"
      >
        <option value="dispatcher">Dispatcher</option>
        <option value="admin">Admin</option>
        <option value="viewer">Viewer</option>
        <option value="owner">Owner</option>
      </select>
    </div>
    <button
      type="submit"
      class="rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900"
    >
      Create invite
    </button>
  </form>
{/if}

{#if data.invites?.length}
  <section class="mt-8">
    <h2 class="font-semibold">Pending invites</h2>
    <ul class="mt-3 space-y-2">
      {#each data.invites as invite}
        <li
          class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--line)] bg-white px-4 py-3 text-sm"
        >
          <span>{invite.email}</span>
          <span class="text-slate-500">{titleCase(invite.role)} · expires {invite.expires_at?.slice(0, 10)}</span>
        </li>
      {/each}
    </ul>
  </section>
{/if}

{#if !data.loadError && data.items.length === 0}
  <div class="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
    <p class="font-semibold text-slate-900">No team members found</p>
  </div>
{:else if data.items.length > 0}
  <ul class="mt-8 space-y-3">
    {#each data.items as member}
      <li
        class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--line)] bg-white p-4 shadow-sm"
      >
        <div>
          <p class="font-semibold text-slate-900">
            {member.email || member.name || 'Team member'}
            {#if member.is_you}
              <span
                class="ml-2 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-semibold uppercase text-teal-800"
                >You</span
              >
            {/if}
          </p>
          <p class="mt-0.5 text-sm text-slate-500">{titleCase(member.role)}</p>
        </div>
        <span class="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
          {titleCase(member.status)}
        </span>
      </li>
    {/each}
  </ul>
{/if}
