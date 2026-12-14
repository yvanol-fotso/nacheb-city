<script>
  import { onMount } from 'svelte';
  import { api, fmt, num, compo, KINDS, TYPES_PLURAL, TYPE_ORDER, TYPE_FIELD, COUNT_LABEL, RENT_LABEL, DEFAULT_PREFIX } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';
  import Switch from '$lib/Switch.svelte';

  let data = null, err = '';
  let open = false, busy = false, formErr = '';
  let kind = 'chambre';
  let form;

  function group(k) {
    const g = { prefix: DEFAULT_PREFIX[k], count: 2, start: 0, chambres: 0, studios: 0, appartements: 0 };
    if (k === 'mixte') { g.chambres = 2; g.appartements = 2; } else g[TYPE_FIELD[k]] = 4;
    return g;
  }
  function reset() {
    kind = 'chambre';
    form = { name: '', address: '', deposit_enabled: false, rent_chambre: '', rent_studio: '', rent_appartement: '', groups: [group('chambre')] };
  }
  reset();
  $: visible = kind === 'mixte' ? TYPE_ORDER : [kind];
  $: lateBuildings = (data?.buildings || []).filter((b) => b.late).sort((a, b) => b.balance_total - a.balance_total);

  const load = async () => { try { data = await api.get('/api/dashboard'); } catch (e) { err = e.message; } };
  onMount(load);

  const setKind = (k) => { kind = k; form.groups = [group(k)]; };
  function addGroup() {
    const last = form.groups[form.groups.length - 1];
    form.groups = [...form.groups, { ...group(kind), prefix: last.prefix, start: +last.start + +last.count }];
  }
  const rmGroup = (i) => (form.groups = form.groups.filter((_, k) => k !== i));

  async function create() {
    formErr = ''; busy = true;
    try {
      const { id } = await api.post('/api/buildings', {
        name: form.name, address: form.address || null, deposit_enabled: form.deposit_enabled,
        rent_chambre: num(form.rent_chambre), rent_studio: num(form.rent_studio), rent_appartement: num(form.rent_appartement),
        groups: form.groups.map((g) => ({ prefix: g.prefix, count: +g.count, start: +g.start, chambres: +g.chambres || 0, studios: +g.studios || 0, appartements: +g.appartements || 0 }))
      });
      location.href = `/buildings/${id}`;
    } catch (e) { formErr = e.message; busy = false; }
  }
  const pct = (b) => (b.rooms ? Math.round((b.occupied / b.rooms) * 100) : 0);
</script>

<div class="row between" style="margin-bottom:.4rem">
  <h1>Mes immeubles</h1>
  <button on:click={() => { reset(); formErr = ''; open = true; }}>Ajouter un immeuble</button>
</div>

