<script>
  export let checked = false;
  export let label = '';
  export let hint = '';
</script>

<div class="switch-wrap">
  <label class="switch">
    <input type="checkbox" role="switch" bind:checked />
    <span class="track"></span>
    <span>{label}</span>
  </label>
  {#if hint}<p class="muted small">{hint}</p>{/if}
</div>
