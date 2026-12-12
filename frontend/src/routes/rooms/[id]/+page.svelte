<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, today, openDoc, TYPES } from '$lib/api.js';

  const id = $page.params.id;
  let d = null, err = '', busy = false, msg = '';
  let edit = { type: 'chambre', monthly_rent: 0, code: '' };
  let pay = { amount: '', paid_on: today(), period: today().slice(0, 7), method: 'Espèces', note: '' };
  let co = { full_name: '', id_number: '', phone: '', relation: '' };
  let out = today();
  let f = blank();
  let recto = null, verso = null;

  function blank() {
    return { full_name: '', id_number: '', id_type: 'CNI', phone: '', nationality: 'Camerounaise',
      c1: { name: '', phone: '', relation: '' }, c2: { name: '', phone: '', relation: '' },
      start_date: today(), monthly_rent: 0, deposit: 0, notes: '', co: [] };
  }

  async function load() {
    try {
      d = await api.get(`/api/rooms/${id}`);
      edit = { type: d.room.type, monthly_rent: d.room.monthly_rent, code: d.room.code };
      if (!f.monthly_rent) f.monthly_rent = d.room.monthly_rent;
      if (d.current && !pay.amount) pay.amount = d.current.monthly_rent;
    } catch (e) { err = e.message; }
  }
  onMount(load);

  async function run(fn, ok = '') {
    err = ''; msg = ''; busy = true;
    try { await fn(); msg = ok; await load(); } catch (e) { err = e.message; } finally { busy = false; }
  }
  const saveRoom = () => run(() => api.patch(`/api/rooms/${id}`, { ...edit, monthly_rent: +edit.monthly_rent }), 'Logement mis à jour.');
  const addPay = () => run(async () => { await api.post(`/api/occupancies/${d.current.id}/payments`, { ...pay, amount: +pay.amount, period: pay.period || null }); pay.note = ''; }, 'Versement enregistré.');
  const delPay = (p) => confirm('Supprimer ce versement ?') && run(() => api.del(`/api/payments/${p}`));
  const addCo = () => run(async () => { await api.post(`/api/occupancies/${d.current.id}/co-occupants`, co); co = { full_name: '', id_number: '', phone: '', relation: '' }; }, 'Personne déclarée.');
  const delCo = (c) => confirm('Retirer cette personne ?') && run(() => api.del(`/api/co-occupants/${c}`));
  const checkout = () => confirm("Enregistrer le départ de l'occupant ? Son historique est conservé.") && run(() => api.post(`/api/occupancies/${d.current.id}/checkout`, { end_date: out }), 'Départ enregistré.');

  function checkIn() {
    run(async () => {
      const contacts = [f.c1, f.c2].filter((c) => c.name && c.phone);
      const res = await api.post(`/api/rooms/${id}/occupancies`, {
        tenant: { full_name: f.full_name, id_number: f.id_number, id_type: f.id_type, phone: f.phone || null, nationality: f.nationality, contacts },
        start_date: f.start_date, monthly_rent: +f.monthly_rent, deposit: +f.deposit, notes: f.notes || null,
        co_occupants: f.co.filter((c) => c.full_name)
      });
      for (const [side, file] of [['recto', recto], ['verso', verso]]) {
        if (!file) continue;
        const fd = new FormData(); fd.append('side', side); fd.append('file', file);
        await api.upload(`/api/tenants/${res.tenant_id}/documents`, fd);
      }
      f = blank(); recto = verso = null;
    }, 'Occupant enregistré.');
  }
  const addFormCo = () => (f.co = [...f.co, { full_name: '', id_number: '', phone: '', relation: '' }]);
  const rmFormCo = (i) => (f.co = f.co.filter((_, k) => k !== i));
</script>

