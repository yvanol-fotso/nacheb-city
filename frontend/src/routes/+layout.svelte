<script>
  import '../app.css';
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { session, token, user } from '$lib/api.js';

  const PUBLIC = ['/login', '/privacy', '/forgot-password', '/reset-password'];
  let ready = false;
  onMount(() => {
    if (!token.get() && !PUBLIC.includes($page.url.pathname)) goto('/login');
    ready = true;
  });
  function logout() { token.clear(); goto('/login'); }
</script>

{#if $session}
  <header class="topbar">
    <div class="inner">
      <a class="brand" href="/">Nacheb City</a>
      <a href="/">Tableau de bord</a>
      <a href="/tenants">Locataires</a>
      {#if $user?.role === 'super_admin'}<a class="super" href="/admins">Administrateurs</a>{/if}
      <a href="/account" title="Mon compte">{$user?.username || 'Mon compte'}</a>
      <button on:click={logout}>Déconnexion</button>
    </div>
  </header>
{/if}

<main class="container">{#if ready}<slot />{/if}</main>

<footer>
  © Nacheb City — Gestion locative ·
  <a href="/privacy">Politique de confidentialité</a>
</footer>
