<script lang="ts">
  import { branding } from '$lib/branding';
  import HeroCallDemo from '$lib/marketing/HeroCallDemo.svelte';
  import CallScenarios from '$lib/marketing/CallScenarios.svelte';
  import WorkflowTimeline from '$lib/marketing/WorkflowTimeline.svelte';
  import DashboardShowcase from '$lib/marketing/DashboardShowcase.svelte';
  import OpsScene from '$lib/marketing/OpsScene.svelte';
  import FinalCta from '$lib/marketing/FinalCta.svelte';
  import { observeReveal } from '$lib/marketing/reveal';
</script>

<svelte:head>
  <title>{branding.productName} — AI receptionist for HVAC</title>
  <meta
    name="description"
    content="ServiceLine answers HVAC calls 24/7, qualifies customers, books real appointments, and keeps your team in the loop."
  />
</svelte:head>

<!-- Hero -->
<section class="relative overflow-hidden pb-14 pt-8 md:pb-20 md:pt-12">
  <div
    class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_75%_15%,rgba(76,167,255,0.22),transparent_48%),radial-gradient(ellipse_at_8%_85%,rgba(87,217,154,0.08),transparent_40%)]"
    aria-hidden="true"
  ></div>
  <div class="mkt-container-wide relative grid items-start gap-10 lg:grid-cols-[0.42fr_0.58fr] lg:gap-12 xl:gap-16">
    <div class="max-w-xl lg:max-w-none">
      <p class="mkt-eyebrow anim-rise">AI receptionist for HVAC</p>
      <h1 class="mkt-h1 anim-rise-1 mt-5">
        Turn <span class="font-serif italic text-[var(--text)]">every ring</span> into a chance to book the job.
      </h1>
      <p class="mkt-lead anim-rise-2 mt-6">
        ServiceLine answers your calls 24/7, qualifies the customer, books real availability, and sends every detail to
        your team—so valuable jobs never disappear into voicemail.
      </p>
      <div class="anim-rise-3 mt-8 flex flex-wrap gap-3">
        <a href="#live-call" class="btn btn-primary">See it answer a call</a>
        <a href="/signup" class="btn btn-secondary">Get started</a>
        {#if branding.bookingUrl}
          <a
            href={branding.bookingUrl}
            class="btn btn-secondary"
            target="_blank"
            rel="noopener noreferrer">Book a walkthrough</a
          >
        {/if}
      </div>
      <p class="anim-rise-3 mt-5 text-sm text-[var(--text-muted)]">
        Built for HVAC service teams · Human handoff included · Setup guided from start to finish
      </p>
    </div>
    <div class="anim-rise-2 min-w-0">
      <HeroCallDemo />
    </div>
  </div>
</section>

<!-- Trust strip -->
<section class="border-y border-[var(--border)]">
  <div
    class="mkt-container-wide grid gap-5 py-7 sm:grid-cols-2 lg:grid-cols-4 lg:gap-0"
  >
    {#each ['24/7 call coverage', 'Real-time scheduling', 'Human escalation', 'Complete call summaries'] as item, i}
      <p
        class="text-sm font-medium tracking-tight text-[var(--text)] lg:px-5 {i > 0
          ? 'lg:border-l lg:border-[var(--border)]'
          : ''}"
      >
        {item}
      </p>
    {/each}
  </div>
</section>

<!-- Problem -->
<section class="py-20 md:py-28">
  <div class="mkt-container reveal-on-scroll" use:observeReveal>
    <h2 class="mkt-h2 max-w-3xl">The phone rings while your team is already working.</h2>
    <p class="mkt-lead mt-5">
      Technicians are in attics, basements, mechanical rooms, and trucks. Dispatchers are juggling customers. When the
      call reaches voicemail, the next company is one tap away.
    </p>
    <p class="mt-10 max-w-2xl text-2xl font-semibold tracking-tight text-[var(--green)] md:text-3xl">
      ServiceLine answers before the opportunity disappears.
    </p>
  </div>
</section>

<!-- Live call -->
<section id="live-call" class="relative py-20 md:py-28">
  <div class="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/15 to-transparent"></div>
  <div class="mkt-container-wide reveal-on-scroll" use:observeReveal>
    <h2 class="mkt-h2 max-w-3xl">A receptionist customers can actually talk to.</h2>
    <p class="mkt-lead mt-5">
      Natural conversation, clear questions, accurate read-backs, and a human whenever the situation calls for one.
    </p>
    <div class="mt-12">
      <CallScenarios />
    </div>
  </div>
</section>

<!-- Booking pipeline -->
<section class="border-y border-[var(--border)] py-20 md:py-28">
  <div class="mkt-container-wide">
    <h2 class="mkt-h2">From “Hello?” to booked.</h2>
    <div class="mt-12">
      <WorkflowTimeline />
    </div>
  </div>
</section>

<!-- Dashboard -->
<section class="relative overflow-hidden py-20 md:py-32">
  <div
    class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_50%_0%,rgba(76,167,255,0.12),transparent_50%)]"
    aria-hidden="true"
  ></div>
  <div class="mkt-container-wide relative">
    <h2 class="mkt-h2 max-w-3xl">Know exactly what happened on every call.</h2>
    <p class="mkt-lead mt-5">
      Review conversations, new leads, booked appointments, transfers, and follow-up items from one clear operating view.
    </p>
    <div class="mt-12">
      <DashboardShowcase />
    </div>
  </div>
