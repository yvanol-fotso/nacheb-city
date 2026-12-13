<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, openDoc, waLink } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';
  import Breadcrumb from '$lib/Breadcrumb.svelte';
  import RelationSelect from '$lib/RelationSelect.svelte';

  const id = $page.params.id;
  let t = null, err = '', busy = false, side = 'recto', file = null, input;
  let modal = false, form = null, formErr = '';

  const load = async () => { try { t = await api.get(`/api/tenants/${id}`); } catch (e) { err = e.message; } };
  onMount(load);
  $: last = t?.occupancies?.[0];

  async function upload() {
    if (!file) return;
    err = ''; busy = true;
    try {
      const fd = new FormData(); fd.append('side', side); fd.append('file', file);
      await api.upload(`/api/tenants/${id}/documents`, fd);
      file = null; if (input) input.value = ''; await load();
    } catch (e) { err = e.message; } finally { busy = false; }
  }
  function openEdit() {
    form = { full_name: t.full_name, id_number: t.id_number, id_type: t.id_type, phone: t.phone || '', whatsapp: t.whatsapp || '', sameWa: !!t.whatsapp && t.whatsapp === t.phone, nationality: t.nationality || '',
      contacts: t.contacts.map((c) => ({ name: c.name, phone: c.phone, relation: c.relation || '' })) };
    formErr = ''; modal = true;
  }
  const addContact = () => (form.contacts = [...form.contacts, { name: '', phone: '', relation: '' }]);
  const rmContact = (i) => (form.contacts = form.contacts.filter((_, k) => k !== i));
  async function save() {
    formErr = ''; busy = true;
    try {
      await api.patch(`/api/tenants/${id}`, { ...form, whatsapp: form.sameWa ? form.phone : form.whatsapp, contacts: form.contacts.filter((c) => c.name && c.phone) });
      modal = false; await load();
    } catch (e) { formErr = e.message; } finally { busy = false; }
  }
</script>

{#if err}<div class="err">{err}</div>{/if}
{#if t}
  <Breadcrumb items={[{ label: 'Tableau de bord', href: '/' }, ...(last ? [{ label: last.building_name, href: `/buildings/${last.building_id}` }] : []), { label: t.full_name }]} />
  <div class="row between" style="margin-bottom:1rem">
    <h1>{t.full_name}</h1>
    <button class="ghost" on:click={openEdit}>Modifier la fiche</button>
  </div>
  <div class="grid g2">
    <div class="panel">
      <h2>Identité</h2>
      <div>{t.id_type} n° <span class="code">{t.id_number}</span></div>
      <div>Nationalité : {t.nationality || '—'}</div>
      <div>WhatsApp : {#if t.whatsapp}<a href={waLink(t.whatsapp, '')} target="_blank" rel="noopener">{t.whatsapp}</a>{:else}—{/if}</div>
      <div>Téléphone : {#if t.phone}<a href={`tel:${t.phone}`}>{t.phone}</a>{:else}—{/if}</div>
      <h3 style="margin-top:.8rem">Proches à joindre</h3>
      {#each t.contacts as c}<div>{c.name}{c.relation ? ` (${c.relation})` : ''}, <a href={`tel:${c.phone}`}>{c.phone}</a></div>{/each}
    </div>
    <div class="panel">
      <h2>Pièces d'identité</h2>
      {#each t.documents as d}
        <div class="row between" style="padding:.2rem 0"><span>{d.side} <span class="muted small">{d.filename}, {fdate(d.uploaded_at?.slice(0, 10))}</span></span><button class="ghost sm" on:click={() => openDoc(d.id)}>Voir</button></div>
      {:else}<div class="muted small">Aucune pièce enregistrée.</div>{/each}
      <form class="row" style="align-items:flex-end;margin-top:.7rem" on:submit|preventDefault={upload}>
        <div><label for="sd">Côté</label><select id="sd" bind:value={side}><option value="recto">Recto</option><option value="verso">Verso</option></select></div>
        <div style="flex:1;min-width:150px"><label for="fl">Fichier (image ou PDF)</label><input id="fl" bind:this={input} type="file" accept="image/jpeg,image/png,image/webp,application/pdf" on:change={(e) => (file = e.currentTarget.files[0])} /></div>
        <button class="ghost" disabled={busy || !file}>Ajouter</button>
      </form>
    </div>
  </div>
  <div class="panel scroll">
    <h2>Historique des séjours</h2>
    <table>
      <thead><tr><th>Immeuble</th><th>Logement</th><th>Entrée</th><th>Sortie</th><th>Loyer</th><th>Versé / dû</th><th>Personnes déclarées</th></tr></thead>
      <tbody>
        {#each t.occupancies as o}
          <tr><td>{o.building_name}</td><td><a class="code" href={`/rooms/${o.room_id}`}>{o.room_code}</a></td>
            <td>{fdate(o.start_date)}</td><td>{o.end_date ? fdate(o.end_date) : 'En cours'}</td><td>{fmt(o.monthly_rent)}</td>
            <td>{fmt(o.paid)} / {fmt(o.due)}</td><td>{o.co_occupants.map((c) => c.full_name).join(', ') || '—'}</td></tr>
        {/each}
      </tbody>
    </table>
  </div>
{/if}

{#if modal && form}
  <Modal title="Modifier la fiche" on:close={() => (modal = false)}>
    <form on:submit|preventDefault={save}>
      <div class="grid g2">
        <div class="field"><label for="e1">Nom complet</label><input id="e1" bind:value={form.full_name} required /></div>
        <div class="field"><label for="e2">N° de pièce</label><input id="e2" bind:value={form.id_number} required /></div>
        <div class="field"><label for="e3">Type de pièce</label><select id="e3" bind:value={form.id_type}><option>CNI</option><option>Passeport</option><option>Titre de séjour</option><option>Récépissé</option><option>Autre</option></select></div>
        <div class="field"><label for="e4">Téléphone</label><input id="e4" bind:value={form.phone} /></div>
        <div class="field"><label for="e6">WhatsApp</label><input id="e6" bind:value={form.whatsapp} disabled={form.sameWa} placeholder="Vide si pas sur WhatsApp" />
          <label style="display:flex;gap:.4rem;align-items:center;margin-top:.3rem"><input type="checkbox" style="width:auto" bind:checked={form.sameWa} /> Le téléphone est aussi sur WhatsApp</label></div>
        <div class="field"><label for="e5">Nationalité</label><input id="e5" bind:value={form.nationality} /></div>
      </div>
      <h3>Proches à joindre</h3>
      {#each form.contacts as c, i}
        <div class="row" style="margin-bottom:.4rem">
          <input style="flex:2;min-width:130px" placeholder="Nom" aria-label={`Nom du proche ${i + 1}`} bind:value={c.name} />
          <input style="flex:1;min-width:110px" placeholder="Téléphone" aria-label={`Téléphone du proche ${i + 1}`} bind:value={c.phone} />
          <RelationSelect bind:value={c.relation} label={`Lien avec le proche ${i + 1}`} />
          {#if form.contacts.length > 1}<button type="button" class="danger sm" on:click={() => rmContact(i)}>Retirer</button>{/if}
        </div>
      {/each}
      <button type="button" class="ghost sm" on:click={addContact}>Ajouter un proche</button>
      {#if formErr}<div class="err">{formErr}</div>{/if}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = false)}>Annuler</button><button disabled={busy}>Enregistrer</button></div>
    </form>
  </Modal>
{/if}
