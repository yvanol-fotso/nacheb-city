<script>
  import { page } from '$app/stores';
  import { onMount } from 'svelte';
  import { api, fmt, fdate, TYPES } from '$lib/api.js';
  import { APP_NAME } from '$lib/config.js';

  let o = null, err = '';
  const place = $page.url.searchParams.get('place') || '';
  onMount(async () => {
    try { o = await api.get(`/api/occupancies/${$page.params.id}`); } catch (e) { err = e.message; }
  });
  const blank = '.......................';
  $: showDeposit = o && (o.deposit_enabled || o.deposit > 0);
  $: n = showDeposit ? 1 : 0;
</script>

{#if err}<div class="err">{err}</div>{:else if !o}<p class="muted">Chargement…</p>{:else}
  <div class="row between noprint" style="margin-bottom:1rem">
    <button class="ghost" on:click={() => history.back()}>Retour</button>
    <div class="row">
      <span class="muted small">Modèle à faire valider par un juriste avant usage.</span>
      <button on:click={() => window.print()}>Imprimer le contrat</button>
    </div>
  </div>
  <article class="panel contract">
    <h1>Contrat de bail à usage d'habitation</h1>

    <h2>Entre les soussignés</h2>
    <p><b>Le bailleur</b> : {o.owner.name || blank}, pièce d'identité n° {o.owner.id_number || blank}, téléphone {o.owner.phone || blank}.</p>
    <p><b>Le preneur</b> : {o.tenant.full_name}, {o.tenant.id_type} n° {o.tenant.id_number}{o.tenant.nationality ? `, de nationalité ${o.tenant.nationality}` : ''}{o.tenant.phone ? `, téléphone ${o.tenant.phone}` : ''}.</p>

    <h2>Article 1 : objet</h2>
    <p>Le bailleur donne à bail au preneur, qui l'accepte, le logement <b>{o.room_code}</b> ({TYPES[o.room_type].toLowerCase()}), situé dans l'immeuble « {o.building_name} »{o.address ? `, ${o.address}` : ''}.</p>

    <h2>Article 2 : destination</h2>
    <p>Le logement est loué à usage d'habitation exclusivement. Toute sous-location ou cession du bail est interdite sans accord écrit du bailleur.</p>

    <h2>Article 3 : durée</h2>
    <p>Le bail prend effet le <b>{fdate(o.start_date)}</b>. Il est conclu pour une durée indéterminée, avec un renouvellement mensuel. Chacune des parties peut y mettre fin moyennant un préavis écrit d'un (1) mois.</p>

    <h2>Article 4 : loyer</h2>
    <p>Le loyer mensuel est fixé à <b>{fmt(o.initial_rent)}</b>, payable d'avance chaque mois contre remise d'un reçu. Toute modification du loyer est notifiée par écrit au preneur et ne s'applique qu'aux mois à venir.</p>

    {#if showDeposit}
      <h2>Article 5 : caution</h2>
      <p>{#if o.deposit}Le preneur verse une caution de <b>{fmt(o.deposit)}</b>. Elle lui est restituée à son départ, après état des lieux, déduction faite des loyers impayés et des réparations locatives éventuelles.{:else}Aucune caution n'est versée.{/if}</p>
    {/if}

    <h2>Article {5 + n} : occupants</h2>
    <p>Le logement est occupé par le preneur{#if o.co_occupants.length} et par les personnes déclarées suivantes : {o.co_occupants.map((c) => c.full_name + (c.relation ? ` (${c.relation})` : '')).join(', ')}{:else}, sans autre personne déclarée{/if}. Toute autre personne qui viendrait y vivre doit être déclarée au préalable au bailleur.</p>

    <h2>Article {6 + n} : obligations du preneur</h2>
    <p>Le preneur s'engage à payer son loyer aux échéances, à user paisiblement du logement, à l'entretenir, à ne réaliser aucun travaux sans l'accord du bailleur et à restituer les clés à son départ.</p>

    <h2>Article {7 + n} : personnes à joindre</h2>
    <p>{#each o.tenant.contacts as c, i}{i ? ' ; ' : ''}{c.name}{c.relation ? ` (${c.relation})` : ''}, {c.phone}{:else}Non renseignées{/each}.</p>

    <h2>Article {8 + n} : données personnelles</h2>
    <p>Le preneur est informé que ses informations d'identité, celles de ses proches et des personnes déclarées, ses dates d'entrée et de sortie et l'historique de ses versements sont enregistrés et conservés par le bailleur ({APP_NAME}), y compris après son départ, afin d'assurer la traçabilité des occupations et des paiements. Il y consent en signant ce contrat.</p>

    <p style="margin-top:1.5rem">Fait en deux exemplaires, à {place || blank}, le {fdate(o.start_date)}.</p>
    <div class="sign"><span>Le bailleur<br /><small>Lu et approuvé</small></span><span>Le preneur<br /><small>Lu et approuvé</small></span></div>
  </article>
{/if}
