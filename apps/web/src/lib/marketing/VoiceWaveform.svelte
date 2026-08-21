<script lang="ts">
  let {
    active = true,
    size = 'md'
  }: {
    active?: boolean;
    size?: 'sm' | 'md' | 'lg';
  } = $props();

  const config = $derived.by(() => {
    if (size === 'lg') {
      return {
        bars: [6, 14, 9, 18, 11, 16, 8, 20, 12, 15, 7, 17, 10, 19, 8, 14, 11, 16],
        height: 'h-14',
        barW: 'w-[4px]',
        gap: 'gap-1',
        scale: 2.4
      };
    }
    if (size === 'sm') {
      return {
        bars: [4, 9, 6, 12, 7, 10, 5, 11],
        height: 'h-7',
        barW: 'w-[3px]',
        gap: 'gap-[3px]',
        scale: 2
      };
    }
    return {
      bars: [4, 9, 6, 12, 7, 10, 5, 11, 8, 6, 9, 4],
      height: 'h-8',
      barW: 'w-[3px]',
      gap: 'gap-[3px]',
      scale: 2
    };
  });
</script>

<div class={`flex items-end ${config.height} ${config.gap}`} aria-hidden="true">
  {#each config.bars as h, i}
    <span
      class={`wave-bar ${config.barW} rounded-full bg-[var(--blue)]`}
      style={`height: ${h * config.scale}px; animation-delay: ${i * 0.07}s; animation-play-state: ${active ? 'running' : 'paused'}; opacity: ${active ? 1 : 0.35};`}
    ></span>
  {/each}
</div>
