<script lang="ts">
  const marks = ['Jobber', 'Cal.com', 'Stripe', 'Email', 'SMS', 'Extensible adapters'];
</script>

<div class="flex flex-wrap gap-3">
  {#each marks as mark}
    <span class="rounded-full border border-[var(--border)] bg-[var(--bg-elevated)] px-4 py-2 text-sm text-[var(--text-muted)]">
      {mark}
    </span>
  {/each}
</div>
