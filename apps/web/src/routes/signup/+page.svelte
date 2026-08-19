<script lang="ts">
  import { branding } from '$lib/branding';
</script>
<svelte:head><title>Sign up · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Create an account</h1>
<form class="mt-6 max-w-md space-y-4" method="post">
  <label class="block"><span class="text-sm font-medium">Email</span>
    <input class="mt-1 w-full rounded border p-2" type="email" name="email" required /></label>
  <label class="block"><span class="text-sm font-medium">Password</span>
    <input class="mt-1 w-full rounded border p-2" type="password" name="password" required minlength="12" /></label>
  <button class="rounded bg-teal-800 px-4 py-2 text-white" type="submit">Sign up</button>
  <p class="text-sm text-slate-600">We will email a verification link. Email confirmation is required before activation.</p>
</form>
