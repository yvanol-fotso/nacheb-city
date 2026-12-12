<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, openDoc } from '$lib/api.js';

  const id = $page.params.id;
  let t = null, err = '', busy = false, side = 'recto', file = null, input;
  const load = async () => { try { t = await api.get(`/api/tenants/${id}`); } catch (e) { err = e.message; } };
  onMount(load);

  async function upload() {
    if (!file) return;
    err = ''; busy = true;
    try {
      const fd = new FormData(); fd.append('side', side); fd.append('file', file);
      await api.upload(`/api/tenants/${id}/documents`, fd);
      file = null; if (input) input.value = ''; await load();
    } catch (e) { err = e.message; } finally { busy = false; }
  }
</script>

<p class="small"><a href="/tenants">← Locataires</a></p>
{#if err}<div class="err">{err}</div>{/if}
{#if t}
  <h1>{t.full_name}</h1>
  <div class="grid g2">
    <div class="panel">
      <h2>Identité</h2>
      <div>{t.id_type} n° <span class="code">{t.id_number}</span></div>
      <div>Nationalité : {t.nationality || '—'}</div>
      <div>Téléphone : {#if t.phone}<a href={`tel:${t.phone}`}>{t.phone}</a>{:else}—{/if}</div>
      <h3 style="margin-top:.8rem">Proches</h3>
      {#each t.contacts as c}<div>{c.name}{c.relation ? ` (${c.relation})` : ''} · <a href={`tel:${c.phone}`}>{c.phone}</a></div>{/each}
    </div>
    <div class="panel">
      <h2>Pièces d'identité</h2>
      {#each t.documents as d}
        <div class="row between" style="padding:.2rem 0"><span>{d.side} · <span class="muted small">{d.filename} · {fdate(d.uploaded_at?.slice(0, 10))}</span></span><button class="ghost sm" on:click={() => openDoc(d.id)}>Voir</button></div>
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
      <thead><tr><th>Logement</th><th>Entrée</th><th>Sortie</th><th>Loyer</th><th>Versé / dû</th><th>Personnes déclarées</th></tr></thead>
      <tbody>
        {#each t.occupancies as o}
          <tr><td><a class="code" href={`/rooms/${o.room_id}`}>{o.room_code}</a> <span class="muted small">{o.building_name}</span></td>
            <td>{fdate(o.start_date)}</td><td>{o.end_date ? fdate(o.end_date) : 'En cours'}</td><td>{fmt(o.monthly_rent)}</td>
            <td>{fmt(o.paid)} / {fmt(o.due)}</td><td>{o.co_occupants.map((c) => c.full_name).join(', ') || '—'}</td></tr>
        {/each}
      </tbody>
    </table>
  </div>
{:else if !err}<p class="muted">Chargement…</p>{/if}
