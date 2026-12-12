<script>
  import PasswordInput from '$lib/PasswordInput.svelte';
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { api, user } from '$lib/api.js';
  import Modal from '$lib/Modal.svelte';

  let list = [], err = '', msg = '', busy = false;
  let nu = { username: '', email: '', password: '' };
  let target = null, newpw = '';

  const gen = () => {
    const c = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    return Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => c[b % c.length]).join('');
  };
  const load = async () => { try { list = await api.get('/api/admins'); } catch (e) { err = e.message; } };
  onMount(() => { if ($user?.role !== 'super_admin') goto('/'); else load(); });

  async function run(fn, ok) {
    err = msg = ''; busy = true;
    try { msg = (await fn()) || ok; await load(); } catch (e) { err = e.message; } finally { busy = false; }
  }
  const create = () => run(async () => {
    await api.post('/api/admins', { username: nu.username, email: nu.email || null, password: nu.password });
    const m = `Compte « ${nu.username} » créé. Communiquez-lui son mot de passe.`; nu = { username: '', email: '', password: '' }; return m;
  });
  const savePw = () => run(async () => {
    await api.post(`/api/admins/${target.id}/reset-password`, { password: newpw });
    const m = `Nouveau mot de passe défini pour « ${target.username} ». Communiquez-le lui : ${newpw}`; target = null; return m;
  });
  const sendLink = (a) => run(async () => (await api.post(`/api/admins/${a.id}/send-reset-link`)).sent
    ? `Lien envoyé à ${a.email}.` : "Email non envoyé : le service d'email n'est pas configuré (le lien est dans les logs du serveur).");
  const toggle = (a) => run(() => api.patch(`/api/admins/${a.id}`, { is_active: !a.is_active }), a.is_active ? 'Compte désactivé.' : 'Compte réactivé.');
  const remove = (a) => confirm(`Supprimer définitivement « ${a.username} » ?`) && run(() => api.del(`/api/admins/${a.id}`), 'Compte supprimé.');
</script>

<h1>Administrateurs</h1>
<p class="muted">Espace réservé au super administrateur : ajoutez des administrateurs et réinitialisez leurs mots de passe.</p>
{#if err}<div class="err">{err}</div>{/if}{#if msg}<div class="ok">{msg}</div>{/if}

<div class="panel scroll">
  <table>
    <thead><tr><th>Utilisateur</th><th>Email</th><th>Rôle</th><th>État</th><th>Actions</th></tr></thead>
    <tbody>
      {#each list as a}
        <tr>
          <td>{a.username}</td><td>{a.email || '—'}</td>
          <td><span class={`badge ${a.role === 'super_admin' ? 'super' : 'occupee'}`}>{a.role === 'super_admin' ? 'Super admin' : 'Admin'}</span></td>
          <td><span class={`badge ${a.is_active ? 'occupee' : 'off'}`}>{a.is_active ? 'Actif' : 'Désactivé'}</span></td>
          <td>
            {#if a.role !== 'super_admin'}
              <div class="row" style="gap:.4rem">
                <button class="ghost sm" on:click={() => { target = a; newpw = gen(); }}>Nouveau mot de passe</button>
                {#if a.email}<button class="ghost sm" on:click={() => sendLink(a)} disabled={busy}>Envoyer un lien</button>{/if}
                <button class="ghost sm" on:click={() => toggle(a)} disabled={busy}>{a.is_active ? 'Désactiver' : 'Réactiver'}</button>
                <button class="danger sm" on:click={() => remove(a)} disabled={busy}>Supprimer</button>
              </div>
            {:else}<span class="muted small">Géré depuis « Mon compte »</span>{/if}
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<form class="panel" on:submit|preventDefault={create}>
  <h2>Ajouter un administrateur</h2>
  <div class="grid g2">
    <div class="field"><label for="u">Nom d'utilisateur</label><input id="u" bind:value={nu.username} minlength="3" required /></div>
    <div class="field"><label for="e">Email (pour recevoir un lien de réinitialisation)</label><input id="e" type="email" bind:value={nu.email} /></div>
    <div class="field"><label for="p">Mot de passe (8 caractères minimum)</label>
      <div class="row" style="flex-wrap:nowrap"><div style="flex:1"><PasswordInput id="p" bind:value={nu.password} minlength="8" required visible /></div><button type="button" class="ghost" on:click={() => (nu.password = gen())}>Générer</button></div></div>
  </div>
  <button disabled={busy}>Créer le compte</button>
</form>

{#if target}
  <Modal title={`Nouveau mot de passe — ${target.username}`} on:close={() => (target = null)}>
    <form on:submit|preventDefault={savePw}>
      <p class="muted small">Ses sessions ouvertes seront fermées. Notez le mot de passe pour le lui transmettre.</p>
      <div class="field"><label for="np">Mot de passe</label>
        <div class="row" style="flex-wrap:nowrap"><div style="flex:1"><PasswordInput id="np" bind:value={newpw} minlength="8" required visible /></div><button type="button" class="ghost" on:click={() => (newpw = gen())}>Générer</button></div></div>
      <div class="actions"><button type="button" class="ghost" on:click={() => (target = null)}>Annuler</button><button disabled={busy}>Définir ce mot de passe</button></div>
    </form>
  </Modal>
{/if}
