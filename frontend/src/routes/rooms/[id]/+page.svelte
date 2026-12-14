<script>
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, today, openDoc, waLink, TYPES } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';
  import Breadcrumb from '$lib/Breadcrumb.svelte';
  import RelationSelect from '$lib/RelationSelect.svelte';

  const id = $page.params.id;
  let d = null, err = '', msg = '', busy = false, modal = null;
  let edit = { type: 'chambre', monthly_rent: 0, code: '' };
  let pay = { amount: '', paid_on: today(), period: today().slice(0, 7), method: 'Espèces', note: '' };
  let co = blankCo();
  let f = blank();
  let recto = null, verso = null;
  let existing = null, search = '', found = [], timer;
  let stay = { start_date: '', monthly_rent: 0, deposit: 0, notes: '' };
  let leave = { end_date: today(), keys_returned: true, exit_note: '', deposit_refunded: 0 };
  let settle = null;
  let refundTouched = false;
  let rent = { amount: '', effective_month: nextMonth() };
  let owner = { name: '', id_number: '', phone: '', place: '' };

  function nextMonth() {
    const n = new Date();
    const d = new Date(n.getFullYear(), n.getMonth() + 1, 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
  }
  function blankCo() { return { full_name: '', id_number: '', phone: '', relation: '' }; }
  function blank() {
    return { full_name: '', id_number: '', id_type: 'CNI', phone: '', whatsapp: '', sameWa: false, nationality: 'Camerounaise',
      c1: { name: '', phone: '', relation: '' }, c2: { name: '', phone: '', relation: '' },
      start_date: today(), monthly_rent: 0, deposit: 0, notes: '', co: [] };
  }

  async function load() {
    try {
      d = await api.get(`/api/rooms/${id}`);
      edit = { type: d.room.type, monthly_rent: d.room.monthly_rent, code: d.room.code };
      if (!f.monthly_rent) f.monthly_rent = d.room.monthly_rent;
      if (d.room.deposit_enabled && !f.deposit) f.deposit = d.room.monthly_rent;
      if (d.current && !pay.amount) pay.amount = d.current.monthly_rent;
    } catch (e) { err = e.message; }
  }
  onMount(load);

  async function run(fn, ok = '') {
    err = ''; msg = ''; busy = true;
    try { await fn(); msg = ok; await load(); return true; }
    catch (e) { err = e.message; return false; }
    finally { busy = false; }
  }
  const saveRoom = () => run(() => api.patch(`/api/rooms/${id}`, { ...edit, monthly_rent: +edit.monthly_rent }), 'Logement mis à jour.');
  async function delRoom() {
    if (!confirm('Supprimer définitivement ce logement ?')) return;
    if (await run(() => api.del(`/api/rooms/${id}`))) goto(`/buildings/${d.room.building_id}`);
  }
  const addPay = () => run(async () => { await api.post(`/api/occupancies/${d.current.id}/payments`, { ...pay, amount: +pay.amount, period: pay.period || null }); pay.note = ''; }, 'Versement enregistré.');
  const delPay = (p) => confirm('Supprimer ce versement ?') && run(() => api.del(`/api/payments/${p}`));
  const addCo = () => run(async () => { await api.post(`/api/occupancies/${d.current.id}/co-occupants`, co); co = blankCo(); }, 'Personne déclarée.');
  const delCo = (c) => confirm('Retirer cette personne ?') && run(() => api.del(`/api/co-occupants/${c}`));

  function openStay() {
    const o = d.current;
    stay = { start_date: o.start_date, monthly_rent: o.monthly_rent, deposit: o.deposit, notes: o.notes || '' };
    modal = 'stay';
  }
  async function saveStay() {
    if (await run(() => api.patch(`/api/occupancies/${d.current.id}`, { ...stay, monthly_rent: +stay.monthly_rent, deposit: +stay.deposit }), 'Séjour mis à jour.')) modal = null;
  }
  function openRent() {
    rent = { amount: d.current.monthly_rent, effective_month: nextMonth() };
    modal = 'rent';
  }
  async function saveRent() {
    const ok = await run(() => api.post(`/api/occupancies/${d.current.id}/rent-changes`, { amount: +rent.amount, effective_month: rent.effective_month }), 'Nouveau loyer enregistré.');
    if (ok) modal = null;
  }
  const delRent = (c) => confirm('Supprimer ce changement de loyer ?') && run(() => api.del(`/api/rent-changes/${c}`));
  function openContract() {
    const ow = d.room.owner || {};
    owner = { name: ow.name || '', id_number: ow.id_number || '', phone: ow.phone || '', place: (d.room.address || '').split(',')[0].trim() };
    modal = 'contract';
  }
  async function makeContract() {
    const ow = d.room.owner || {};
    err = ''; busy = true;
    try {
      if (owner.name !== (ow.name || '') || owner.id_number !== (ow.id_number || '') || owner.phone !== (ow.phone || '')) {
        await api.patch(`/api/buildings/${d.room.building_id}`, { owner_name: owner.name, owner_id: owner.id_number, owner_phone: owner.phone });
      }
      goto(`/contracts/${d.current.id}?place=${encodeURIComponent(owner.place)}`);
    } catch (e) { err = e.message; busy = false; }
  }
  async function loadSettle() {
    try {
      settle = await api.get(`/api/occupancies/${d.current.id}/settlement?end_date=${leave.end_date}`);
      if (settle.deposit && !refundTouched) leave.deposit_refunded = suggested(settle);
    } catch (e) { err = e.message; }
  }
  const suggested = (s) => Math.max(0, s.deposit - Math.max(0, s.balance));
  async function openLeave() {
    refundTouched = false;
    leave = { end_date: today(), keys_returned: true, exit_note: '', deposit_refunded: 0 };
    settle = null; modal = 'leave';
    await loadSettle();
  }
  async function confirmLeave() {
    if (await run(() => api.post(`/api/occupancies/${d.current.id}/checkout`, { ...leave, deposit_refunded: +leave.deposit_refunded || 0 }), "Le logement est libéré. L'historique est conservé.")) modal = null;
  }
  const reopen = (o) => confirm(`Annuler le départ de ${o.tenant.full_name} et le remettre comme occupant actuel ?`) && run(() => api.post(`/api/occupancies/${o.id}/reopen`), 'Départ annulé.');

  function doSearch() {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      found = search.trim().length < 2 ? [] : (await api.get(`/api/tenants?q=${encodeURIComponent(search.trim())}`)).slice(0, 6);
    }, 250);
  }
  const pick = (t) => { existing = t; found = []; search = ''; };

  function checkIn() {
    run(async () => {
      const common = { start_date: f.start_date, monthly_rent: +f.monthly_rent, deposit: d.room.deposit_enabled ? +f.deposit || 0 : 0, notes: f.notes || null, co_occupants: f.co.filter((c) => c.full_name) };
      const body = existing
        ? { ...common, tenant_id: existing.id }
        : { ...common, tenant: { full_name: f.full_name, id_number: f.id_number, id_type: f.id_type, phone: f.phone || null, whatsapp: (f.sameWa ? f.phone : f.whatsapp) || null, nationality: f.nationality, contacts: [f.c1, f.c2].filter((c) => c.name && c.phone) } };
      const res = await api.post(`/api/rooms/${id}/occupancies`, body);
      for (const [side, file] of [['recto', recto], ['verso', verso]]) {
        if (!file) continue;
        const fd = new FormData(); fd.append('side', side); fd.append('file', file);
        await api.upload(`/api/tenants/${res.tenant_id}/documents`, fd);
      }
      f = blank(); recto = verso = null; existing = null;
    }, 'Occupant enregistré.');
  }
  const addFormCo = () => (f.co = [...f.co, blankCo()]);
  const rmFormCo = (i) => (f.co = f.co.filter((_, k) => k !== i));
