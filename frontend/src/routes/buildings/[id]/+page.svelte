<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, num, compo, today, downloadFile, waLink, TYPES, TYPES_PLURAL, TYPE_ORDER, TYPE_FIELD, COUNT_LABEL, RENT_LABEL, KINDS, STATUS } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';
  import Switch from '$lib/Switch.svelte';
  import Breadcrumb from '$lib/Breadcrumb.svelte';
  import DonutChart from '$lib/DonutChart.svelte';
  import BarChart from '$lib/BarChart.svelte';

  const id = $page.params.id;
  let b = null, stats = null, err = '', tab = 'apercu', modal = null, busy = false, formErr = '';
  let exportMonth = today().slice(0, 7), exporting = false, exportErr = '';
  let typeFilter = 'all';
  let occ = [], occStatus = 'current', occQ = '', occErr = '', timer;
  let fill = blankFill();
  let level = null, newCode = '';
  let info = { name: '', address: '', deposit_enabled: false };

  function blankFill() {
    return { code: '', chambres: 0, studios: 0, appartements: 0, rent_chambre: '', rent_studio: '', rent_appartement: '' };
  }
  const fillBody = (f) => ({
    chambres: +f.chambres || 0, studios: +f.studios || 0, appartements: +f.appartements || 0,
    rent_chambre: num(f.rent_chambre), rent_studio: num(f.rent_studio), rent_appartement: num(f.rent_appartement)
  });
  function lastRents(data) {
    const out = {};
    for (const l of data?.levels || []) for (const r of l.rooms) if (r.monthly_rent > 0) out[r.type] = r.monthly_rent;
    return out;
  }
  $: rents = lastRents(b);
  $: types = TYPE_ORDER.filter((t) => b?.by_type[t].total);
  $: shownLevels = (b?.levels || [])
    .map((l) => ({ ...l, rooms: l.rooms.filter((r) => typeFilter === 'all' || r.type === typeFilter) }))
    .filter((l) => typeFilter === 'all' || l.rooms.length);

  async function load() {
    try { b = await api.get(`/api/buildings/${id}`); info = { name: b.name, address: b.address || '', deposit_enabled: b.deposit_enabled }; }
    catch (e) { err = e.message; }
  }
  async function loadStats() {
    try { stats = await api.get(`/api/buildings/${id}/stats`); } catch (e) { err = e.message; }
  }
  const monthLabel = (m) => new Date(`${m}-01T00:00:00`).toLocaleDateString('fr-FR', { month: 'short' });
  async function exportCsv() {
    exportErr = ''; exporting = true;
    try { await downloadFile(`/api/reports/payments.csv?month=${exportMonth}&building_id=${id}`, `versements-${b.name}-${exportMonth}.csv`); }
    catch (e) { exportErr = e.message; } finally { exporting = false; }
  }
  $: segments = stats ? [
    { label: 'Occupés, à jour', value: stats.status.occupee, color: 'var(--ok)' },
    { label: 'Occupés, en retard', value: stats.status.retard, color: 'var(--late)' },
    { label: 'Libres', value: stats.status.libre, color: 'var(--free)' }
  ] : [];
  async function loadOcc() {
    try { occ = await api.get(`/api/buildings/${id}/occupants?status=${occStatus}&q=${encodeURIComponent(occQ)}`); occErr = ''; }
    catch (e) { occErr = e.message; }
  }
  onMount(() => { load(); loadStats(); });
  const showTab = (t) => { tab = t; if (t === 'locataires') loadOcc(); };
  const onSearch = () => { clearTimeout(timer); timer = setTimeout(loadOcc, 250); };

  async function run(fn, keepOpen = false) {
    formErr = ''; busy = true;
    try { await fn(); if (!keepOpen) modal = null; await Promise.all([load(), loadStats()]); } catch (e) { formErr = e.message; } finally { busy = false; }
  }
  const openAdd = () => { fill = blankFill(); formErr = ''; modal = 'add'; };
  const openLevel = (l) => { level = l; newCode = l.code; fill = blankFill(); formErr = ''; modal = 'level'; };
  const addLevel = () => run(() => api.post(`/api/buildings/${id}/levels`, { code: fill.code, ...fillBody(fill) }));
  const addRooms = () => run(() => api.post(`/api/levels/${level.id}/rooms/batch`, fillBody(fill)));
  const rename = () => run(() => api.patch(`/api/levels/${level.id}`, { code: newCode }));
  const saveInfo = () => run(() => api.patch(`/api/buildings/${id}`, { name: info.name, address: info.address, deposit_enabled: info.deposit_enabled }));
  async function delLevel() {
    if (!confirm(`Supprimer le niveau ${level.code} et ses logements ?`)) return;
    await run(() => api.del(`/api/levels/${level.id}`));
  }