</section>

<!-- HVAC + integrations -->
<section class="border-y border-[var(--border)] py-20 md:py-28">
  <div class="mkt-container-wide">
    <h2 class="mkt-h2 max-w-3xl">Not a generic chatbot with a phone number.</h2>
    <p class="mkt-lead mt-5">
      Built around the calls HVAC companies actually receive — then connected to the tools already running your business.
    </p>
    <div class="mt-12">
      <OpsScene />
    </div>
  </div>
</section>

<!-- Handoff + compact trust -->
<section class="py-20 md:py-28">
  <div class="mkt-container-wide grid gap-16 lg:grid-cols-2 lg:gap-20">
    <div class="reveal-on-scroll" use:observeReveal>
      <h2 class="mkt-h2">AI when it helps. Your team when it matters.</h2>
      <p class="mkt-lead mt-5">
        Customers can request a person at any time. Urgent, unusual, or sensitive calls follow the routing rules your
        team defines.
      </p>
      <ol class="mt-10 space-y-4 text-sm">
        {#each ['Caller requests a technician', 'ServiceLine summarizes the call', 'Dispatcher receives context', 'Warm transfer begins'] as step, i}
          <li class="flex gap-3">
            <span class="font-mono text-[var(--blue)]">{String(i + 1).padStart(2, '0')}</span>
            <span>{step}</span>
          </li>
        {/each}
      </ol>
      <p class="mt-8 border-l-2 border-[var(--warm)] pl-4 text-sm text-[var(--text-muted)]">
        If no one answers: callback request saved · customer informed · team notified.
      </p>
    </div>

    <div class="reveal-on-scroll" use:observeReveal>
      <h2 class="mkt-h2">Careful enough to be trusted.</h2>
      <ul class="mt-10 space-y-8">
        {#each [
          ['Books real availability', 'An appointment is not confirmed until the scheduling system confirms it.'],
          ['Knows your business', 'Answers from the services, hours, policies, and pricing language you control.'],
          ['Hands off to your team', 'Failed transfers become visible callback requests instead of disappearing.']
        ] as [title, body]}
          <li>
            <h3 class="text-lg font-semibold tracking-tight">{title}</h3>
            <p class="mt-2 max-w-md text-sm leading-relaxed text-[var(--text-muted)]">{body}</p>
          </li>
        {/each}
      </ul>
      <p class="mt-10">
        <a class="text-sm font-medium text-[var(--blue)] underline-offset-4 hover:underline" href="/security"
          >See how ServiceLine handles security →</a
        >
      </p>
    </div>
  </div>
</section>

<FinalCta />
