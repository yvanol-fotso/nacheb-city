<script>
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { api, user } from '$lib/api.js';
  import Breadcrumb from '$lib/Breadcrumb.svelte';

  let rows = [], q = '', err = '', timer;
  async function load() {
    try { rows = await api.get(`/api/audit?q=${encodeURIComponent(q)}`); err = ''; } catch (e) { err = e.message; }
  }
  onMount(() => { if ($user?.role !== 'super_admin') goto('/'); else load(); });
  const onInput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  const when = (iso) => new Date(iso).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
</script>

<Breadcrumb items={[{ label: 'Tableau de bord', href: '/' }, { label: "Journal d'activité" }]} />
<h1>Journal d'activité</h1>
<p class="muted">Qui a fait quoi : entrées, départs, versements, suppressions et gestion des comptes. Les 200 dernières actions.</p>
<div class="field" style="max-width:380px"><label for="q">Filtrer</label><input id="q" bind:value={q} on:input={onInput} placeholder="Nom, action, logement…" /></div>
{#if err}<div class="err">{err}</div>{/if}
<div class="panel tbl"><table>
  <thead><tr><th>Date</th><th>Utilisateur</th><th>Action</th><th>Détail</th></tr></thead>
  <tbody>
    {#each rows as r}<tr><td>{when(r.at)}</td><td>{r.username}</td><td>{r.action}</td><td>{r.detail}</td></tr>
    {:else}<tr><td colspan="4" class="muted">Aucune activité.</td></tr>{/each}
  </tbody>
</table></div>