</script>

{#if d}
  <Breadcrumb items={[{ label: 'Tableau de bord', href: '/' }, { label: d.room.building_name, href: `/buildings/${d.room.building_id}` }, { label: d.room.code }]} />
{/if}
{#if err}<div class="err">{err}</div>{/if}
{#if msg}<div class="ok">{msg}</div>{/if}

{#if !d}{#if !err}<p class="muted">Chargement…</p>{/if}{:else}
  <div class="row between">
    <h1><span class="code">{d.room.code}</span> <span class="muted" style="font-weight:400">{TYPES[d.room.type]}, niveau {d.room.level_code}</span></h1>
    <span class={`badge ${d.current ? (d.current.balance > 0 ? 'retard' : 'occupee') : 'libre'}`}>{d.current ? (d.current.balance > 0 ? 'En retard' : 'Occupé') : 'Libre'}</span>
  </div>

  <form class="panel row" style="align-items:flex-end" on:submit|preventDefault={saveRoom}>
    <div style="width:110px"><label for="ec">Code</label><input id="ec" bind:value={edit.code} required /></div>
    <div><label for="et">Type</label><select id="et" bind:value={edit.type}><option value="chambre">Chambre</option><option value="studio">Studio</option><option value="appartement">Appartement</option></select></div>
    <div style="width:150px"><label for="er">Loyer mensuel (FCFA)</label><input id="er" type="number" min="0" bind:value={edit.monthly_rent} /></div>
    <button class="ghost" disabled={busy}>Enregistrer</button>
    {#if d.room.can_delete}<button type="button" class="danger" on:click={delRoom} disabled={busy}>Supprimer le logement</button>{/if}
  </form>

  {#if d.current}
    {@const o = d.current}
    <div class="panel">
      <div class="row between"><h2>Occupant actuel</h2>
        <div class="row"><button class="ghost" on:click={openContract}>Contrat de bail</button><button class="ghost" on:click={openRent}>Changer le loyer</button><button class="ghost" on:click={openStay}>Modifier le séjour</button><button class="danger" on:click={openLeave}>Libérer le logement</button></div></div>
      <div class="grid g2">
        <div>
          <h3><a href={`/tenants/${o.tenant.id}`}>{o.tenant.full_name}</a></h3>
          <div class="small muted">{o.tenant.id_type} n° <span class="code">{o.tenant.id_number}</span></div>
          <div>Tél. : {#if o.tenant.phone}<a href={`tel:${o.tenant.phone}`}>{o.tenant.phone}</a>{:else}—{/if}</div>
          <div>WhatsApp : {#if o.tenant.whatsapp}<a href={waLink(o.tenant.whatsapp, '')} target="_blank" rel="noopener">{o.tenant.whatsapp}</a>{:else}—{/if}</div>
          <div>Entrée le {fdate(o.start_date)}, loyer actuel {fmt(o.monthly_rent)}{#if o.rent_changes.length} <span class="muted small">(à l'entrée : {fmt(o.initial_rent)})</span>{/if}</div>
          {#if d.room.deposit_enabled || o.deposit}<div class="small muted">Caution : {o.deposit ? fmt(o.deposit) : 'aucune'}</div>{/if}
          {#if o.notes}<div class="small muted">{o.notes}</div>{/if}
          <div style="margin-top:.5rem">
            {#each o.tenant.documents.filter((x, i, a) => a.findIndex((y) => y.side === x.side) === i) as doc}
              <button class="ghost sm" on:click={() => openDoc(doc.id)}>Voir la pièce ({doc.side})</button>{' '}
            {:else}<span class="small muted">Aucune pièce d'identité enregistrée.</span>{/each}
          </div>
        </div>
        <div>
          <h3>Proches à joindre</h3>
          {#each o.tenant.contacts as c}<div>{c.name}{c.relation ? ` (${c.relation})` : ''}, <a href={`tel:${c.phone}`}>{c.phone}</a></div>{/each}
        </div>
      </div>
    </div>

    <div class="panel">
      <h2>Personnes déclarées dans le logement</h2>
      <p class="muted small">Toute personne qui vit dans le logement doit être déclarée. Le locataire principal ({o.tenant.full_name}) est compté à part.</p>
      {#each o.co_occupants as c}
        <div class="row between" style="border-bottom:1px solid var(--line);padding:.3rem 0">
          <span>{c.full_name}{c.relation ? ` (${c.relation})` : ''}{c.phone ? `, ${c.phone}` : ''}{c.id_number ? `, pièce ${c.id_number}` : ''}</span>
          <button class="danger sm" on:click={() => delCo(c.id)}>Retirer</button>
        </div>
      {:else}<div class="muted small">Aucune autre personne déclarée.</div>{/each}
      <form class="row" style="align-items:flex-end;margin-top:.7rem" on:submit|preventDefault={addCo}>
        <div style="flex:2;min-width:150px"><label for="cn">Nom complet</label><input id="cn" bind:value={co.full_name} required /></div>
        <div style="flex:1;min-width:170px"><span class="small muted" style="display:block;margin-bottom:.2rem">Lien</span><RelationSelect bind:value={co.relation} label="Lien avec le locataire" /></div>
        <div style="flex:1;min-width:110px"><label for="cp">Téléphone</label><input id="cp" bind:value={co.phone} /></div>
        <div style="flex:1;min-width:110px"><label for="ci">N° pièce</label><input id="ci" bind:value={co.id_number} /></div>
        <button class="ghost" disabled={busy}>Déclarer</button>
      </form>
    </div>

    <div class="panel">
      <div class="row between"><h2>Versements</h2>
        <div class="row"><span>Dû : {fmt(o.due)} ({o.months} mois)</span><span>Versé : {fmt(o.paid)}</span>
          <span class={`badge ${o.balance > 0 ? 'retard' : 'occupee'}`}>{o.balance > 0 ? `Reste ${fmt(o.balance)}` : o.balance < 0 ? `Avance ${fmt(-o.balance)}` : 'À jour'}</span></div></div>
      <form class="row" style="align-items:flex-end;margin:.7rem 0" on:submit|preventDefault={addPay}>
        <div style="width:130px"><label for="pa">Montant</label><input id="pa" type="number" min="1" bind:value={pay.amount} required /></div>
        <div><label for="pd">Date</label><input id="pd" type="date" bind:value={pay.paid_on} required /></div>
        <div><label for="pp">Mois concerné</label><input id="pp" type="month" bind:value={pay.period} /></div>
        <div><label for="pm">Moyen</label><select id="pm" bind:value={pay.method}><option>Espèces</option><option>Mobile Money</option><option>Virement</option><option>Autre</option></select></div>
        <div style="flex:1;min-width:120px"><label for="pn">Note</label><input id="pn" bind:value={pay.note} /></div>
        <button disabled={busy}>Enregistrer le versement</button>
      </form>
      <div class="scroll"><table>
        <thead><tr><th>Date</th><th>Mois</th><th>Montant</th><th>Moyen</th><th>Note</th><th></th></tr></thead>
        <tbody>
          {#each o.payments as p}
            <tr><td>{fdate(p.paid_on)}</td><td>{p.period || '—'}</td><td>{fmt(p.amount)}</td><td>{p.method || ''}</td><td>{p.note || ''}{#if p.recorded_by}<div class="small muted">par {p.recorded_by}</div>{/if}</td>
              <td><a class="btn ghost sm" href={`/receipts/${p.id}`}>Reçu</a> <button class="danger sm" on:click={() => delPay(p.id)}>Supprimer</button></td></tr>
          {:else}<tr><td colspan="6" class="muted">Aucun versement enregistré.</td></tr>{/each}
        </tbody>
      </table></div>
    </div>
  {:else}
    {#if d.history.length}
      {@const last = d.history[0]}
      <div class="panel row between">
        <span>Dernier départ : <b>{last.tenant.full_name}</b>, le {fdate(last.end_date)}. Un départ enregistré par erreur peut être annulé.</span>
        <button class="ghost" on:click={() => reopen(last)} disabled={busy}>Annuler ce départ</button>
      </div>
    {/if}
    <form class="panel" on:submit|preventDefault={checkIn}>
      <h2>Enregistrer un nouvel occupant</h2>
      <div class="field">
        <label for="sq">Locataire déjà enregistré ? Cherchez-le par nom, n° de pièce ou téléphone</label>
        <input id="sq" bind:value={search} on:input={doSearch} autocomplete="off" />
        {#if found.length}
          <ul class="picks">{#each found as t}<li><button type="button" class="ghost sm" on:click={() => pick(t)}>{t.full_name}, pièce {t.id_number}</button></li>{/each}</ul>
        {/if}
      </div>
      {#if existing}
        <div class="ok">Locataire sélectionné : <b>{existing.full_name}</b> (pièce {existing.id_number}). Son historique est conservé.
          <button type="button" class="ghost sm" on:click={() => (existing = null)}>Changer</button></div>
      {:else}
        <div class="grid g2">
          <div class="field"><label for="fn">Nom complet</label><input id="fn" bind:value={f.full_name} required /></div>
          <div class="field"><label for="fi">N° de pièce d'identité</label><input id="fi" bind:value={f.id_number} required /></div>
          <div class="field"><label for="ft">Type de pièce</label><select id="ft" bind:value={f.id_type}><option>CNI</option><option>Passeport</option><option>Titre de séjour</option><option>Récépissé</option><option>Autre</option></select></div>
          <div class="field"><label for="fp">Téléphone</label><input id="fp" bind:value={f.phone} /></div>
          <div class="field"><label for="fw">WhatsApp</label><input id="fw" bind:value={f.whatsapp} disabled={f.sameWa} placeholder="Vide si pas sur WhatsApp" />
            <label style="display:flex;gap:.4rem;align-items:center;margin-top:.3rem"><input type="checkbox" style="width:auto" bind:checked={f.sameWa} /> Le téléphone est aussi sur WhatsApp</label></div>
          <div class="field"><label for="fa">Nationalité</label><input id="fa" bind:value={f.nationality} /></div>
        </div>
      {/if}
      <div class="grid g2">
        <div class="field"><label for="fd">Date d'entrée</label><input id="fd" type="date" bind:value={f.start_date} required /></div>
        <div class="field"><label for="fr">Loyer mensuel (FCFA)</label><input id="fr" type="number" min="0" bind:value={f.monthly_rent} required /></div>
        {#if d.room.deposit_enabled}<div class="field"><label for="fc">Caution (FCFA)</label><input id="fc" type="number" min="0" bind:value={f.deposit} /></div>{/if}
      </div>
      {#if !existing}
        <h3>Proches à joindre (au moins un)</h3>
        {#each [f.c1, f.c2] as c, i}
          <div class="row" style="margin-bottom:.4rem">
            <input style="flex:2;min-width:140px" placeholder="Nom du proche" aria-label={`Nom du proche ${i + 1}`} bind:value={c.name} required={i === 0} />
            <input style="flex:1;min-width:110px" placeholder="Téléphone" aria-label={`Téléphone du proche ${i + 1}`} bind:value={c.phone} required={i === 0} />
            <RelationSelect bind:value={c.relation} label={`Lien avec le proche ${i + 1}`} />
          </div>
        {/each}
      {/if}
      <h3 style="margin-top:1rem">Personnes qui vivront avec lui</h3>
      {#each f.co as c, i}
        <div class="row" style="margin-bottom:.4rem">
          <input style="flex:2;min-width:140px" placeholder="Nom complet" aria-label="Nom de la personne" bind:value={c.full_name} />
          <RelationSelect bind:value={c.relation} label="Lien avec le locataire" />
          <input style="flex:1;min-width:110px" placeholder="Téléphone" aria-label="Téléphone" bind:value={c.phone} />
          <button type="button" class="danger sm" on:click={() => rmFormCo(i)}>Retirer</button>
        </div>
      {/each}
      <button type="button" class="ghost sm" on:click={addFormCo}>Déclarer une personne</button>
      <h3 style="margin-top:1rem">Pièce d'identité</h3>
      <div class="grid g2">
        <div class="field"><label for="rv">Recto (image ou PDF)</label><input id="rv" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" on:change={(e) => (recto = e.currentTarget.files[0])} /></div>
        <div class="field"><label for="vv">Verso (image ou PDF)</label><input id="vv" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" on:change={(e) => (verso = e.currentTarget.files[0])} /></div>
      </div>
      <div class="field"><label for="nt">Notes</label><textarea id="nt" rows="2" bind:value={f.notes}></textarea></div>
      <div class="actions"><button disabled={busy}>Enregistrer l'occupant</button></div>
    </form>
  {/if}

  <div class="panel">
    <h2>Historique des occupants</h2>
    <div class="scroll"><table>
      <thead><tr><th>Occupant</th><th>Entrée</th><th>Sortie</th><th>Clés</th><th>Versé / dû</th><th>Solde</th></tr></thead>
      <tbody>
        {#each d.history as h}
          <tr>
            <td><a href={`/tenants/${h.tenant.id}`}>{h.tenant.full_name}</a>{#if h.exit_note}<div class="small muted">{h.exit_note}</div>{/if}</td>
            <td>{fdate(h.start_date)}</td><td>{fdate(h.end_date)}</td><td>{h.keys_returned ? 'Remises' : 'Non notées'}{#if h.deposit}<div class="small muted">Caution rendue : {fmt(h.deposit_refunded)} / {fmt(h.deposit)}</div>{/if}</td>
            <td>{fmt(h.paid)} / {fmt(h.due)}</td><td>{h.balance > 0 ? fmt(h.balance) + ' impayés' : 'Soldé'}</td>
          </tr>
        {:else}<tr><td colspan="6" class="muted">Aucun ancien occupant.</td></tr>{/each}
      </tbody>
    </table></div>
  </div>
{/if}

{#if modal === 'stay'}
  <Modal title="Modifier le séjour" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={saveStay}>
      <div class="grid g2">
        <div class="field"><label for="s1">Date d'entrée</label><input id="s1" type="date" bind:value={stay.start_date} required /></div>
        <div class="field"><label for="s2">Loyer à l'entrée, pour corriger une erreur (FCFA)</label><input id="s2" type="number" min="0" bind:value={stay.monthly_rent} required /></div>
        {#if d.room.deposit_enabled}<div class="field"><label for="s3">Caution (FCFA)</label><input id="s3" type="number" min="0" bind:value={stay.deposit} /></div>{/if}
      </div>
      <div class="field"><label for="s4">Notes</label><textarea id="s4" rows="2" bind:value={stay.notes}></textarea></div>
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Enregistrer</button></div>
    </form>
  </Modal>
{/if}

{#if modal === 'leave' && d.current}
  <Modal title="Libérer le logement" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={confirmLeave}>
      <p>Départ de <b>{d.current.tenant.full_name}</b>, logement <span class="code">{d.room.code}</span>.</p>
      <div class="field"><label for="l1">Date de départ</label><input id="l1" type="date" bind:value={leave.end_date} min={d.current.start_date} on:change={loadSettle} required /></div>
      {#if settle}
        <div class="panel" style="background:var(--bg)">
          <div>Loyers dus jusqu'au départ : <b>{fmt(settle.due)}</b> ({settle.months} mois)</div>
          <div>Déjà versé : <b>{fmt(settle.paid)}</b></div>
          <div>
            {#if settle.balance > 0}<span class="badge retard">Reste à payer : {fmt(settle.balance)}</span>
            {:else if settle.balance < 0}<span class="badge occupee">Trop-perçu : {fmt(-settle.balance)}</span>
            {:else}<span class="badge occupee">Compte soldé</span>{/if}
          </div>
          {#if settle.deposit}<div class="small muted" style="margin-top:.4rem">Caution versée : {fmt(settle.deposit)}. Montant conseillé à restituer : <b>{fmt(suggested(settle))}</b> (la caution moins les loyers impayés).</div>{/if}
          <div class="small muted" style="margin-top:.4rem">Chaque mois commencé est compté en entier.</div>
        </div>
      {/if}
      {#if settle?.deposit}<div class="field"><label for="l3">Caution restituée (FCFA)</label><input id="l3" type="number" min="0" max={settle.deposit} bind:value={leave.deposit_refunded} on:input={() => (refundTouched = true)} /></div>{/if}
      <label style="display:flex;gap:.5rem;align-items:center;color:var(--ink);font-size:1rem"><input type="checkbox" style="width:auto" bind:checked={leave.keys_returned} /> Les clés ont été remises</label>
      <div class="field" style="margin-top:.7rem"><label for="l2">Motif, état des lieux (facultatif)</label><textarea id="l2" rows="2" bind:value={leave.exit_note}></textarea></div>
      <p class="muted small">Le logement redevient libre. L'historique de cet occupant reste consultable.</p>
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button class="danger" disabled={busy}>Libérer le logement</button></div>
    </form>
  </Modal>
{/if}

{#if modal === 'rent' && d.current}
  <Modal title="Changer le loyer" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={saveRent}>
      <p class="muted small">Le nouveau loyer s'applique à partir du mois choisi. Les mois déjà passés gardent leur ancien loyer.</p>
      <div class="grid g2">
        <div class="field"><label for="r1">Nouveau loyer mensuel (FCFA)</label><input id="r1" type="number" min="1" bind:value={rent.amount} required /></div>
        <div class="field"><label for="r2">À partir du mois de</label><input id="r2" type="month" bind:value={rent.effective_month} required /></div>
      </div>
      <h3>Historique du loyer</h3>
      <div>Depuis l'entrée ({fdate(d.current.start_date)}) : {fmt(d.current.initial_rent)}</div>
      {#each d.current.rent_changes as c}
        <div class="row between" style="padding:.2rem 0"><span>À partir de {c.effective_month} : {fmt(c.amount)}</span><button type="button" class="danger sm" on:click={() => delRent(c.id)}>Supprimer</button></div>
      {/each}
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Fermer</button><button disabled={busy}>Enregistrer le nouveau loyer</button></div>
    </form>
  </Modal>
{/if}

{#if modal === 'contract' && d.current}
  <Modal title="Contrat de bail" on:close={() => (modal = null)}>
    <form on:submit|preventDefault={makeContract}>
      <p class="muted small">Les informations du locataire et du logement sont déjà connues. Indiquez celles du bailleur : elles sont retenues pour cet immeuble.</p>
      <div class="field"><label for="o1">Nom du bailleur</label><input id="o1" bind:value={owner.name} required /></div>
      <div class="grid g2">
        <div class="field"><label for="o2">N° de pièce d'identité du bailleur</label><input id="o2" bind:value={owner.id_number} /></div>
        <div class="field"><label for="o3">Téléphone du bailleur</label><input id="o3" bind:value={owner.phone} /></div>
      </div>
      <div class="field"><label for="o4">Lieu de signature</label><input id="o4" bind:value={owner.place} required /></div>
      <div class="actions"><button type="button" class="ghost" on:click={() => (modal = null)}>Annuler</button><button disabled={busy}>Générer le contrat</button></div>
    </form>
  </Modal>
{/if}
