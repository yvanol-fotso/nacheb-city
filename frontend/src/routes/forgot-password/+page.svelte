<script>
  import { api } from '$lib/api.js';
  let identifier = '', msg = '', err = '', busy = false;
  async function submit() {
    err = msg = ''; busy = true;
    try { msg = (await api.post('/api/auth/forgot-password', { identifier })).message; }
    catch (e) { err = e.message; } finally { busy = false; }
  }
</script>

<div class="panel login">
  <h1>Mot de passe oublié</h1>
  <p class="muted">Indiquez votre nom d'utilisateur ou votre email. Si un compte correspond, vous recevrez un lien pour choisir un nouveau mot de passe.</p>
  <form on:submit|preventDefault={submit}>
    <div class="field"><label for="i">Nom d'utilisateur ou email</label><input id="i" bind:value={identifier} required /></div>
    {#if err}<div class="err">{err}</div>{/if}
    {#if msg}<div class="ok">{msg}</div>{/if}
    <button disabled={busy} style="width:100%">Envoyer le lien</button>
  </form>
  <p class="small"><a href="/login">Retour à la connexion</a></p>
</div>
