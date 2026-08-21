<script lang="ts">
  import { branding } from '$lib/branding';

  const updated = 'August 21, 2026';
</script>

<svelte:head>
  <title>Privacy Policy · {branding.productName}</title>
  <meta
    name="description"
    content="Privacy Policy for {branding.productName}. Template for counsel review — not legal advice."
  />
</svelte:head>

<section class="pb-12 pt-14 md:pt-20">
  <div class="mkt-container max-w-3xl">
    <p class="mkt-eyebrow">Legal</p>
    <h1 class="mkt-h1 mt-4">Privacy Policy</h1>
    <p class="mt-4 text-sm text-[var(--text-muted)]">Last updated: {updated}</p>
    <p class="mt-6 rounded-lg border border-[var(--border)] bg-[var(--surface-elevated,transparent)] p-4 text-sm text-[var(--text-muted)]">
      This page is a product template for counsel review. It describes intended practices for {branding.productName}.
      It is not legal advice and does not claim GDPR, CCPA, HIPAA, or other certification. Have an attorney review
      before public launch.
    </p>
  </div>
</section>

<section class="border-t border-[var(--border)] pb-20 pt-10">
  <div class="mkt-container max-w-3xl space-y-10 text-[var(--text-muted)] leading-relaxed">
    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">1. Who we are</h2>
      <p class="mt-3">
        {branding.legalEntity} (“we,” “us,” or “our”) operates {branding.productName}, an AI receptionist platform for
        HVAC service companies. This Policy explains how we collect, use, share, and retain information when you visit
        our sites, create an account, or use the Service.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">2. Information we collect</h2>
      <p class="mt-3"><span class="font-medium text-[var(--text)]">Account and organization data.</span> Name, email,
        organization name, role, billing status, and settings you configure (hours, service area, scripts, transfers).</p>
      <p class="mt-3"><span class="font-medium text-[var(--text)]">Call and messaging data.</span> Call metadata,
        transcripts (when enabled), summaries, booking outcomes, SMS/email notification content related to calls, and
        — only when you enable recording — audio handled through our voice provider with short-lived authorized playback
        links.</p>
      <p class="mt-3"><span class="font-medium text-[var(--text)]">Customer / caller data you process.</span> Names,
        phone numbers, addresses, service requests, and similar details captured during calls or synced from connected
        tools (for example Jobber or Cal.com). You determine what is collected based on your configuration.</p>
      <p class="mt-3"><span class="font-medium text-[var(--text)]">Billing data.</span> Subscription and payment status
        via Stripe. We do not store full card numbers on our servers.</p>
      <p class="mt-3"><span class="font-medium text-[var(--text)]">Technical data.</span> Logs, device/browser
        information, IP address, and security/audit events needed to operate and protect the Service.</p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">3. How we use information</h2>
      <ul class="mt-3 list-disc space-y-2 pl-5">
        <li>Provide, maintain, and improve the Service (answering, booking, sync, dashboard, support)</li>
        <li>Authenticate users and enforce role-based access within your organization</li>
        <li>Process subscriptions, trials, invoices, and usage metering</li>
        <li>Send transactional notices (invites, booking confirmations, operational alerts)</li>
        <li>Detect abuse, debug incidents, and secure accounts</li>
        <li>Comply with law and enforce our Terms</li>
      </ul>
      <p class="mt-3">
        We do not sell personal information. We do not use your call content to train public foundation models for
        unrelated third parties.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">4. How we share information</h2>
      <p class="mt-3">We share information with:</p>
      <ul class="mt-3 list-disc space-y-2 pl-5">
        <li><span class="font-medium text-[var(--text)]">Your team</span> — members you invite, per their roles</li>
        <li>
          <span class="font-medium text-[var(--text)]">Service providers</span> — including Supabase (auth/database),
          Retell (voice), Cal.com (scheduling), Jobber (CRM sync when connected), Stripe (payments), Twilio (SMS),
          Resend (email), and hosting infrastructure
        </li>
        <li>
          <span class="font-medium text-[var(--text)]">Legal / safety</span> — when required by law or to protect
          rights, safety, and security
        </li>
      </ul>
      <p class="mt-3">
        If you connect third-party accounts, data flows according to those connections and the providers’ policies.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">5. Recordings, transcripts, and retention</h2>
      <p class="mt-3">
        Recording storage defaults off; transcript storage defaults on and is configurable. Retention defaults are
        typically about 90 days unless you configure otherwise. Authorized roles can request export or deletion.
        Canceled accounts may retain limited export access for a grace period, then data may be removed.
      </p>
      <p class="mt-3">
        You are responsible for disclosing recording/AI use to callers as required in your jurisdictions. See also our
        <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/security">Security</a> page.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">6. Cookies and similar technologies</h2>
      <p class="mt-3">
        We use cookies and similar technologies for authentication, session security, and essential product function.
        Analytics or marketing cookies, if added later, will be described here.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">7. Your choices and rights</h2>
      <p class="mt-3">
        Organization owners and admins can update settings, manage members, and use export/deletion workflows where
        available. Depending on your location, you or your end customers may have rights to access, correct, delete, or
        restrict certain personal data. Submit requests through your account admin or
        {#if branding.supportEmail}
          <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="mailto:{branding.supportEmail}"
            >{branding.supportEmail}</a
          >
        {:else}
          your support channel
        {/if}. We may need to verify the request and, for caller data, redirect it to the HVAC company that collected
        it as the business operator.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">8. Children</h2>
      <p class="mt-3">
        The Service is for business use and is not directed to children under 16. We do not knowingly collect personal
        information from children.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">9. Security</h2>
      <p class="mt-3">
        We use technical and organizational measures appropriate to a multi-tenant SaaS product (authentication,
        role checks, encrypted credentials, webhook verification). No method of transmission or storage is 100%
        secure. Details are summarized on
        <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/security">Security</a>.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">10. International transfers</h2>
      <p class="mt-3">
        We and our providers may process data in the United States and other countries. If you need specific transfer
        mechanisms for your jurisdiction, discuss them with counsel before launch.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">11. Changes</h2>
      <p class="mt-3">
        We may update this Policy and will post the revised version with an updated date. Material changes may also be
        communicated in-product or by email when appropriate.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">12. Contact</h2>
      <p class="mt-3">
        Privacy questions:
        {#if branding.supportEmail}
          <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="mailto:{branding.supportEmail}"
            >{branding.supportEmail}</a
          >
        {:else}
          contact us through the product or your onboarding channel
        {/if}.
        Also see
        <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/terms">Terms of Service</a>.
      </p>
    </div>
  </div>
</section>
