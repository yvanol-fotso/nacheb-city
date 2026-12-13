<script>
  import { RELATIONS } from './api.js';
  export let value = '';
  export let label = 'Lien';
  let forceOther = false;
  $: selected = forceOther ? '__other' : RELATIONS.includes(value) ? value : value ? '__other' : '';
  function change(e) {
    const v = e.currentTarget.value;
    if (v === '__other') { forceOther = true; value = ''; }
    else { forceOther = false; value = v; }
  }
</script>

<div class="rel">
  <select aria-label={label} value={selected} on:change={change}>
    <option value="">Lien…</option>
    {#each RELATIONS as r}<option value={r}>{r}</option>{/each}
    <option value="__other">Autre…</option>
  </select>
  {#if selected === '__other'}<input aria-label={`${label} (précisez)`} placeholder="Précisez" bind:value />{/if}
</div>
