<script>
  import PasswordInput from '$lib/PasswordInput.svelte';
  import { goto } from '$app/navigation';
  import { api, token } from '$lib/api.js';
  let username = '', password = '', err = '', busy = false;
  async function submit() {
    err = ''; busy = true;
    try { const r = await api.login(username, password); token.set(r.access_token, { username: r.username, role: r.role }); goto('/'); }
    catch (e) { err = e.message; } finally { busy = false; }
  }
</script>

<div class="panel login">
  <h1>Connexion</h1>
  <p class="muted">Espace d'administration de la gestion locative.</p>
  <form on:submit|preventDefault={submit}>
    <div class="field"><label for="u">Nom d'utilisateur ou email</label><input id="u" bind:value={username} autocomplete="username" required /></div>
    <div class="field"><label for="p">Mot de passe</label><PasswordInput id="p" bind:value={password} autocomplete="current-password" required /></div>
    {#if err}<div class="err">{err}</div>{/if}
    <button disabled={busy} style="width:100%">Se connecter</button>
  </form>
  <p class="small"><a href="/forgot-password">Mot de passe oublié ?</a></p>
</div>