</script>

{#if err}<div class="err">{err}</div>{:else if !b}<p class="muted">Chargement…</p>{:else}
  <Breadcrumb items={[{ label: 'Tableau de bord', href: '/' }, { label: b.name }]} />
  <div class="row between" style="margin-bottom:1rem">
    <div>
      <h1 style="margin-bottom:.2rem">{b.name} <span class="badge kind">{KINDS[b.kind]}</span> {#if b.deposit_enabled}<span class="badge kind">Avec caution</span>{/if}</h1>
      <div class="muted">{b.address || 'Adresse non renseignée'}</div>
    </div>
    <div class="row">
      <button class="ghost" on:click={() => { formErr = ''; modal = 'info'; }}>Modifier l'immeuble</button>
      <button on:click={openAdd}>Ajouter un niveau</button>
    </div>
  </div>

  <div class="tabs" role="tablist">
    <button class="tab" role="tab" aria-selected={tab === 'apercu'} on:click={() => showTab('apercu')}>Vue d'ensemble</button>
    <button class="tab" role="tab" aria-selected={tab === 'logements'} on:click={() => showTab('logements')}>Logements</button>
    <button class="tab" role="tab" aria-selected={tab === 'locataires'} on:click={() => showTab('locataires')}>Locataires</button>
  </div>

  {#if tab === 'apercu'}
    {#if stats}
      <div class="stats">
        <div class="stat"><b>{stats.occupied} sur {stats.rooms}</b>logements occupés<small>{stats.free} libre{stats.free > 1 ? 's' : ''}</small></div>
        <div class="stat"><b>{stats.tenants}</b>locataire{stats.tenants > 1 ? 's' : ''} actuel{stats.tenants > 1 ? 's' : ''}<small>{stats.people} personne{stats.people > 1 ? 's' : ''} au total, avec les occupants déclarés</small></div>
        <div class="stat"><b>{fmt(stats.collected_month)}</b>encaissés ce mois<small>sur {fmt(stats.expected_month)} de loyers attendus</small></div>
        {#if stats.deposit_enabled}<div class="stat"><b>{fmt(stats.deposits_held)}</b>de cautions détenues<small>versées par les locataires actuels</small></div>{/if}
        <div class="stat" class:alert={stats.late.length}><b>{stats.late.length}</b>retard{stats.late.length > 1 ? 's' : ''} de paiement<small>{fmt(stats.balance_total)} restent dus</small></div>
      </div>

      <div class="charts">
        <div class="panel">
          <h3>État des logements</h3>
          <DonutChart {segments} label="Répartition des logements : occupés à jour, occupés en retard, libres" />
        </div>
        <div class="panel">
          <h3>Occupation par type</h3>
          {#each TYPE_ORDER.filter((t) => stats.by_type[t].total) as t}
            <div style="margin-bottom:.8rem">
              <div class="small">{TYPES_PLURAL[t]} : <b>{stats.by_type[t].occupied}</b> occupé{stats.by_type[t].occupied > 1 ? 's' : ''} sur {stats.by_type[t].total}</div>
              <div class="meter" role="img" aria-label={`${stats.by_type[t].occupied} ${TYPES_PLURAL[t].toLowerCase()} occupés sur ${stats.by_type[t].total}`}><span style={`width:${(stats.by_type[t].occupied / stats.by_type[t].total) * 100}%`}></span></div>
            </div>
          {/each}
        </div>
        <div class="panel" style="grid-column: 1 / -1">
          <h3>Loyers des 6 derniers mois</h3>
          <BarChart label="Loyers attendus et encaissés par mois" format={fmt}
            series={[{ name: 'Loyers attendus', color: 'var(--free)' }, { name: 'Loyers encaissés', color: 'var(--brand)' }]}
            items={stats.months.map((m) => ({ label: monthLabel(m.month), values: [m.expected, m.collected] }))} />
        </div>
      </div>

      <div class="panel">
        <div class="row between"><h2>Retards de paiement</h2>
          <form class="row" style="align-items:flex-end" on:submit|preventDefault={exportCsv}>
            <div><label for="xm">Exporter les versements d'un mois</label><input id="xm" type="month" bind:value={exportMonth} required /></div>
            <button class="ghost" disabled={exporting}>Télécharger (CSV)</button>
          </form>
        </div>
        {#if exportErr}<div class="err">{exportErr}</div>{/if}
        {#if !stats.late.length}
          <div class="empty">Aucun retard de paiement dans cet immeuble.</div>
        {:else}
          <div class="tbl"><table>
            <thead><tr><th>Logement</th><th>Locataire</th><th>Solde dû</th><th>Mois impayés</th><th>Appeler</th><th>WhatsApp</th></tr></thead>
            <tbody>
              {#each stats.late as l}
                {@const wa = waLink(l.whatsapp, `Bonjour ${l.tenant_name}, le loyer du logement ${l.room_code} (${b.name}) est en retard de ${fmt(l.balance)}. Merci de régulariser.`)}
                <tr>
                  <td><a class="code" href={`/rooms/${l.room_id}`}>{l.room_code}</a></td>
                  <td><a href={`/tenants/${l.tenant_id}`}>{l.tenant_name}</a></td>
                  <td>{fmt(l.balance)}</td><td>{l.months_unpaid}</td>
                  <td>{#if l.phone}<a href={`tel:${l.phone}`}>{l.phone}</a>{:else}—{/if}</td>
                  <td>{#if wa}<a href={wa} target="_blank" rel="noopener">Relancer</a>{:else}<span class="muted small">Appel seulement</span>{/if}</td>
                </tr>
              {/each}
            </tbody>
          </table></div>
        {/if}
      </div>
    {:else}<p class="muted">Chargement…</p>{/if}
  {:else if tab === 'logements'}
    {#if types.length > 1}
      <div class="seg" role="group" aria-label="Filtrer par type" style="margin-bottom:1rem">
        <button class:active={typeFilter === 'all'} aria-pressed={typeFilter === 'all'} on:click={() => (typeFilter = 'all')}>Tous</button>
        {#each types as t}<button class:active={typeFilter === t} aria-pressed={typeFilter === t} on:click={() => (typeFilter = t)}>{TYPES_PLURAL[t]}</button>{/each}
      </div>
    {/if}
    {#if !b.levels.length}<div class="empty">Aucun niveau. Ajoutez-en un pour commencer.</div>{/if}
    {#each shownLevels as l}
      <section class="level">
        <div class="level-head">
          <h2 class="code">{l.code}</h2>
          <span class="muted small">{compo(l.rooms.reduce((a, r) => ({ ...a, [r.type]: { total: (a[r.type]?.total || 0) + 1 } }), {})) || 'Aucun logement'}</span>
          <button class="ghost sm" on:click={() => openLevel(l)}>Modifier le niveau</button>
        </div>
        <div class="tiles">
          {#each l.rooms as r}
            <a class={`tile ${r.status}`} href={`/rooms/${r.id}`}>
              <div class="row between"><span class="code">{r.code}</span><span class={`badge ${r.status}`}>{STATUS[r.status]}</span></div>
              <div class="who">{r.occupant || TYPES[r.type]}</div>
              <div class="small muted">{r.occupant ? `${TYPES[r.type]}, ${r.people} pers.` : fmt(r.monthly_rent)}{#if r.balance > 0}, dû {fmt(r.balance)}{/if}</div>
            </a>
          {/each}
        </div>
      </section>
    {/each}
  {:else}
    <div class="row filters" style="margin-bottom:1rem;align-items:flex-end">
      <div><label for="os">Afficher</label>
        <select id="os" bind:value={occStatus} on:change={loadOcc}><option value="current">Locataires actuels</option><option value="former">Anciens locataires</option><option value="all">Tous</option></select></div>
      <div style="flex:1;min-width:200px"><label for="oq">Rechercher</label><input id="oq" bind:value={occQ} on:input={onSearch} placeholder="Nom, n° de pièce ou téléphone" /></div>
    </div>
    {#if occErr}<div class="err">{occErr}</div>{/if}
    <div class="panel tbl"><table>
      <thead><tr><th>Locataire</th><th>Logement</th><th>Entrée</th><th>Sortie</th><th>Personnes</th><th>Solde</th><th>Téléphone</th></tr></thead>
      <tbody>
        {#each occ as o}
          <tr>
            <td><a href={`/tenants/${o.tenant_id}`}>{o.tenant_name}</a></td>
            <td><a class="code" href={`/rooms/${o.room_id}`}>{o.room_code}</a> <span class="muted small">{TYPES[o.room_type]}</span></td>
            <td>{fdate(o.start_date)}</td><td>{o.current ? 'En cours' : fdate(o.end_date)}</td><td>{o.people}</td>
            <td>{#if o.balance > 0}<span class="badge retard">{fmt(o.balance)}</span>{:else}<span class="badge occupee">À jour</span>{/if}</td>
            <td>{#if o.phone}<a href={`tel:${o.phone}`}>{o.phone}</a>{:else}—{/if}</td>
          </tr>
        {:else}<tr><td colspan="7" class="muted">Aucun locataire.</td></tr>{/each}
      </tbody>
    </table></div>
  {/if}
{/if}

{#if modal === 'add'}
  <Modal title="Ajouter un niveau" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={addLevel}>
      <div class="field"><label for="lc">Code du niveau (ex. A2, B0, C1)</label><input id="lc" bind:value={fill.code} required /></div>
      {#each TYPE_ORDER as t}
        <div class="row" style="margin-bottom:.6rem">
          <div style="flex:1;min-width:150px"><label for={`n-${t}`}>{COUNT_LABEL[t].replace(' par niveau', '')}</label><input id={`n-${t}`} type="number" min="0" bind:value={fill[TYPE_FIELD[t]]} /></div>
          {#if +fill[TYPE_FIELD[t]]}<div style="flex:1;min-width:150px"><label for={`r-${t}`}>{RENT_LABEL[t]}</label><input id={`r-${t}`} type="number" min="0" placeholder={rents[t] ? `Par défaut : ${rents[t]}` : '0'} bind:value={fill[`rent_${t}`]} /></div>{/if}
        </div>
      {/each}
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Ajouter le niveau</button></div>
    </form>
  </Modal>
{/if}

{#if modal === 'level' && level}
  <Modal title={`Modifier le niveau ${level.code}`} on:close={() => (modal = null)}>
    <form class="row" style="align-items:flex-end" on:submit|preventDefault={rename}>
      <div style="flex:1"><label for="nc">Code du niveau</label><input id="nc" bind:value={newCode} required /></div>
      <button class="ghost" disabled={busy || newCode === level.code}>Renommer</button>
    </form>
    <p class="muted small">Renommer met aussi à jour les codes des logements du niveau.</p>
    <hr class="sep" />
    <form on:submit|preventDefault={addRooms}>
      <h3>Ajouter des logements à ce niveau</h3>
      {#each TYPE_ORDER as t}
        <div class="row" style="margin-bottom:.6rem">
          <div style="flex:1;min-width:150px"><label for={`m-${t}`}>{COUNT_LABEL[t].replace(' par niveau', '')} à ajouter</label><input id={`m-${t}`} type="number" min="0" bind:value={fill[TYPE_FIELD[t]]} /></div>
          {#if +fill[TYPE_FIELD[t]]}<div style="flex:1;min-width:150px"><label for={`mr-${t}`}>{RENT_LABEL[t]}</label><input id={`mr-${t}`} type="number" min="0" placeholder={rents[t] ? `Par défaut : ${rents[t]}` : '0'} bind:value={fill[`rent_${t}`]} /></div>{/if}
        </div>
      {/each}
      <button disabled={busy}>Ajouter</button>
    </form>
    <p class="muted small">Pour changer le type ou le loyer d'un logement, ouvrez-le. Un logement sans historique peut y être supprimé.</p>
    {#if formErr}<div class="err">{formErr}</div>{/if}
    <hr class="sep" />
    <div class="actions" style="justify-content:space-between">
      <button type="button" class="danger" on:click={delLevel} disabled={busy}>Supprimer le niveau</button>
      <button type="button" class="ghost" on:click={() => (modal = null)}>Fermer</button>
    </div>
  </Modal>
{/if}

{#if modal === 'info'}
  <Modal title="Modifier l'immeuble" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={saveInfo}>
      <div class="field"><label for="in">Nom</label><input id="in" bind:value={info.name} required /></div>
      <div class="field"><label for="ia">Ville et quartier</label><input id="ia" bind:value={info.address} placeholder="Bafoussam, Baleng II" /></div>
      <Switch bind:checked={info.deposit_enabled} label="Cet immeuble demande une caution aux locataires" hint="Désactiver ne supprime pas les cautions déjà enregistrées : elles restent visibles pour les occupants concernés." />
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Enregistrer</button></div>
    </form>
  </Modal>
{/if}
