<script>
  import PasswordInput from '$lib/PasswordInput.svelte';
  import { page } from '$app/stores';
  import { api } from '$lib/api.js';
  const tokenValue = $page.url.searchParams.get('token') || '';
  let pw = '', pw2 = '', msg = '', err = '', busy = false;
  async function submit() {
    err = msg = '';
    if (pw !== pw2) { err = 'Les deux mots de passe sont différents.'; return; }
    busy = true;
    try { msg = (await api.post('/api/auth/reset-password', { token: tokenValue, new_password: pw })).message; }
    catch (e) { err = e.message; } finally { busy = false; }
  }
</script>

<div class="panel login">
  <h1>Nouveau mot de passe</h1>
  {#if !tokenValue}
    <div class="err">Lien incomplet. Demandez un nouveau lien depuis la page « Mot de passe oublié ».</div>
  {:else if msg}
    <div class="ok">{msg}</div><a class="btn" href="/login">Se connecter</a>
  {:else}
    <form on:submit|preventDefault={submit}>
      <div class="field"><label for="a">Nouveau mot de passe (8 caractères minimum)</label><PasswordInput id="a" bind:value={pw} minlength="8" autocomplete="new-password" required /></div>
      <div class="field"><label for="b">Confirmer le mot de passe</label><PasswordInput id="b" bind:value={pw2} autocomplete="new-password" required /></div>
      {#if err}<div class="err">{err}</div>{/if}
      <button disabled={busy} style="width:100%">Enregistrer le mot de passe</button>
    </form>
  {/if}
</div>
