<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, TYPES, STATUS } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';

  const id = $page.params.id;
  let b = null, err = '', modal = null, busy = false, formErr = '';
  let lv = { code: '', rooms_count: 0, type: 'chambre' };
  let rm = { levelId: 0, code: '', type: 'chambre', monthly_rent: 0 };

  const load = async () => { try { b = await api.get(`/api/buildings/${id}`); } catch (e) { err = e.message; } };
  onMount(load);

  async function run(fn) {
    formErr = ''; busy = true;
    try { await fn(); modal = null; await load(); } catch (e) { formErr = e.message; } finally { busy = false; }
  }
  const addLevel = () => run(() => api.post(`/api/buildings/${id}/levels`, { ...lv, rooms_count: +lv.rooms_count }));
  const addRoom = () => run(() => api.post(`/api/levels/${rm.levelId}/rooms`, { code: rm.code || null, type: rm.type, monthly_rent: +rm.monthly_rent }));
  const openRoom = (l) => { rm = { levelId: l.id, code: '', type: 'chambre', monthly_rent: 0 }; formErr = ''; modal = 'room'; };
  async function delLevel(l) {
    if (!confirm(`Supprimer le niveau ${l.code} et ses chambres ?`)) return;
    try { await api.del(`/api/levels/${l.id}`); await load(); } catch (e) { alert(e.message); }
  }
</script>

<p class="small"><a href="/">← Tableau de bord</a></p>
{#if err}<div class="err">{err}</div>{:else if !b}<p class="muted">Chargement…</p>{:else}
  <div class="row between" style="margin-bottom:1rem">
    <div><h1>{b.name}</h1><div class="muted">{b.address || ''}</div></div>
    <button on:click={() => { lv = { code: '', rooms_count: 0, type: 'chambre' }; formErr = ''; modal = 'level'; }}>Ajouter un niveau</button>
  </div>

  {#if !b.levels.length}<div class="empty">Aucun niveau. Ajoutez-en un pour commencer.</div>{/if}
  {#each b.levels as l}
    <section class="level">
      <div class="level-head">
        <h2 class="code">{l.code}</h2>
        <span class="muted small">{l.rooms.length} logement(s)</span>
        <button class="ghost sm" on:click={() => openRoom(l)}>Ajouter une chambre</button>
        <button class="danger sm" on:click={() => delLevel(l)}>Supprimer le niveau</button>
      </div>
      <div class="tiles">
        {#each l.rooms as r}
          <a class={`tile ${r.status}`} href={`/rooms/${r.id}`}>
            <div class="row between"><span class="code">{r.code}</span><span class={`badge ${r.status}`}>{STATUS[r.status]}</span></div>
            <div class="who">{r.occupant || TYPES[r.type]}</div>
            {#if r.status !== 'libre'}<div class="small muted">{r.people} pers.{#if r.balance > 0} · dû {fmt(r.balance)}{/if}</div>{/if}
          </a>
        {/each}
      </div>
    </section>
  {/each}
{/if}

{#if modal === 'level'}
  <Modal title="Ajouter un niveau" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={addLevel}>
      <div class="field"><label for="lc">Code du niveau (ex. A2, B0, AP1)</label><input id="lc" bind:value={lv.code} required /></div>
      <div class="field"><label for="lr">Nombre de chambres à créer</label><input id="lr" type="number" min="0" bind:value={lv.rooms_count} /></div>
      <div class="field"><label for="lt">Type</label><select id="lt" bind:value={lv.type}><option value="chambre">Chambre</option><option value="studio">Studio</option><option value="appartement">Appartement</option></select></div>
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Ajouter le niveau</button></div>
    </form>
  </Modal>
{/if}
{#if modal === 'room'}
  <Modal title="Ajouter une chambre" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={addRoom}>
      <div class="field"><label for="rc">Code (laissez vide pour le prochain numéro libre)</label><input id="rc" bind:value={rm.code} placeholder="ex. B007" /></div>
      <div class="field"><label for="rt">Type</label><select id="rt" bind:value={rm.type}><option value="chambre">Chambre</option><option value="studio">Studio</option><option value="appartement">Appartement</option></select></div>
      <div class="field"><label for="rr">Loyer mensuel (FCFA)</label><input id="rr" type="number" min="0" bind:value={rm.monthly_rent} /></div>
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Ajouter la chambre</button></div>
    </form>
  </Modal>
{/if}
