<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, TYPES } from '$lib/api.js';
  import { APP_NAME } from '$lib/config.js';

  let r = null, err = '';
  onMount(async () => {
    try { r = await api.get(`/api/payments/${$page.params.id}/receipt`); } catch (e) { err = e.message; }
  });
  const month = (p) => (p ? new Date(`${p}-01T00:00:00`).toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' }) : '—');
</script>

{#if err}<div class="err">{err}</div>{:else if !r}<p class="muted">Chargement…</p>{:else}
  <div class="row between noprint" style="margin-bottom:1rem">
    <button class="ghost" on:click={() => history.back()}>Retour</button>
    <button on:click={() => window.print()}>Imprimer le reçu</button>
  </div>
  <article class="panel receipt">
    <h1>Reçu de loyer n° {String(r.id).padStart(6, '0')}</h1>
    <div class="muted">{APP_NAME}, {r.building_name}{r.address ? `, ${r.address}` : ''}</div>
    <dl>
      <dt>Reçu de</dt><dd>{r.tenant_name} (pièce {r.id_number})</dd>
      <dt>Logement</dt><dd>{r.room_code}, {TYPES[r.room_type]}</dd>
      <dt>Loyer mensuel</dt><dd>{fmt(r.monthly_rent)}</dd>
      <dt>Mois concerné</dt><dd>{month(r.period)}</dd>
      <dt>Date du versement</dt><dd>{fdate(r.paid_on)}</dd>
      <dt>Moyen de paiement</dt><dd>{r.method || '—'}</dd>
      {#if r.note}<dt>Note</dt><dd>{r.note}</dd>{/if}
      <dt>Montant reçu</dt><dd class="total">{fmt(r.amount)}</dd>
      <dt>Solde restant</dt><dd>{r.balance > 0 ? fmt(r.balance) : r.balance < 0 ? `Avance de ${fmt(-r.balance)}` : 'Aucun, compte à jour'}</dd>
      {#if r.recorded_by}<dt>Enregistré par</dt><dd>{r.recorded_by}</dd>{/if}
    </dl>
    <div class="sign"><span>Signature du gérant</span><span>Signature du locataire</span></div>
  </article>
{/if}
