<script lang="ts">
  import { branding } from '$lib/branding';
  import { observeReveal } from '$lib/marketing/reveal';
</script>

<svelte:head><title>Security · {branding.productName}</title></svelte:head>

<section class="pb-16 pt-14 md:pt-20">
  <div class="mkt-container">
    <p class="mkt-eyebrow">Security</p>
    <h1 class="mkt-h1 mt-4 max-w-4xl">Precise controls. No borrowed certifications.</h1>
    <p class="mkt-lead mt-6">
      This page describes how {branding.productName} protects tenant data and call workflows. It is not a SOC 2, PCI,
      TCPA, or HIPAA certification claim.
    </p>
  </div>
</section>

<section class="border-y border-[var(--border)] py-16 md:py-24">
  <div class="mkt-container grid gap-10 md:grid-cols-2 reveal-on-scroll" use:observeReveal>
    {#each [
      ['Tenant isolation', 'Organization data is separated by authenticated membership. Guessing identifiers does not grant access.'],
      ['Authentication', 'Sessions are established through Supabase Auth with secure server-side session handling in the web app.'],
      ['Role-based access', 'Owner, admin, dispatcher, and viewer permissions are enforced in the API—not only in the UI.'],
      ['Data encryption', 'Provider credentials are encrypted at rest with a versioned application key outside the database.'],
      ['Provider security', 'Webhook signatures are verified. Tokens are never exposed to the browser.'],
      ['Recordings & transcripts', 'Recording storage is off by default. Transcript retention is configurable. Fresh authorized URLs are used for playback.'],
      ['Retention & deletion', 'Export and deletion workflows are available for authorized roles, with audit events recorded.'],
      ['Responsible AI behavior', 'The assistant discloses that it is automated, follows company rules, and escalates when a human is required.']
    ] as [title, body]}
      <div>
        <h2 class="text-xl font-semibold tracking-tight">{title}</h2>
        <p class="mt-3 text-[var(--text-muted)]">{body}</p>
      </div>
    {/each}
  </div>
</section>

<section class="py-16 md:py-24">
  <div class="mkt-container">
    <p class="text-sm text-[var(--text-muted)]">
      Implementation notes for engineers (row-level security, encryption key rotation, webhook idempotency) live in
      product documentation—not in the marketing hero.
    </p>
    <a href="/signup" class="btn btn-primary mt-8">Book a demo</a>
  </div>
</section>
