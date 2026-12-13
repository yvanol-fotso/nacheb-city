<script>
  import '../app.css';
  import { page } from '$app/stores';
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { session, token, user } from '$lib/api.js';
  import { APP_NAME } from '$lib/config.js';

  const PUBLIC = ['/login', '/privacy', '/forgot-password', '/reset-password'];
  let ready = false;
  let menu = false;
  $: { $page.url.pathname; menu = false; }

  function labelTables() {
    document.querySelectorAll('table').forEach((t) => {
      const heads = [...t.querySelectorAll('thead th')].map((th) => th.textContent.trim());
      if (!heads.length) return;
      t.querySelectorAll('tbody tr').forEach((tr) => {
        if (tr.classList.contains('group')) return;
        [...tr.children].forEach((td, i) => {
          if (td.colSpan > 1) return;
          const label = heads[i] || '';
          if (td.dataset.label !== label) td.dataset.label = label;
        });
      });
    });
  }

  onMount(() => {
    if (!token.get() && !PUBLIC.includes($page.url.pathname)) goto('/login');
    ready = true;
    labelTables();
    let timer;
    const observer = new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(labelTables, 30); });
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  });

  function logout() { token.clear(); goto('/login'); }
</script>

<svelte:head><title>{APP_NAME}</title></svelte:head>

{#if $session}
  <header class="topbar">
    <div class="inner">
      <a class="brand" href="/">{APP_NAME}</a>
      <button class="menu-btn" aria-expanded={menu} aria-controls="main-nav" on:click={() => (menu = !menu)}>{menu ? 'Fermer' : 'Menu'}</button>
      <nav id="main-nav" class:open={menu} aria-label="Navigation principale">
        <a href="/">Tableau de bord</a>
        <a href="/tenants">Locataires</a>
        {#if $user?.role === 'super_admin'}<a href="/journal">Journal</a><a class="super" href="/admins">Administrateurs</a>{/if}
        <a href="/account" title="Mon compte">{$user?.username || 'Mon compte'}</a>
        <button on:click={logout}>Déconnexion</button>
      </nav>
    </div>
  </header>
{/if}

<main class="container">{#if ready}<slot />{/if}</main>

<footer>
  © {APP_NAME} — Gestion locative ·
  <a href="/privacy">Politique de confidentialité</a>
</footer>