{#if err}<div class="err">{err}</div>{:else if !data}<p class="muted">Chargement…</p>{:else}
  <p class="muted">{data.buildings.length} immeuble{data.buildings.length > 1 ? 's' : ''}. Cliquez sur un immeuble pour voir son tableau de bord détaillé : occupation, loyers encaissés, retards, locataires.</p>

  {#if !data.buildings.length}
    <div class="empty">Aucun immeuble. Ajoutez le premier pour créer ses niveaux et ses logements.</div>
  {:else}
    <div class="grid g2" style="margin-bottom:1.5rem">
      {#each data.buildings as b}
        <a class="panel bcard" href={`/buildings/${b.id}`}>
          <div class="row between" style="flex-wrap:nowrap;align-items:flex-start;gap:.5rem"><h3 style="margin:0">{b.name}</h3><span class="badge kind" style="white-space:nowrap">{KINDS[b.kind]}</span></div>
          <div class="muted small">{b.address || 'Adresse non renseignée'}</div>
          <div class="small" style="margin:.6rem 0 .4rem">{compo(b.by_type) || 'Aucun logement'}{#if b.deposit_enabled}<span class="muted">, caution demandée</span>{/if}</div>
          <div class="meter" role="img" aria-label={`${pct(b)} % des logements sont occupés`}><span style={`width:${pct(b)}%`}></span></div>
          <p class="small" style="margin:.3rem 0 .7rem">{b.occupied} logement{b.occupied > 1 ? 's' : ''} occupé{b.occupied > 1 ? 's' : ''} sur {b.rooms}</p>
          <div class="row between small">
            <span>Encaissé ce mois : <b>{fmt(b.collected_month)}</b></span>
            {#if b.late}<span class="badge retard">{b.late} retard{b.late > 1 ? 's' : ''} de paiement</span>{:else}<span class="badge occupee">Aucun retard</span>{/if}
          </div>
        </a>
      {/each}
    </div>

    <h2>Retards de paiement par immeuble</h2>
    {#if !lateBuildings.length}
      <div class="empty">Aucun retard de paiement. Tous les locataires sont à jour.</div>
    {:else}
      <div class="panel tbl"><table>
        <thead><tr><th>Immeuble</th><th>Locataires en retard</th><th>Montant dû</th><th></th></tr></thead>
        <tbody>
          {#each lateBuildings as b}
            <tr>
              <td><a href={`/buildings/${b.id}`}>{b.name}</a></td>
              <td>{b.late} locataire{b.late > 1 ? 's' : ''}</td>
              <td>{fmt(b.balance_total)}</td>
              <td><a class="btn ghost sm" href={`/buildings/${b.id}`}>Voir le détail</a></td>
            </tr>
          {/each}
        </tbody>
      </table></div>
    {/if}
  {/if}
{/if}

{#if open}

  <Modal title="Ajouter un immeuble" on:close={() => (open = false)}>
    <form on:submit|preventDefault={create}>
      <div class="field"><label for="n">Nom de l'immeuble</label><input id="n" bind:value={form.name} required /></div>
      <div class="field"><label for="a">Ville et quartier</label><input id="a" bind:value={form.address} placeholder="Bafoussam, Baleng II" /></div>
      <Switch bind:checked={form.deposit_enabled} label="Cet immeuble demande une caution aux locataires" hint="Activé : un champ « Caution » apparaît quand vous enregistrez un locataire. Désactivé : aucune caution n'est demandée ni affichée dans cet immeuble." />

      <h3>Type de logements</h3>
      <div class="seg" role="group" aria-label="Type de logements" style="margin-bottom:.8rem">
        {#each ['chambre', 'studio', 'appartement', 'mixte'] as k}
          <button type="button" class:active={kind === k} aria-pressed={kind === k} on:click={() => setKind(k)}>{k === 'mixte' ? 'Mixte' : TYPES_PLURAL[k]}</button>
        {/each}
      </div>

      <h3>Loyers</h3>
      <div class="row" style="margin-bottom:.8rem">
        {#each visible as t}
          <div style="flex:1;min-width:150px"><label for={`rent-${t}`}>{RENT_LABEL[t]} (FCFA)</label><input id={`rent-${t}`} type="number" min="0" bind:value={form[`rent_${t}`]} /></div>
        {/each}
      </div>

      <h3>Niveaux</h3>
      <p class="muted small">Exemple : préfixe A, 3 niveaux, 5 par niveau donne les niveaux A0, A1, A2 et les logements A001 à A005, A101 à A105… Ajoutez un groupe pour un niveau différent.</p>
      {#each form.groups as g, i}
        <div class="row" style="align-items:flex-end;margin-bottom:.6rem">
          <div style="width:80px"><label for={`p${i}`}>Préfixe</label><input id={`p${i}`} bind:value={g.prefix} required /></div>
          <div style="width:90px"><label for={`c${i}`}>Niveaux</label><input id={`c${i}`} type="number" min="1" bind:value={g.count} /></div>
          <div style="width:90px"><label for={`s${i}`}>Premier n°</label><input id={`s${i}`} type="number" min="0" bind:value={g.start} /></div>
          {#each visible as t}
            <div style="width:120px"><label for={`${t}${i}`}>{COUNT_LABEL[t]}</label><input id={`${t}${i}`} type="number" min="0" bind:value={g[TYPE_FIELD[t]]} /></div>
          {/each}
          {#if form.groups.length > 1}<button type="button" class="danger sm" on:click={() => rmGroup(i)}>Retirer</button>{/if}
        </div>
      {/each}
      <button type="button" class="ghost sm" on:click={addGroup}>Ajouter un groupe de niveaux</button>
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (open = false)}>Annuler</button><button disabled={busy}>Créer l'immeuble</button></div>
    </form>
  </Modal>
{/if}
