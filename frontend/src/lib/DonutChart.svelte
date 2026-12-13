<script>
  export let segments = [];
  export let label = '';
  export let unit = 'logements';
  const R = 52;
  const C = 2 * Math.PI * R;
  $: total = segments.reduce((a, s) => a + s.value, 0);
  $: arcs = segments.reduce(
    (acc, s) => {
      const len = total ? (s.value / total) * C : 0;
      acc.list.push({ ...s, len, offset: acc.sum });
      acc.sum += len;
      return acc;
    },
    { list: [], sum: 0 }
  ).list;
</script>

<div class="donut">
  <svg viewBox="0 0 140 140" role="img" aria-label={label}>
    <circle cx="70" cy="70" r={R} fill="none" stroke-width="18" style="stroke: var(--free-bg)" />
    {#each arcs as a}
      {#if a.len}
        <circle cx="70" cy="70" r={R} fill="none" stroke-width="18" style={`stroke: ${a.color}`}
          stroke-dasharray={`${a.len} ${C - a.len}`} stroke-dashoffset={-a.offset} transform="rotate(-90 70 70)" />
      {/if}
    {/each}
    <text x="70" y="70" text-anchor="middle" class="donut-n">{total}</text>
    <text x="70" y="88" text-anchor="middle" class="donut-l">{unit}</text>
  </svg>
  <ul class="legend">
    {#each segments as s}<li><span class="dot" style={`background:${s.color}`}></span>{s.label} : <b>{s.value}</b></li>{/each}
  </ul>
</div>
