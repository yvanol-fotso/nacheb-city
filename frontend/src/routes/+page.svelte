<script>
  import { onMount } from 'svelte';
  import { api, fmt } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';

  let data = null, err = '';
  let open = false, busy = false, formErr = '';
  let form;
  const resetForm = () => (form = { name: '', address: '', groups: [{ prefix: 'A', count: 2, rooms_per_level: 5, type: 'chambre', start: 0 }] });
  resetForm();

  const load = async () => { try { data = await api.get('/api/dashboard'); } catch (e) { err = e.message; } };
  onMount(load);

  async function create() {
    formErr = ''; busy = true;
    try {
      const { id } = await api.post('/api/buildings', {
        ...form, groups: form.groups.map((g) => ({ ...g, count: +g.count, rooms_per_level: +g.rooms_per_level, start: +g.start }))
      });
      location.href = `/buildings/${id}`;
    } catch (e) { formErr = e.message; busy = false; }
  }
  const addGroup = () => (form.groups = [...form.groups, { prefix: 'AP', count: 1, rooms_per_level: 2, type: 'appartement', start: 0 }]);
  const rmGroup = (i) => (form.groups = form.groups.filter((_, k) => k !== i));
</script>

<div class="row between" style="margin-bottom:1rem">
  <h1>Tableau de bord</h1>
  <button on:click={() => { resetForm(); open = true; }}>Ajouter un immeuble</button>
</div>

{#if err}<div class="err">{err}</div>{:else if !data}<p class="muted">Chargement…</p>{:else}
  <div class="stats">
    <div class="stat"><b>{data.stats.buildings}</b>Immeubles</div>
    <div class="stat"><b>{data.stats.rooms}</b>Logements</div>
    <div class="stat"><b>{data.stats.occupied}</b>Occupés</div>
    <div class="stat"><b>{data.stats.free}</b>Libres</div>
    <div class="stat" class:alert={data.stats.late}><b>{data.stats.late}</b>En retard · {fmt(data.stats.total_balance)}</div>
  </div>

  <h2>Immeubles</h2>
  {#if !data.buildings.length}
    <div class="empty">Aucun immeuble. Ajoutez le premier pour créer ses niveaux et ses chambres.</div>
  {:else}
    <div class="grid g2" style="margin-bottom:1.5rem">
      {#each data.buildings as b}
        <a class="panel" style="text-decoration:none;color:inherit;margin:0" href={`/buildings/${b.id}`}>
          <h3>{b.name}</h3>
          <div class="muted small">{b.address || 'Adresse non renseignée'}</div>
          <p style="margin:.6rem 0 0">{b.occupied}/{b.rooms} occupés
            {#if b.late}<span class="badge retard">{b.late} en retard</span>{/if}</p>
        </a>
      {/each}
    </div>
  {/if}

  <h2>Retards de paiement</h2>
  {#if !data.late.length}
    <div class="empty">Aucun retard. Tous les occupants sont à jour.</div>
  {:else}
    <div class="panel scroll"><table>
      <thead><tr><th>Logement</th><th>Occupant</th><th>Solde dû</th><th>Mois impayés</th><th>Appeler</th></tr></thead>
      <tbody>
        {#each data.late as l}
          <tr>
            <td><a class="code" href={`/rooms/${l.room_id}`}>{l.room_code}</a> <span class="muted small">{l.building_name}</span></td>
            <td>{l.tenant_name}</td><td>{fmt(l.balance)}</td><td>{l.months_unpaid}</td>
            <td>{#if l.phone}<a href={`tel:${l.phone}`}>{l.phone}</a>{:else}—{/if}</td>
          </tr>
        {/each}
      </tbody>
    </table></div>
  {/if}
{/if}

{#if open}
  <Modal title="Ajouter un immeuble" on:close={() => (open = false)}>
    <form on:submit|preventDefault={create}>
      <div class="field"><label for="n">Nom de l'immeuble</label><input id="n" bind:value={form.name} required /></div>
      <div class="field"><label for="a">Adresse</label><input id="a" bind:value={form.address} /></div>
      <h3>Niveaux et chambres</h3>
      <p class="muted small">Exemple : préfixe A, 3 niveaux, 5 chambres → niveaux A0, A1, A2 avec les chambres A001 à A005, A101… Vous pourrez corriger ensuite.</p>
      {#each form.groups as g, i}
        <div class="row" style="align-items:flex-end;margin-bottom:.5rem">
          <div style="width:80px"><label for={`p${i}`}>Préfixe</label><input id={`p${i}`} bind:value={g.prefix} required /></div>
          <div style="width:80px"><label for={`c${i}`}>Niveaux</label><input id={`c${i}`} type="number" min="1" bind:value={g.count} /></div>
          <div style="width:90px"><label for={`r${i}`}>Chambres/niv.</label><input id={`r${i}`} type="number" min="0" bind:value={g.rooms_per_level} /></div>
          <div style="width:80px"><label for={`s${i}`}>1er niveau</label><input id={`s${i}`} type="number" min="0" bind:value={g.start} /></div>
          <div style="flex:1;min-width:120px"><label for={`t${i}`}>Type</label>
            <select id={`t${i}`} bind:value={g.type}><option value="chambre">Chambre</option><option value="studio">Studio</option><option value="appartement">Appartement</option></select></div>
          {#if form.groups.length > 1}<button type="button" class="danger sm" on:click={() => rmGroup(i)}>Retirer</button>{/if}
        </div>
      {/each}
      <button type="button" class="ghost sm" on:click={addGroup}>Ajouter un groupe de niveaux</button>
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (open = false)}>Annuler</button><button disabled={busy}>Créer l'immeuble</button></div>
    </form>
  </Modal>
{/if}
