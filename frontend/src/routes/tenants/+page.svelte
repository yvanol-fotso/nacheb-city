<script>
  import { onMount } from 'svelte';
  import { api, fmt, fdate } from '$lib/api.js';
  import Breadcrumb from '$lib/Breadcrumb.svelte';

  let q = '', buildingId = '', status = 'all', list = [], buildings = [], err = '', timer;
  const qs = () => `?q=${encodeURIComponent(q)}&status=${status}${buildingId ? `&building_id=${buildingId}` : ''}`;
  async function load() {
    try { list = await api.get(`/api/tenants${qs()}`); err = ''; } catch (e) { err = e.message; }
  }
  onMount(async () => {
    try { buildings = (await api.get('/api/dashboard')).buildings; } catch (e) { err = e.message; }
    load();
  });
  const onInput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };

  $: groups = [...list.reduce((m, r) => {
    if (!m.has(r.building_id)) m.set(r.building_id, { id: r.building_id, name: r.building_name, rows: [] });
    m.get(r.building_id).rows.push(r);
    return m;
  }, new Map()).values()].sort((a, b) => a.name.localeCompare(b.name));
</script>

<Breadcrumb items={[{ label: 'Tableau de bord', href: '/' }, { label: 'Locataires' }]} />
<h1>Locataires</h1>
<div class="row filters" style="margin-bottom:1rem;align-items:flex-end">
  <div><label for="b">Immeuble</label>
    <select id="b" bind:value={buildingId} on:change={load}><option value="">Tous les immeubles</option>{#each buildings as b}<option value={b.id}>{b.name}</option>{/each}</select></div>
  <div><label for="s">Statut</label>
    <select id="s" bind:value={status} on:change={load}><option value="all">Actuels et anciens</option><option value="current">Actuels</option><option value="former">Anciens</option></select></div>
  <div style="flex:1;min-width:220px"><label for="q">Rechercher</label><input id="q" bind:value={q} on:input={onInput} placeholder="Nom, n° de pièce ou téléphone" /></div>
</div>
{#if err}<div class="err">{err}</div>{/if}

<div class="panel tbl">
  <table>
    <thead><tr><th>Nom</th><th>N° de pièce</th><th>Téléphone</th><th>Logement</th><th>Statut</th><th>Solde</th></tr></thead>
    <tbody>
      {#each groups as g}
        <tr class="group"><td colspan="6"><a href={`/buildings/${g.id}`}>{g.name}</a> <span class="muted small">{g.rows.length} locataire{g.rows.length > 1 ? 's' : ''}</span></td></tr>
        {#each g.rows as t}
          <tr>
            <td><a href={`/tenants/${t.id}`}>{t.full_name}</a></td><td class="code">{t.id_number}</td><td>{t.phone || '—'}</td>
            <td><a class="code" href={`/rooms/${t.room_id}`}>{t.room_code}</a></td>
            <td>{#if t.status === 'current'}<span class="badge occupee">Depuis le {fdate(t.since)}</span>{:else}<span class="badge libre">Parti le {fdate(t.until)}</span>{/if}</td>
            <td>{#if t.balance > 0}<span class="badge retard">{fmt(t.balance)}</span>{:else if t.status === 'current'}<span class="badge occupee">À jour</span>{:else}—{/if}</td>
          </tr>
        {/each}
      {:else}
        <tr><td colspan="6" class="muted">Aucun locataire pour ces critères.</td></tr>
      {/each}
    </tbody>
  </table>
</div>
