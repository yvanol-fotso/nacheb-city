<script>
  import PasswordInput from '$lib/PasswordInput.svelte';
  import { api, token, user } from '$lib/api.js';
  let cur = '', pw = '', pw2 = '', msg = '', err = '', busy = false;
  async function submit() {
    err = msg = '';
    if (pw !== pw2) { err = 'Les deux mots de passe sont différents.'; return; }
    busy = true;
    try {
      const r = await api.post('/api/auth/change-password', { current_password: cur, new_password: pw });
      token.set(r.access_token); msg = 'Mot de passe modifié.'; cur = pw = pw2 = '';
    } catch (e) { err = e.message; } finally { busy = false; }
  }
</script>

<h1>Mon compte</h1>
<p>Connecté en tant que <b>{$user?.username}</b>
  <span class={`badge ${$user?.role === 'super_admin' ? 'super' : 'occupee'}`}>{$user?.role === 'super_admin' ? 'Super administrateur' : 'Administrateur'}</span></p>
<form class="panel" style="max-width:420px" on:submit|preventDefault={submit}>
  <h2>Changer mon mot de passe</h2>
  <div class="field"><label for="c">Mot de passe actuel</label><PasswordInput id="c" bind:value={cur} autocomplete="current-password" required /></div>
  <div class="field"><label for="n">Nouveau mot de passe (8 caractères minimum)</label><PasswordInput id="n" bind:value={pw} minlength="8" autocomplete="new-password" required /></div>
  <div class="field"><label for="n2">Confirmer</label><PasswordInput id="n2" bind:value={pw2} autocomplete="new-password" required /></div>
  {#if err}<div class="err">{err}</div>{/if}{#if msg}<div class="ok">{msg}</div>{/if}
  <button disabled={busy}>Changer le mot de passe</button>
</form>
