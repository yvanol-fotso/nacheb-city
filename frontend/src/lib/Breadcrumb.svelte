<script>
  export let items = [];
</script>

<nav class="crumbs" aria-label="Fil d'Ariane">
  {#each items as it, i}
    {#if i < items.length - 1}
      <a href={it.href}>{it.label}</a><span aria-hidden="true">/</span>
    {:else}
      <span aria-current="page">{it.label}</span>
    {/if}
  {/each}
</nav>
