<script lang="ts">
  import '../app.css';
  import { branding } from '$lib/branding';
  let { children } = $props();
</script>

<a class="sr-only focus:not-sr-only focus:absolute focus:p-2" href="#main">Skip to content</a>
<header class="border-b border-slate-200 bg-white">
  <div class="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
    <a href="/" class="font-semibold text-teal-800">{branding.productName}</a>
    <nav class="flex gap-4 text-sm" aria-label="Primary">
      <a href="/product" class="hover:underline">Product</a>
      <a href="/pricing" class="hover:underline">Pricing</a>
      <a href="/security" class="hover:underline">Security</a>
      <a href="/signin" class="hover:underline">Sign in</a>
      <a href="/signup" class="rounded bg-teal-800 px-3 py-1 text-white">Start</a>
    </nav>
  </div>
</header>
<main id="main" class="mx-auto max-w-6xl px-4 py-8">
  {@render children()}
</main>
<footer class="border-t border-slate-200 py-8 text-sm text-slate-600">
  <div class="mx-auto flex max-w-6xl flex-wrap gap-4 px-4">
    <span>{branding.legalEntity}</span>
    <a href="/terms" class="underline">Terms (template)</a>
    <a href="/privacy" class="underline">Privacy (template)</a>
    <a href="/status" class="underline">Status</a>
  </div>
</footer>
