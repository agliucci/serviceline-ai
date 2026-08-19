<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<svelte:head><title>Sign in · {branding.productName}</title></svelte:head>
<h1 class="text-3xl font-bold">Sign in</h1>
<form class="mt-6 max-w-md space-y-4" method="post" action="/signin?/login">
  <label class="block">
    <span class="text-sm font-medium">Email</span>
    <input class="mt-1 w-full rounded border border-slate-300 p-2" type="email" name="email" required autocomplete="username" />
  </label>
  <label class="block">
    <span class="text-sm font-medium">Password</span>
    <input class="mt-1 w-full rounded border border-slate-300 p-2" type="password" name="password" required autocomplete="current-password" />
  </label>
  <button class="rounded bg-teal-800 px-4 py-2 text-white" type="submit">Sign in</button>
  <p><a class="underline" href="/forgot-password">Forgot password</a></p>
</form>
