<script lang="ts">
  let {
    label,
    tone = 'neutral'
  }: { label: string; tone?: 'neutral' | 'good' | 'warn' | 'live' } = $props();

  const styles: Record<string, string> = {
    neutral: 'background: rgba(255,255,255,0.06); color: var(--text-muted);',
    good: 'background: rgba(87,217,154,0.12); color: var(--green);',
    warn: 'background: rgba(255,191,105,0.12); color: var(--warm);',
    live: 'background: rgba(76,167,255,0.14); color: var(--blue);'
  };
</script>

<span
  class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 font-mono text-[0.68rem] font-medium tracking-wide"
  style={styles[tone]}
>
  {#if tone === 'live'}
    <span class="status-dot !h-1.5 !w-1.5"></span>
  {/if}
  {label}
</span>
