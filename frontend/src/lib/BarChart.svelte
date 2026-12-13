<script>
  export let items = [];
  export let series = [];
  export let format = (n) => String(n);
  export let label = '';
  const H = 230, L = 46, R = 8, T = 10, B = 30;
  let cw = 560;
  $: W = Math.max(280, cw);

  function niceMax(v) {
    const p = 10 ** Math.floor(Math.log10(v));
    const n = v / p;
    return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * p;
  }
  const short = (n) => (n >= 1e6 ? `${+(n / 1e6).toFixed(1)} M` : n >= 1e3 ? `${+(n / 1e3).toFixed(0)} k` : `${n}`);

  $: max = niceMax(Math.max(1, ...items.flatMap((i) => i.values)));
  $: ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * max);
  $: gw = (W - L - R) / Math.max(1, items.length);
  $: bw = Math.min(30, (gw * 0.7) / Math.max(1, series.length));
  const y = (v) => T + (H - T - B) * (1 - v / max);
</script>

<div bind:clientWidth={cw}>
  <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} class="bars">
    {#each ticks as t}
      <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} style="stroke: var(--line)" />
      <text x={L - 6} y={y(t) + 4} text-anchor="end" class="axis">{short(t)}</text>
    {/each}
    {#each items as it, i}
      {#each it.values as v, k}
        <rect x={L + i * gw + (gw - bw * series.length) / 2 + k * bw} y={y(v)} width={bw - 2} height={Math.max(0, y(0) - y(v))} rx="2" style={`fill:${series[k].color}`}>
          <title>{series[k].name} : {format(v)}</title>
        </rect>
      {/each}
      <text x={L + i * gw + gw / 2} y={H - 9} text-anchor="middle" class="axis">{it.label}</text>
    {/each}
  </svg>
  <ul class="legend inline">
    {#each series as s}<li><span class="dot" style={`background:${s.color}`}></span>{s.name}</li>{/each}
  </ul>
</div>
