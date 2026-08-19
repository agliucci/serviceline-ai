<script lang="ts">
  import { branding } from '$lib/branding';
</script>
<svelte:head><title>Reset password · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Reset password</h1>
<form class="mt-6 max-w-md space-y-4" method="post">
  <label class="block"><span class="text-sm font-medium">Email</span>
    <input class="mt-1 w-full rounded border p-2" type="email" name="email" required /></label>
  <button class="rounded bg-teal-800 px-4 py-2 text-white" type="submit">Send reset link</button>
</form>