{#if d}<p class="small"><a href={`/buildings/${d.room.building_id}`}>← {d.room.building_name}</a></p>{/if}
{#if err}<div class="err">{err}</div>{/if}
{#if msg}<div class="err" style="background:var(--ok-bg);color:var(--ok)">{msg}</div>{/if}

{#if !d}{#if !err}<p class="muted">Chargement…</p>{/if}{:else}
  <div class="row between">
    <h1><span class="code">{d.room.code}</span> <span class="muted" style="font-weight:400">· {TYPES[d.room.type]}, niveau {d.room.level_code}</span></h1>
    <span class={`badge ${d.current ? (d.current.balance > 0 ? 'retard' : 'occupee') : 'libre'}`}>{d.current ? (d.current.balance > 0 ? 'En retard' : 'Occupée') : 'Libre'}</span>
  </div>

  <form class="panel row" style="align-items:flex-end" on:submit|preventDefault={saveRoom}>
    <div style="width:110px"><label for="ec">Code</label><input id="ec" bind:value={edit.code} required /></div>
    <div><label for="et">Type</label><select id="et" bind:value={edit.type}><option value="chambre">Chambre</option><option value="studio">Studio</option><option value="appartement">Appartement</option></select></div>
    <div style="width:150px"><label for="er">Loyer mensuel (FCFA)</label><input id="er" type="number" min="0" bind:value={edit.monthly_rent} /></div>
    <button class="ghost" disabled={busy}>Enregistrer</button>
  </form>

  {#if d.current}
    {@const o = d.current}
    <div class="panel">
      <div class="row between"><h2>Occupant actuel</h2>
        <div class="row"><input type="date" bind:value={out} style="width:auto" aria-label="Date de départ" /><button class="danger" on:click={checkout} disabled={busy}>Enregistrer le départ</button></div></div>
      <div class="grid g2">
        <div>
          <h3><a href={`/tenants/${o.tenant.id}`}>{o.tenant.full_name}</a></h3>
          <div class="small muted">{o.tenant.id_type} n° <span class="code">{o.tenant.id_number}</span></div>
          <div>Tél. : {#if o.tenant.phone}<a href={`tel:${o.tenant.phone}`}>{o.tenant.phone}</a>{:else}—{/if}</div>
          <div>Entrée le {fdate(o.start_date)} · loyer {fmt(o.monthly_rent)}</div>
          {#if o.deposit}<div class="small muted">Caution : {fmt(o.deposit)}</div>{/if}
          <div style="margin-top:.5rem">
            {#each o.tenant.documents.filter((x, i, a) => a.findIndex((y) => y.side === x.side) === i) as doc}
              <button class="ghost sm" on:click={() => openDoc(doc.id)}>Voir la pièce ({doc.side})</button>{' '}
            {:else}<span class="small muted">Aucune pièce d'identité enregistrée.</span>{/each}
          </div>
        </div>
        <div>
          <h3>Proches à joindre</h3>
          {#each o.tenant.contacts as c}<div>{c.name}{c.relation ? ` (${c.relation})` : ''} · <a href={`tel:${c.phone}`}>{c.phone}</a></div>{/each}
        </div>
      </div>
    </div>

    <div class="panel">
      <h2>Personnes déclarées dans le logement</h2>
      <p class="muted small">Toute personne qui vit dans la chambre doit être déclarée. Le locataire principal ({o.tenant.full_name}) est compté à part.</p>
      {#each o.co_occupants as c}
        <div class="row between" style="border-bottom:1px solid var(--line);padding:.3rem 0">
          <span>{c.full_name}{c.relation ? ` (${c.relation})` : ''}{c.phone ? ` · ${c.phone}` : ''}{c.id_number ? ` · pièce ${c.id_number}` : ''}</span>
          <button class="danger sm" on:click={() => delCo(c.id)}>Retirer</button>
        </div>
      {:else}<div class="muted small">Aucune autre personne déclarée.</div>{/each}
      <form class="row" style="align-items:flex-end;margin-top:.7rem" on:submit|preventDefault={addCo}>
        <div style="flex:2;min-width:150px"><label for="cn">Nom complet</label><input id="cn" bind:value={co.full_name} required /></div>
        <div style="flex:1;min-width:100px"><label for="cr">Lien</label><input id="cr" bind:value={co.relation} placeholder="Épouse, ami…" /></div>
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
            <tr><td>{fdate(p.paid_on)}</td><td>{p.period || '—'}</td><td>{fmt(p.amount)}</td><td>{p.method || ''}</td><td>{p.note || ''}</td>
              <td><button class="danger sm" on:click={() => delPay(p.id)}>Supprimer</button></td></tr>
          {:else}<tr><td colspan="6" class="muted">Aucun versement enregistré.</td></tr>{/each}
        </tbody>
      </table></div>
    </div>
  {:else}
    <form class="panel" on:submit|preventDefault={checkIn}>
      <h2>Enregistrer un nouvel occupant</h2>
      <p class="muted small">Si la personne est déjà connue (même n° de pièce), son historique est conservé.</p>
      <div class="grid g2">
        <div class="field"><label for="fn">Nom complet</label><input id="fn" bind:value={f.full_name} required /></div>
        <div class="field"><label for="fi">N° de pièce d'identité</label><input id="fi" bind:value={f.id_number} required /></div>
        <div class="field"><label for="ft">Type de pièce</label><select id="ft" bind:value={f.id_type}><option>CNI</option><option>Passeport</option><option>Titre de séjour</option><option>Récépissé</option><option>Autre</option></select></div>
        <div class="field"><label for="fp">Téléphone</label><input id="fp" bind:value={f.phone} /></div>
        <div class="field"><label for="fa">Nationalité</label><input id="fa" bind:value={f.nationality} /></div>
        <div class="field"><label for="fd">Date d'entrée</label><input id="fd" type="date" bind:value={f.start_date} required /></div>
        <div class="field"><label for="fr">Loyer mensuel (FCFA)</label><input id="fr" type="number" min="0" bind:value={f.monthly_rent} required /></div>
        <div class="field"><label for="fc">Caution (FCFA)</label><input id="fc" type="number" min="0" bind:value={f.deposit} /></div>
      </div>
      <h3>Proches à joindre (au moins un)</h3>
      {#each [f.c1, f.c2] as c, i}
        <div class="row" style="margin-bottom:.4rem">
          <input style="flex:2;min-width:140px" placeholder="Nom du proche" aria-label={`Nom du proche ${i + 1}`} bind:value={c.name} required={i === 0} />
          <input style="flex:1;min-width:110px" placeholder="Téléphone" aria-label={`Téléphone du proche ${i + 1}`} bind:value={c.phone} required={i === 0} />
          <input style="flex:1;min-width:100px" placeholder="Lien" aria-label={`Lien avec le proche ${i + 1}`} bind:value={c.relation} />
        </div>
      {/each}
      <h3 style="margin-top:1rem">Personnes qui vivront avec lui</h3>
      {#each f.co as c, i}
        <div class="row" style="margin-bottom:.4rem">
          <input style="flex:2;min-width:140px" placeholder="Nom complet" aria-label="Nom de la personne" bind:value={c.full_name} />
          <input style="flex:1;min-width:100px" placeholder="Lien" aria-label="Lien" bind:value={c.relation} />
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
      <thead><tr><th>Occupant</th><th>Entrée</th><th>Sortie</th><th>Versé / dû</th><th>Solde</th></tr></thead>
      <tbody>
        {#each d.history as h}
          <tr><td><a href={`/tenants/${h.tenant.id}`}>{h.tenant.full_name}</a></td><td>{fdate(h.start_date)}</td><td>{fdate(h.end_date)}</td>
            <td>{fmt(h.paid)} / {fmt(h.due)}</td><td>{h.balance > 0 ? fmt(h.balance) + ' impayés' : 'Soldé'}</td></tr>
        {:else}<tr><td colspan="5" class="muted">Aucun ancien occupant.</td></tr>{/each}
      </tbody>
    </table></div>
  </div>
{/if}
