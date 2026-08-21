<script lang="ts">
  import { onMount } from 'svelte';
  import { observeReveal } from './reveal';

  const nodes = [
    { label: 'Incoming', detail: '☎' },
    { label: 'No heat', detail: 'Issue' },
    { label: 'ZIP verified', detail: '✓' },
    { label: 'Slot found', detail: '◷' },
    { label: 'Booked', detail: '✓' },
    { label: 'Jobber', detail: 'Sync' }
  ];

  let lit = $state(0);
  let reduced = $state(false);

  onMount(() => {
    reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) {
      lit = nodes.length;
      return;
    }
    const id = window.setInterval(() => {
      lit = Math.min(lit + 1, nodes.length);
      if (lit >= nodes.length) window.clearInterval(id);
    }, 650);
    return () => window.clearInterval(id);
  });
</script>

<div class="reveal-on-scroll" use:observeReveal>
  <div class="relative overflow-x-auto pb-2 [-ms-overflow-style:none] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
    <ol class="flex min-w-[44rem] items-stretch gap-0 md:min-w-0 md:justify-between">
      {#each nodes as node, i}
        <li class="relative flex flex-1 flex-col items-center px-1 text-center">
          {#if i < nodes.length - 1}
            <div
              class="absolute left-[calc(50%+1.4rem)] right-[calc(-50%+1.4rem)] top-5 h-px"
              aria-hidden="true"
            >
              <div
                class="h-full origin-left bg-[linear-gradient(90deg,var(--blue),var(--green))] transition-transform duration-500"
                style={`transform: scaleX(${lit > i ? 1 : 0});`}
              ></div>
              <div class="absolute inset-0 bg-white/10" style="z-index: -1;"></div>
            </div>
          {/if}

          <div
            class="relative z-10 flex h-10 w-10 items-center justify-center rounded-full border text-sm transition duration-500"
            style={lit > i
              ? 'border-color: rgba(76,167,255,0.55); background: rgba(76,167,255,0.14); color: var(--text); box-shadow: 0 0 24px rgba(76,167,255,0.18);'
              : 'border-color: var(--border); color: var(--text-muted); background: var(--bg-elevated);'}
          >
            <span class="font-mono text-[0.7rem]">{node.detail}</span>
          </div>
          <p
            class="mt-3 text-sm font-medium tracking-tight transition"
            style={lit > i ? 'color: var(--text);' : 'color: var(--text-muted);'}
          >
            {node.label}
          </p>
        </li>
      {/each}
    </ol>
  </div>

  <p class="mt-8 max-w-2xl text-[var(--text-muted)]">
    Answer → understand → book real availability → hand the details to your team. One continuous path, not a stack of
    disconnected steps.
  </p>
</div>
