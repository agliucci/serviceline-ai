<script lang="ts">
  import { branding } from '$lib/branding';

  const updated = 'August 21, 2026';
</script>

<svelte:head>
  <title>Terms of Service · {branding.productName}</title>
  <meta
    name="description"
    content="Terms of Service for {branding.productName}. Template for counsel review — not legal advice."
  />
</svelte:head>

<section class="pb-12 pt-14 md:pt-20">
  <div class="mkt-container max-w-3xl">
    <p class="mkt-eyebrow">Legal</p>
    <h1 class="mkt-h1 mt-4">Terms of Service</h1>
    <p class="mt-4 text-sm text-[var(--text-muted)]">Last updated: {updated}</p>
    <p class="mt-6 rounded-lg border border-[var(--border)] bg-[var(--surface-elevated,transparent)] p-4 text-sm text-[var(--text-muted)]">
      This page is a product template for counsel review. It is not legal advice and does not claim TCPA, PCI, SOC 2,
      HIPAA, or other compliance certifications. Have an attorney review before relying on it for public launch.
    </p>
  </div>
</section>

<section class="border-t border-[var(--border)] pb-20 pt-10">
  <div class="mkt-container max-w-3xl space-y-10 text-[var(--text-muted)] leading-relaxed">
    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">1. Agreement</h2>
      <p class="mt-3">
        These Terms of Service (“Terms”) govern access to and use of {branding.productName} (the “Service”), operated
        by {branding.legalEntity} (“we,” “us,” or “our”). By creating an account, starting a trial, or using the
        Service, you agree to these Terms on behalf of yourself and the organization you represent.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">2. The Service</h2>
      <p class="mt-3">
        {branding.productName} is a multi-tenant software platform that helps HVAC service companies answer inbound
        calls with an AI receptionist, qualify callers, book appointments against configured calendars, sync selected
        CRM data, notify teams, and manage related settings in a dashboard.
      </p>
      <p class="mt-3">
        Features depend on your plan, configuration, and connected third-party providers (for example voice, calendar,
        CRM, SMS, email, and billing). We may change, suspend, or discontinue features with reasonable notice when
        practicable.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">3. Accounts and access</h2>
      <p class="mt-3">
        You must provide accurate account information and keep credentials secure. You are responsible for activity
        under your organization’s account, including invitations you send. Owner and admin roles control billing,
        integrations, and team access; choose them carefully.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">4. Plans, trials, and billing</h2>
      <p class="mt-3">
        Paid plans, trials, and usage fees are described at checkout and on our pricing page. Unless stated otherwise,
        trials require a payment method; after the trial, subscription charges continue until you cancel. Usage (such as
        billable voice seconds) may be metered and billed in addition to the base subscription.
      </p>
      <p class="mt-3">
        Payments are processed by Stripe. Taxes may apply. Canceling stops future subscription renewals according to
        Stripe’s billing cycle; it does not automatically delete your data. See our Privacy Policy for retention and
        deletion.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">5. Your responsibilities</h2>
      <p class="mt-3">You are responsible for:</p>
      <ul class="mt-3 list-disc space-y-2 pl-5">
        <li>Configuring business hours, service area, scripts, transfers, and emergency messaging for your shop</li>
        <li>
          Obtaining any notices, consents, or licenses required by law for call recording, AI disclosure, SMS, or
          marketing to your callers and customers (including TCPA and state recording laws where applicable)
        </li>
        <li>Reviewing and approving agent behavior, transfer numbers, and escalation rules before going live</li>
        <li>Keeping Jobber, Cal.com, phone, and other integrations accurate and authorized</li>
        <li>Not using the Service for unlawful, abusive, fraudulent, or harmful purposes</li>
      </ul>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">6. AI, emergencies, and no professional advice</h2>
      <p class="mt-3">
        The assistant is automated software. It can misunderstand callers, miss context, or fail. It does not provide
        medical, legal, tax, engineering, or licensed professional advice. For fire, gas leak, carbon monoxide,
        medical emergency, or other immediate danger, callers should contact 911 or local emergency services. Your
        configured emergency script must make that clear. We do not guarantee that every emergency will be recognized
        or handled correctly.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">7. Third-party services</h2>
      <p class="mt-3">
        The Service integrates with providers such as Retell (voice), Cal.com (scheduling), Jobber (CRM), Stripe
        (payments), Twilio (SMS), Resend (email), and Supabase (auth/database). Their terms and privacy policies apply
        to their processing. We are not responsible for outages or acts of those providers beyond our reasonable
        control.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">8. Intellectual property</h2>
      <p class="mt-3">
        We own the Service, branding, and related software. You retain ownership of your content and customer data. You
        grant us a limited license to host, process, and transmit that data solely to operate and improve the Service
        for you.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">9. Suspension and termination</h2>
      <p class="mt-3">
        We may suspend or terminate access for nonpayment, abuse, security risk, or material breach. You may stop using
        the Service and cancel through the billing portal. After cancellation, export access may remain for a limited
        retention period, then data may be deleted as described in the Privacy Policy.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">10. Disclaimers</h2>
      <p class="mt-3">
        THE SERVICE IS PROVIDED “AS IS” AND “AS AVAILABLE.” TO THE MAXIMUM EXTENT PERMITTED BY LAW, WE DISCLAIM
        WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT. WE DO NOT WARRANT
        UNINTERRUPTED OR ERROR-FREE OPERATION, PERFECT TRANSCRIPTION, OR THAT EVERY CALL WILL BE ANSWERED OR BOOKED.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">11. Limitation of liability</h2>
      <p class="mt-3">
        TO THE MAXIMUM EXTENT PERMITTED BY LAW, WE AND OUR SUPPLIERS WILL NOT BE LIABLE FOR INDIRECT, INCIDENTAL,
        SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES, OR FOR LOST PROFITS, REVENUE, OR DATA. OUR TOTAL LIABILITY ARISING
        OUT OF THESE TERMS OR THE SERVICE WILL NOT EXCEED THE AMOUNTS YOU PAID US FOR THE SERVICE IN THE TWELVE (12)
        MONTHS BEFORE THE CLAIM.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">12. Indemnity</h2>
      <p class="mt-3">
        You will defend and indemnify us against claims arising from your content, your callers’ interactions, your
        failure to obtain required consents, your emergency or recording configuration, or your misuse of the Service,
        except to the extent caused by our willful misconduct.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">13. Changes</h2>
      <p class="mt-3">
        We may update these Terms. Material changes will be posted on this page with an updated date. Continued use
        after the effective date constitutes acceptance of the revised Terms.
      </p>
    </div>

    <div>
      <h2 class="text-xl font-semibold tracking-tight text-[var(--text)]">14. Contact</h2>
      <p class="mt-3">
        Questions about these Terms:
        {#if branding.supportEmail}
          <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="mailto:{branding.supportEmail}"
            >{branding.supportEmail}</a
          >
        {:else}
          contact us through the product or your onboarding channel
        {/if}.
        Related pages:
        <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/privacy">Privacy Policy</a>
        and
        <a class="text-[var(--blue)] underline-offset-2 hover:underline" href="/security">Security</a>.
      </p>
    </div>
  </div>
</section>
