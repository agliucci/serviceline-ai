<script lang="ts">
  import { branding } from '$lib/branding';
</script>

<footer class="border-t border-[var(--border)] bg-[var(--bg-deep)] py-14 text-sm text-[var(--text-muted)]">
  <div class="mkt-container-wide grid gap-10 md:grid-cols-[1.4fr_1fr_1fr]">
    <div>
      <p class="flex items-center gap-2 text-base font-semibold text-[var(--text)]">
        <img src="/brand-mark.png" alt="" width="24" height="24" class="h-6 w-6 rounded-md" />
        {branding.productName}
      </p>
      <p class="mt-3 max-w-sm leading-relaxed">
        Your technicians stay focused. Your customers get answered. Your calendar keeps filling.
      </p>
    </div>
    <div class="grid gap-2">
      <p class="font-medium text-[var(--text)]">Product</p>
      <a class="hover:text-[var(--text)]" href="/product">Product</a>
      <a class="hover:text-[var(--text)]" href="/how-it-works">How It Works</a>
      <a class="hover:text-[var(--text)]" href="/pricing">Pricing</a>
    </div>
    <div class="grid gap-2">
      <p class="font-medium text-[var(--text)]">Company</p>
      <a class="hover:text-[var(--text)]" href="/security">Security</a>
      <a class="hover:text-[var(--text)]" href="/status">Status</a>
      <a class="hover:text-[var(--text)]" href="/terms">Terms</a>
      <a class="hover:text-[var(--text)]" href="/privacy">Privacy</a>
      {#if branding.bookingUrl}
        <a
          class="hover:text-[var(--text)]"
          href={branding.bookingUrl}
          target="_blank"
          rel="noopener noreferrer">Book a walkthrough</a
        >
      {/if}
      {#if branding.supportEmail}
        <a class="hover:text-[var(--text)]" href="mailto:{branding.supportEmail}">Email us</a>
      {/if}
      <a class="hover:text-[var(--text)]" href="/signup">Get started</a>
    </div>
  </div>
  <div class="mkt-container-wide mt-10 border-t border-[var(--border)] pt-6 text-xs">
    © {new Date().getFullYear()} {branding.legalEntity}
  </div>
</footer>
