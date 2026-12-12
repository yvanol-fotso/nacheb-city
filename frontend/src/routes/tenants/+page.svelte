<script>
  import { onMount } from 'svelte';
  import { api } from '$lib/api.js';
  let q = '', list = [], err = '', timer;
  const load = async () => { try { list = await api.get(`/api/tenants?q=${encodeURIComponent(q)}`); err = ''; } catch (e) { err = e.message; } };
  onMount(load);
  const onInput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
</script>

<h1>Locataires</h1>
<p class="muted">Tous les locataires enregistrés, actuels et anciens.</p>
<div class="field" style="max-width:420px"><label for="q">Rechercher par nom, n° de pièce ou téléphone</label><input id="q" bind:value={q} on:input={onInput} /></div>
{#if err}<div class="err">{err}</div>{/if}
<div class="panel scroll"><table>
  <thead><tr><th>Nom</th><th>N° de pièce</th><th>Téléphone</th><th>Logement actuel</th><th>Séjours</th></tr></thead>
  <tbody>
    {#each list as t}
      <tr><td><a href={`/tenants/${t.id}`}>{t.full_name}</a></td><td class="code">{t.id_number}</td><td>{t.phone || '—'}</td>
        <td>{#if t.current_room}<a class="code" href={`/rooms/${t.current_room_id}`}>{t.current_room}</a> <span class="muted small">{t.building_name}</span>{:else}<span class="muted">Parti</span>{/if}</td>
        <td>{t.stays}</td></tr>
    {:else}<tr><td colspan="5" class="muted">Aucun résultat.</td></tr>{/each}
  </tbody>
</table></div>
