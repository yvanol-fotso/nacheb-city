<script>
  import { createEventDispatcher } from 'svelte';
  export let title = '';
  const dispatch = createEventDispatcher();
  const onKey = (e) => e.key === 'Escape' && dispatch('close');
</script>

<svelte:window on:keydown={onKey} />
<div class="overlay" role="presentation" on:click|self={() => dispatch('close')}>
  <div class="modal" role="dialog" aria-modal="true" aria-label={title}>
    <h2>{title}</h2>
    <slot />
  </div>
</div>
