<script lang="ts">
  import { enhance } from '$app/forms';
  let { data, form } = $props();
</script>

<svelte:head><title>Accept invite · ServiceLine AI</title></svelte:head>

<main class="mx-auto max-w-md px-4 py-16">
  <h1 class="text-2xl font-bold tracking-tight">Join your team</h1>
  <p class="mt-2 text-sm text-slate-600">
    Signed in as {data.email || 'your account'}. Accept to join the organization.
  </p>
  {#if form?.message}
    <p class="mt-4 rounded border border-red-200 bg-red-50 p-3 text-sm text-red-900">{form.message}</p>
  {/if}
  <form method="POST" action="?/accept" class="mt-6" use:enhance>
    <button
      type="submit"
      class="rounded-lg bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900"
    >
      Accept invite
    </button>
  </form>
</main>
